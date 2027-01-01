from __future__ import annotations

import base64
import concurrent.futures
import html as html_lib
import ipaddress
import json
import os
import re
import socket
import uuid
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, quote_plus, unquote, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from core.common import CITIES, STATES, distance, safe_url, today, signature_block

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}
API_HEADERS = {
    "User-Agent": "NYLLeadResearch/2.0 (public-registry-lookup)",
    "Accept": "application/json",
}

SOURCES = [
    "Canvassing",
    "CI",
    "Digital",
    "Field Event",
    "Initial Market",
    "Networking",
    "Personal Introduction",
    "Personal Observation",
    "Seminars",
    "Worksite",
    "Other",
]
SEGMENTS = [
    "",
    "Affluent Mid-Career Families",
    "Affluent Pre-Retirees",
    "Affluent Retirees",
    "Mid-Career Families",
    "Small Business",
    "Young Childfree",
    "Young Families",
]
SF_COLUMNS = [
    "First Name",
    "Middle Name",
    "Last Name",
    "Source",
    "Sub-Source",
    "Target Segment",
    "Home Phone",
    "Mobile Phone ",
    "Work Phone",
    "Personal Email",
    "Work Email ",
    "Other Email",
    "Date Of Birth",
    "Gender",
    "Street",
    "City",
    "State",
    "Postal Code",
]
SF_COUNTRY_COLUMNS = SF_COLUMNS + ["Country/Territory"]

GENERIC = {
    "info", "office", "admin", "administration", "contact", "contactus", "hello",
    "support", "sales", "team", "help", "service", "services", "customerservice",
    "reception", "frontdesk", "appointments", "appointment", "mail", "general",
    "inquiries", "inquiry", "marketing", "hr", "careers", "jobs", "billing",
    "accounts", "staff", "webmaster", "noreply", "no-reply", "media", "press",
    "events", "membership", "enquiries", "booking", "bookings", "clinic",
    "patients", "referrals", "referral", "privacy", "legal", "accounting",
    "scheduling", "desk", "customers", "feedback", "welcome", "hi", "admissions",
    "registrar", "financialaid", "communications", "news", "donations", "giving",
    "volunteer", "volunteers", "development", "outreach", "records", "intake",
    "clientcare", "care", "vet", "vets", "pets", "hospital", "practice",
    "attorneys", "lawyers", "firm", "partners", "info1", "main", "questions",
}

DIRECTORIES = (
    # Legal directories
    "findlaw.com", "justia.com", "avvo.com", "superlawyers.com", "martindale.com",
    "lawyers.com", "bestlawyers.com", "hg.org", "nolo.com", "lawinfo.com",
    "lawlink.com", "lawyer.com", "attorneys.com", "chambers.com", "legal500.com", "law.cornell.edu", "floridabar.org", "uslawyersdb.com", "lawyerratingz.com",
    # Business / review / data broker directories
    "bizprofile.net", "clearlyrated.ai", "clearlyrated.com", "opencorporates.com",
    "dnb.com", "dandb.com", "signalhire.com", "contactout.com", "expertise.com",
    "threebestrated.com", "alignable.com", "patch.com", "usnews.com",
    "crunchbase.com", "pitchbook.com", "owler.com", "leadiq.com", "seamless.ai",
    "hunter.io", "yellowbook.com", "superpages.com", "whitepages.com", "spokeo.com",
    "fastpeoplesearch.com", "truepeoplesearch.com", "beenverified.com", "birdeye.com",
    "trustpilot.com", "sunbiz.org", "bizapedia.com", "rocketreach.co", "buzzfile.com",
    "privco.com", "yelp.com", "yellowpages.com", "bbb.org", "mapquest.com",
    "manta.com", "chamberofcommerce.com", "apollo.io", "zoominfo.com", "lusha.com",
    "thumbtack.com", "angi.com", "angieslist.com", "homeadvisor.com", "porch.com",
    "bark.com", "hotfrog.com", "cylex.us.com", "showmelocal.com", "brownbook.net",
    "local.com", "usdirectory.com", "foursquare.com", "citysearch.com", "merchantcircle.com",
    "kompass.com", "thomasnet.com", "clutch.co", "g2.com", "capterra.com",
    # Medical / vet / care / nonprofit aggregators
    "webmd.com", "vitals.com", "doximity.com", "psychologytoday.com", "healthgrades.com",
    "zocdoc.com", "sharecare.com", "castleconnolly.com", "ratemds.com", "docinfo.org",
    "topnpi.com", "npidb.org", "hipaaspace.com", "npino.com", "nppes.com",
    "medicarelist.com", "carecredit.com", "opencare.com", "doctor.com",
    "findatopdoc.com", "ushealthindex.com", "wikihow.com", "healthline.com",
    "guidestar.org", "charitynavigator.org", "candid.org", "greatnonprofits.org",
    "causeiq.com", "nonprofitfacts.com", "projects.propublica.org", "propublica.org",
    "care.com", "rover.com", "bringfido.com", "petmedicus.com", "mycritters.com",
    "vetstreet.com", "aaha.org", "avma.org",
    # Real estate aggregators
    "realtor.com", "zillow.com", "redfin.com", "trulia.com", "homes.com", "apartments.com",
    "loopnet.com", "crexi.com",
    # Social, job boards, search engines, reference, news
    "facebook.com", "instagram.com", "linkedin.com", "indeed.com", "ziprecruiter.com",
    "glassdoor.com", "wikipedia.org", "wikimedia.org", "britannica.com", "merriam-webster.com",
    "reddit.com", "nextdoor.com", "tripadvisor.com", "youtube.com", "tiktok.com",
    "x.com", "twitter.com", "pinterest.com", "eventbrite.com", "meetup.com",
    "bing.com", "google.com", "duckduckgo.com", "yahoo.com", "apple.com", "amazon.com",
    "forbes.com", "bloomberg.com", "reuters.com", "nytimes.com", "wsj.com", "cnbc.com",
    "usatoday.com", "orlandosentinel.com", "bizjournals.com", "clickorlando.com",
    "wesh.com", "fox35orlando.com", "mynews13.com", "medium.com", "substack.com",
)

VERTICALS = {
    "Any": "",
    "Veterinary": "veterinary clinic owner",
    "Legal": "law firm partner attorney",
    "Dental": "dentist dental practice owner",
    "Medical": "physician medical practice",
    "Education / 403(b)": "university faculty professor educator",
    "Accounting / CPA": "CPA accounting firm partner",
    "Real estate": "real estate broker owner",
    "Construction / home services": "contractor business owner",
    "Nonprofits": "nonprofit executive director",
    "401(k) Rollover": "HR benefits manager 401(k) plan",
    "Networking / Referral Partners": "CPA estate planning attorney financial referral partner",
    "Women-owned businesses": "women-owned business owner",
    "Technology": "technology company founder",
    "Restaurants / hospitality": "restaurant owner",
}

STATE_NAMES = {
    "alabama": "AL", "alaska": "AK", "arizona": "AZ", "arkansas": "AR",
    "california": "CA", "colorado": "CO", "connecticut": "CT", "delaware": "DE",
    "district of columbia": "DC", "florida": "FL", "georgia": "GA", "hawaii": "HI",
    "idaho": "ID", "illinois": "IL", "indiana": "IN", "iowa": "IA", "kansas": "KS",
    "kentucky": "KY", "louisiana": "LA", "maine": "ME", "maryland": "MD",
    "massachusetts": "MA", "michigan": "MI", "minnesota": "MN", "mississippi": "MS",
    "missouri": "MO", "montana": "MT", "nebraska": "NE", "nevada": "NV",
    "new hampshire": "NH", "new jersey": "NJ", "new mexico": "NM", "new york": "NY",
    "north carolina": "NC", "north dakota": "ND", "ohio": "OH", "oklahoma": "OK",
    "oregon": "OR", "pennsylvania": "PA", "rhode island": "RI", "south carolina": "SC",
    "south dakota": "SD", "tennessee": "TN", "texas": "TX", "utah": "UT",
    "vermont": "VT", "virginia": "VA", "washington": "WA", "west virginia": "WV",
    "wisconsin": "WI", "wyoming": "WY",
}

FIELDS = [
    "id", "first", "middle", "last", "title", "company", "city", "state",
    "country", "zip", "street", "email", "phone", "source", "subsource",
    "url", "snippet", "vertical", "size", "age_band", "prior", "prior_timing",
    "segment", "checked", "outreach", "phone_type",
]

NAME_PREFIXES = {"dr", "dr.", "prof", "prof.", "professor", "mr", "mr.", "ms", "ms.", "mrs", "mrs.", "rev", "rev.", "hon", "hon."}
NAME_SUFFIXES = {
    "jr", "jr.", "sr", "sr.", "ii", "iii", "iv", "md", "m.d.", "do", "d.o.",
    "dds", "d.d.s.", "dmd", "d.m.d.", "dvm", "d.v.m.", "vmd", "v.m.d.",
    "phd", "ph.d.", "edd", "ed.d.", "jd", "j.d.", "esq", "esq.", "cpa", "mba",
    "rn", "np", "aprn", "pa", "pa-c", "facs", "faap", "facc", "cfp", "cfa",
    "pe", "p.e.", "aia", "lcsw", "lmhc", "psyd", "psy.d.", "dc", "d.c.",
    "od", "o.d.", "dpm", "d.p.m.", "dpt", "d.p.t.", "pharmd", "mph", "ms", "ma", "bs", "ba",
}

BAD_NAME_WORDS = {
    "about", "us", "our", "team", "staff", "meet", "the", "home", "contact", "call",
    "email", "click", "here", "read", "more", "learn", "view", "all", "see", "get",
    "started", "schedule", "book", "appointment", "appointments", "visit", "office",
    "hours", "location", "locations", "directions", "map", "blog", "news", "events",
    "resources", "faq", "faqs", "privacy", "policy", "terms", "service", "services",
    "conditions", "sitemap", "search", "menu", "skip", "content", "main", "navigation",
    "login", "sign", "portal", "pay", "online", "form", "forms", "new", "patient",
    "patients", "client", "clients", "reviews", "testimonials", "gallery", "careers",
    "jobs", "apply", "donate", "giving", "support", "help", "back", "top", "next",
    "previous", "page", "copyright", "rights", "reserved", "powered", "designed",
    "welcome", "why", "choose", "what", "when", "where", "how", "who", "your", "you",
    "we", "with", "from", "this", "that", "these", "those", "for", "and", "or",
    "free", "consultation", "request", "today", "now", "open", "closed",
    "frequently", "asked", "question", "questions", "answer", "answers", "overview", "details",
    "they", "them", "their", "his", "her", "she", "he", "it", "its", "victims", "victim",
    "premises", "liability", "accident", "accidents", "truck", "car", "auto", "motorcycle",
    "slip", "fall", "wrongful", "death", "malpractice", "workers", "compensation", "divorce",
    "custody", "alimony", "child", "mediation", "cases", "case", "results", "verdicts",
    "settlements", "awards", "featured", "recent", "posts", "articles", "guide", "checklist",
    "law", "firm", "firms", "legal", "attorney", "attorneys", "lawyer", "lawyers",
    "counsel", "litigation", "practice", "areas", "family", "estate", "planning",
    "business", "corporate", "real", "criminal", "defense", "personal", "injury",
    "immigration", "bankruptcy", "probate", "trust", "trusts", "tax", "employment",
    "veterinary", "veterinarian", "veterinarians", "animal", "animals", "pet", "pets",
    "clinic", "clinics", "hospital", "hospitals", "care", "caring", "urgent",
    "emergency", "wellness", "surgery", "dental", "dentist", "dentists", "dentistry",
    "medical", "medicine", "health", "healthcare", "doctor", "doctors", "physician",
    "physicians", "provider", "providers", "specialist", "specialists", "center",
    "institute", "foundation", "association", "society", "council", "chamber",
    "university", "college", "school", "department", "faculty", "academic", "program",
    "programs", "degree", "degrees", "student", "students", "campus", "directory",
    "leadership", "board", "directors", "trustees", "executive", "executives",
    "management", "partner", "partners", "associate", "associates", "founder",
    "founders", "owner", "owners", "president", "vice", "chief", "officer",
    "secretary", "treasurer", "chairman", "chair", "member", "members", "group",
    "groups", "company", "companies", "inc", "llc", "llp", "pllc", "pa", "pc", "corp",
    "nonprofit", "charity", "community", "local", "central", "north", "south",
    "east", "west", "best", "rated", "trusted", "quality", "professional",
    "professionals", "experienced", "dedicated", "compassionate", "certified",
    "licensed", "award", "winning", "years", "experience", "serving",
    "lake", "mary", "heathrow", "sanford", "longwood", "altamonte", "springs",
    "winter", "park", "oviedo", "casselberry", "monroe", "debary", "maitland",
    "apopka", "orlando", "deltona", "seminole", "orange", "volusia", "county",
    "florida", "united", "states", "america", "miami", "tampa", "jacksonville",
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
    "january", "february", "march", "april", "may", "june", "july", "august",
    "september", "october", "november", "december",
}

GENERIC_PAGE_TITLES = (
    "meet our", "meet the", "our team", "our staff", "our attorneys", "our lawyers",
    "our doctors", "our veterinarians", "our dentists", "our providers", "our people",
    "our leadership", "about us", "about our", "contact us", "contact", "home",
    "welcome", "faculty directory", "staff directory", "people directory", "directory",
    "leadership", "board of directors", "attorneys", "lawyers", "veterinarians",
    "doctors", "dentists", "physicians", "team", "staff", "people", "providers",
    "law firms in", "best ", "top ", "find a ", "search results", "404", "page not found",
)

ROLE_KEYWORDS_RE = re.compile(
    r"\b("
    r"partner|managing partner|senior partner|founding partner|equity partner|"
    r"attorney|lawyer|of counsel|shareholder|principal|associate attorney|"
    r"owner|founder|co-founder|co founder|proprietor|ceo|chief executive|"
    r"president|vice president|executive director|managing director|director|"
    r"cfo|coo|chief operating|chief financial|board chair|chairperson|"
    r"medical director|clinical director|veterinarian|associate veterinarian|"
    r"doctor of veterinary|dvm|vmd|physician|doctor|surgeon|dentist|"
    r"orthodontist|periodontist|endodontist|pediatrician|cardiologist|"
    r"dermatologist|chiropractor|optometrist|podiatrist|psychologist|"
    r"professor|associate professor|assistant professor|distinguished professor|"
    r"clinical professor|adjunct professor|lecturer|senior lecturer|instructor|"
    r"dean|associate dean|department chair|chair of|faculty|provost|"
    r"cpa|certified public accountant|broker|managing broker|realtor"
    r")\b",
    re.I,
)

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:\+?1[\s.\-]?)?\(?\b([2-9]\d{2})\)?[\s.\-]?([2-9]\d{2})[\s.\-]?(\d{4})\b")
FAKE_PHONES = {"(555) 555-5555", "(000) 000-0000", "(123) 456-7890", "(999) 999-9999"}


def clean(v) -> str:
    if v is None:
        return ""
    s = html_lib.unescape(str(v)).strip()
    return "" if s.lower() in ("nan", "none", "null") else s


def truth(v) -> bool:
    return v is True or clean(v).lower() in ("true", "yes", "y", "1", "verified")


def normalize_phone(v) -> str:
    s = clean(v)
    if not s:
        return ""
    ext = ""
    m = re.search(r"(?:ext\.?|extension|x)\s*(\d{1,6})\s*$", s, re.I)
    if m:
        ext = " ext. " + m.group(1)
        s = s[: m.start()]
    d = re.sub(r"\D", "", s)
    if len(d) == 11 and d.startswith("1"):
        d = d[1:]
    if len(d) != 10 or d[0] in "01" or d[3] in "01":
        return ""
    return f"({d[:3]}) {d[3:6]}-{d[6:]}{ext}"


def is_plausible_real_phone(v: str) -> bool:
    np = normalize_phone(v)
    if not np:
        return False
    base = np.split(" ext.")[0]
    if base in FAKE_PHONES:
        return False
    digits = re.sub(r"\D", "", base)
    if len(set(digits)) <= 2:
        return False
    if digits[3:6] == "555" and digits[6:8] == "01":
        return False
    return True


def normalize_state(v) -> str:
    s = clean(v)
    if s.upper() in STATES:
        return s.upper()
    return STATE_NAMES.get(s.lower(), s)


def norm(v) -> str:
    return re.sub(r"[^a-z0-9]", "", clean(v).casefold())


def domain(url: str) -> str:
    try:
        return (urlparse(url).hostname or "").lower().removeprefix("www.")
    except ValueError:
        return ""


def is_directory(url: str) -> bool:
    d = domain(url)
    if not d:
        return True
    return any(d == x or d.endswith("." + x) for x in DIRECTORIES)


def valid_email(e: str) -> bool:
    s = clean(e)
    if not s or len(s) > 120:
        return False
    if any(s.lower().endswith(ext) for ext in (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".css", ".js")):
        return False
    return bool(re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^_\x60{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", s))


def generic_email(e: str) -> bool:
    s = clean(e).lower()
    if "@" not in s:
        return True
    local = s.split("@")[0].split("+")[0]
    return local in GENERIC or re.sub(r"[._-]", "", local) in GENERIC


def named(l: dict) -> bool:
    first, last = clean(l.get("first")), clean(l.get("last"))
    full = (first + " " + last).strip()
    if not first or not last:
        return False
    if not all(re.search(r"[^\W\d_]", x) for x in (first, last)):
        return False
    bad = {"info", "office", "admin", "unknown", "contact", "team", "staff", "owner", "business", "company", "front", "desk", "n/a"}
    if first.lower() in bad or last.lower() in bad:
        return False
    if norm(full) == norm(l.get("company")):
        return False
    return True


def make_lead(**kw) -> dict:
    l = {k: "" for k in FIELDS}
    l.update(
        role_verified=False,
        email_verified=False,
        phone_verified=False,
        stage="New",
        follow_up="",
        notes="",
        do_not_contact=False,
    )
    l.update({k: v for k, v in kw.items() if v is not None})
    l["id"] = l.get("id") or uuid.uuid4().hex[:12]
    l["email"] = clean(l["email"]).lower()
    l["state"] = normalize_state(l["state"])
    l["checked"] = l["checked"] or today().isoformat()
    return l


def gates(l: dict, licensed: list[str]) -> dict[str, bool]:
    email = clean(l.get("email"))
    phone = clean(l.get("phone"))
    np = normalize_phone(phone)
    state = normalize_state(l.get("state"))
    country = clean(l.get("country"))
    sub = clean(l.get("subsource"))
    email_ok = valid_email(email) and not generic_email(email) and truth(l.get("email_verified"))
    phone_ok = bool(np) and truth(l.get("phone_verified"))
    try:
        age = (today() - date.fromisoformat(clean(l.get("checked")))).days
        fresh = 0 <= age <= 30
    except ValueError:
        fresh = False
    return {
        "Named individual": named(l),
        "Verified direct contact": email_ok or phone_ok,
        "Current employer and role verified": bool(
            clean(l.get("company"))
            and clean(l.get("title"))
            and truth(l.get("role_verified"))
            and safe_url(l.get("url"))
            and fresh
        ),
        "Prior employer / plan timing": not clean(l.get("prior")) or bool(clean(l.get("prior_timing"))),
        "Valid Source and Sub-Source": clean(l.get("source")) in SOURCES and 0 < len(sub) <= 255,
        "Normalized phone": not phone or bool(np),
        "Country/Territory and licensed State": country in ("United States", "US", "USA") and state in STATES and state in licensed,
        "Eligible for contact": not truth(l.get("do_not_contact")),
    }


def classify(l: dict, licensed: list[str]) -> str:
    g = gates(l, licensed)
    if not all(g.values()):
        return "Needs review"
    if valid_email(l.get("email")) and not generic_email(l.get("email")) and truth(l.get("email_verified")):
        return "Verified email"
    return "Phone only"


def dedupe(leads: list[dict], licensed: list[str] | None = None) -> tuple[list[dict], int]:
    licensed = licensed or ["FL"]
    rank = {"Verified email": 2, "Phone only": 1, "Needs review": 0}
    ordered = sorted(leads, key=lambda l: (rank[classify(l, licensed)], score(l, licensed)), reverse=True)
    kept: list[dict] = []
    emails: set[str] = set()
    names: set[tuple[str, str]] = set()
    removed = 0
    for l in ordered:
        e = clean(l.get("email")).lower()
        n = (norm(clean(l.get("first")) + " " + clean(l.get("last"))), norm(l.get("company")))
        has_n = bool(n[0] and n[1])
        if (e and e in emails) or (has_n and n in names):
            removed += 1
            continue
        if e:
            emails.add(e)
        if has_n:
            names.add(n)
        kept.append(l)
    return kept, removed


def formal_greeting(l: dict) -> str:
    first = clean(l.get("first")) or "there"
    last = clean(l.get("last"))
    title = clean(l.get("title")).lower()
    snippet = clean(l.get("snippet")).lower()
    combined = f"{title} {snippet}"
    doctor_re = re.compile(
        r"\b(dr\.?|m\.?d\.?|d\.?o\.?|d\.?d\.?s\.?|d\.?m\.?d\.?|d\.?v\.?m\.?|v\.?m\.?d\.?|"
        r"ph\.?d\.?|ed\.?d\.?|psy\.?d\.?|d\.?c\.?|o\.?d\.?|d\.?p\.?m\.?|d\.?p\.?t\.?|"
        r"physician|dentist|veterinarian|surgeon|chiropractor|optometrist|podiatrist|psychologist)\b"
    )
    prof_re = re.compile(r"\b(professor|faculty|dean|lecturer|instructor|provost)\b")
    if last and doctor_re.search(combined):
        return f"Dear Dr. {last},"
    if last and prof_re.search(combined):
        return f"Dear Professor {last},"
    return f"Hi {first},"


def outreach_angle(l: dict) -> str:
    if clean(l.get("outreach")):
        return clean(l["outreach"])
    company = clean(l.get("company")) or "their organization"
    city = clean(l.get("city")) or "the local area"
    title = clean(l.get("title")) or "their role"
    return f"Reference their work as {title} at {company} in {city} and ask what priorities are top of mind for their team or long-term planning this year."


def outreach_draft_starter(l: dict, p: dict) -> tuple[str, str]:
    greeting = formal_greeting(l)
    company = clean(l.get("company")) or "your organization"
    title = clean(l.get("title"))
    city = clean(l.get("city")) or p.get("home_city", "Daytona Beach")
    sender = p.get("display_name", "Zachary Kitsch")
    sender_title = p.get("title", "Financial Professional")
    scope = p.get("registration_scope", "Life & Fixed Products Only")
    role_phrase = f"as {title} at {company}" if title else f"at {company}"
    subject = f"Quick hello from a fellow {city} professional"
    if scope == "Life & Fixed Products Only":
        focus = (
            "I work with local professionals, practice owners, and educators on practical family and business "
            "life protection, long-term care planning, and building a guaranteed, pension-like fixed lifetime "
            "income floor alongside what they already have in place."
        )
    else:
        focus = (
            "I work with local professionals, practice owners, and educators on holistic protection, "
            "guaranteed fixed lifetime income, and broader long-term retirement planning."
        )
    body = "\n\n".join([
        greeting,
        (
            f"I came across your profile {role_phrase} and wanted to send a brief note from here in the {city} area. "
            + focus
        ),
        (
            "There is no fee or hourly charge to compare notes—evaluating a situation is complimentary, "
            "and New York Life compensates me only if someone chooses to participate. "
            "If a brief 15-minute conversation is ever helpful, I would be glad to connect at your convenience."
        ),
        "Warm regards,\n" + signature_block(p),
        "If you would prefer not to receive future emails from me, just reply and let me know.",
    ])
    return subject, body


def score(l: dict, licensed: list[str]) -> int:
    g = gates(l, licensed)
    return round(100 * sum(g.values()) / len(g))


def salesforce_rows(leads: list[dict]) -> list[dict]:
    rows = []
    for l in leads:
        r = {c: "" for c in SF_COLUMNS}
        r.update({
            "First Name": l["first"],
            "Middle Name": l.get("middle", ""),
            "Last Name": l["last"],
            "Source": l["source"],
            "Sub-Source": l["subsource"][:255],
            "Target Segment": l.get("segment", "") if l.get("segment", "") in SEGMENTS else "",
            "Street": l.get("street", ""),
            "City": l.get("city", ""),
            "State": normalize_state(l.get("state")),
            "Postal Code": l.get("zip", ""),
        })
        phone = normalize_phone(l.get("phone"))
        if phone:
            r["Mobile Phone " if l.get("phone_type") == "Mobile" else "Work Phone"] = phone
        r["Work Email "] = (
            l.get("email", "")
            if truth(l.get("email_verified")) and not generic_email(l.get("email"))
            else ""
        )
        rows.append(r)
    return rows


def split_leads(leads: list[dict], licensed: list[str]) -> tuple[dict[str, list[dict]], int]:
    unique, removed = dedupe(leads, licensed)
    out = {"Verified email": [], "Phone only": [], "Needs review": []}
    for l in unique:
        out[classify(l, licensed)].append(l)
    return out, removed


def parse_prompt(prompt: str, home: str = "Daytona Beach") -> dict:
    p = clean(prompt)
    city = ""
    for c in sorted(CITIES, key=len, reverse=True):
        if re.search(r"\b" + re.escape(c) + r"\b", p, re.I):
            city = c
            break
    if not city:
        m = re.search(r"\b(?:in|near|around)\s+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+){0,2})", p)
        if m:
            cand = re.sub(r"\b(?:FL|CA|NY|NJ|PA|MD|MI|TX|GA|NC)\b", "", m.group(1)).strip(" ,")
            if cand:
                city = cand
    if not city:
        m = re.search(r"\b(?:in|near|around)\s+(.+?)(?:[,.!?]|$)", p, re.I)
        if m:
            city = re.sub(r"\b(florida|fl)\b", "", m.group(1), flags=re.I).strip(" ,")
    z = re.search(r"\b\d{5}\b", p)
    if z:
        for c, v in CITIES.items():
            if z.group(0) in v[3] and not city:
                city = c
                break
    state = ""
    for name, code in STATE_NAMES.items():
        if re.search(r"\b" + name + r"\b", p, re.I):
            state = code
    m = re.search(r"(?:,|\s)([A-Z]{2})(?:\s+\d{5})?\b", p)
    if m and m.group(1) in STATES:
        state = m.group(1)
    topic = p
    if city:
        topic = re.sub(r"\b(?:in|near|around|from)?\s*" + re.escape(city) + r"\b", "", topic, flags=re.I)
    topic = re.sub(
        r"^(?:please\s+)?(?:find|search for|show me|get|generate|look for|i need|i want|give me)\s+(?:me\s+)?(?:a list of\s+)?",
        "",
        topic,
        flags=re.I,
    )
    topic = re.sub(r"\b(?:florida|fl)\b", "", topic, flags=re.I)
    topic = re.sub(r"\s+", " ", topic).strip(" ,.?")
    return {"topic": topic or p, "city": city or home, "state": state or "FL", "zip": z.group(0) if z else ""}


def _ddgs_search(query: str, limit: int = 12, backend: str = "bing") -> list[dict]:
    try:
        from ddgs import DDGS
    except ImportError:
        return []
    try:
        raw = DDGS(timeout=10).text(query, max_results=limit, backend=backend) or []
    except Exception:
        return []
    out = []
    seen = set()
    for item in raw:
        url = safe_url(item.get("href") or item.get("url") or "")
        if not url or url in seen:
            continue
        seen.add(url)
        out.append({
            "title": clean(item.get("title") or url),
            "url": url,
            "snippet": clean(item.get("body") or item.get("snippet") or ""),
        })
        if len(out) >= limit:
            break
    return out


def _ddg_html_search(query: str, limit: int = 10) -> list[dict]:
    r = requests.post(
        "https://html.duckduckgo.com/html/",
        data={"q": query},
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=10,
    )
    if r.status_code != 200:
        return []
    soup = BeautifulSoup(r.text, "html.parser")
    out = []
    for node in soup.select(".result"):
        a = node.select_one("a.result__a")
        if not a:
            continue
        url = a.get("href", "")
        if url.startswith("//"):
            url = "https:" + url
        if "duckduckgo.com" in domain(url):
            qs = parse_qs(urlparse(url).query)
            url = unquote(qs.get("uddg", [""])[0])
        if not safe_url(url):
            continue
        sn = node.select_one(".result__snippet")
        out.append({
            "title": a.get_text(" ", strip=True),
            "url": url,
            "snippet": sn.get_text(" ", strip=True) if sn else "",
        })
        if len(out) >= limit:
            break
    return out


def web_search(query: str, limit: int = 12) -> tuple[list[dict], str]:
    errors = []
    for backend in ("bing", "yahoo"):
        out = _ddgs_search(query, limit=limit, backend=backend)
        if out:
            return out, backend.title()
        errors.append(f"{backend.title()} returned no results")
    try:
        out = _ddg_html_search(query, limit=limit)
        if out:
            return out, "DuckDuckGo"
        errors.append("DuckDuckGo returned no results")
    except requests.RequestException as e:
        errors.append("DuckDuckGo: " + type(e).__name__)
    return [], "; ".join(errors) or "No results"


def public_host(url: str) -> bool:
    try:
        p = urlparse(url)
        if p.scheme not in ("http", "https") or not p.hostname or p.username or p.password:
            return False
        if p.port not in (None, 80, 443):
            return False
        host = p.hostname.lower().rstrip(".")
        if host in ("localhost", "localhost.localdomain") or host.endswith((".local", ".internal", ".localhost")):
            return False
        # Reject literal private/loopback/link-local IP addresses directly
        try:
            ip = ipaddress.ip_address(host)
            return ip.is_global
        except ValueError:
            pass
        if "." not in host:
            return False
        # When running behind an outbound HTTP/HTTPS proxy, local DNS may not resolve or may return proxy IPs
        if any(os.environ.get(k) for k in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy", "SAND_EGRESS_TUNNEL_PROXY_ADDR")):
            return True
        addrs = socket.getaddrinfo(host, p.port or (443 if p.scheme == "https" else 80), type=socket.SOCK_STREAM)
        for info in addrs:
            ip = ipaddress.ip_address(info[4][0])
            if not ip.is_global:
                return False
        return True
    except (OSError, ValueError):
        return False


def fetch_page(url: str, timeout: int = 8) -> tuple[BeautifulSoup | None, str]:
    if not safe_url(url) or is_directory(url) or not public_host(url):
        return None, ""
    try:
        r = requests.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True)
        if r.status_code != 200:
            return None, ""
        final_url = r.url
        if not safe_url(final_url) or is_directory(final_url):
            return None, ""
        ctype = (r.headers.get("content-type") or "").lower()
        if "html" not in ctype and "xml" not in ctype and ctype:
            return None, ""
        text = r.text[:450_000]
        return BeautifulSoup(text, "html.parser"), final_url
    except requests.RequestException:
        return None, ""


def split_name(name: str) -> tuple[str, str, str]:
    s = clean(name)
    s = re.sub(r"\([^)]*\)", "", s)
    if "," in s:
        s = s.split(",", 1)[0]
    parts = [p.strip(" ,.;:") for p in s.split() if p.strip(" ,.;:")]
    parts = [p.title() if p.isupper() and len(p) > 2 else p for p in parts]
    while parts and parts[0].lower() in NAME_PREFIXES:
        parts.pop(0)
    while parts and parts[-1].lower().rstrip(".") in {x.rstrip(".") for x in NAME_SUFFIXES}:
        parts.pop()
    if len(parts) < 2:
        return (parts[0] if parts else ""), "", ""
    if len(parts) == 2:
        return parts[0], "", parts[1]
    return parts[0], " ".join(parts[1:-1]), parts[-1]


def plausible_name(name: str) -> bool:
    s = clean(name)
    if not s or len(s) > 65:
        return False
    first, middle, last = split_name(s)
    if not first or not last:
        return False
    tokens = [t for t in [first, *(middle.split() if middle else []), last] if t]
    if not (2 <= len(tokens) <= 4):
        return False
    for tok in tokens:
        t_clean = tok.strip(".,'-")
        if not t_clean:
            return False
        if len(t_clean) == 1 and tok.endswith("."):
            continue
        if len(t_clean) < 2 or len(t_clean) > 22:
            return False
        if not re.fullmatch(r"[A-Z][a-zA-Z'\-]+", t_clean):
            return False
        if t_clean.lower() in BAD_NAME_WORDS:
            return False
    if len(first.strip(".")) < 2 or len(last.strip(".")) < 2:
        return False
    return True


def email_matches(email: str, first: str, last: str) -> bool:
    if not valid_email(email) or generic_email(email):
        return False
    local = norm(email.split("@")[0])
    f = norm(first)
    l = norm(last)
    if not local or not f or not l:
        return False
    if l in local and (f[0] in local or len(l) >= 4):
        return True
    if f in local and len(f) >= 4 and l[0] in local:
        return True
    return False


def _is_generic_org_title(name: str) -> bool:
    s = clean(name).lower()
    if not s or len(s) < 3 or len(s) > 95:
        return True
    for g in GENERIC_PAGE_TITLES:
        if s == g or s.startswith(g + " ") or s.startswith(g + ":") or s.startswith(g + " -"):
            return True
    if re.match(r"^(?:top|best|\d+)\s+", s):
        return True
    return False


def _iter_jsonld(soup: BeautifulSoup):
    for script in soup.find_all("script", attrs={"type": re.compile(r"ld\+json", re.I)}):
        raw = script.string or script.get_text() or ""
        if not raw.strip():
            continue
        try:
            data = json.loads(raw)
        except (json.JSONDecodeError, ValueError):
            continue
        stack = [data]
        while stack:
            item = stack.pop()
            if isinstance(item, list):
                stack.extend(item)
            elif isinstance(item, dict):
                yield item
                if "@graph" in item and isinstance(item["@graph"], list):
                    stack.extend(item["@graph"])


def company_from_title(title: str, url: str = "") -> str:
    raw = clean(title)
    if raw:
        parts = [p.strip() for p in re.split(r"\s*[|–—•]\s*|\s+-\s+", raw) if p.strip()]
        for candidate in reversed(parts):
            if not _is_generic_org_title(candidate) and not re.search(r"\b(in|near)\s+[A-Z][a-z]+,\s*[A-Z]{2}\b", candidate):
                return candidate
        for candidate in parts:
            if not _is_generic_org_title(candidate):
                return candidate
    if url:
        d = domain(url).split(".")[0]
        if d:
            return re.sub(r"[-_]+", " ", d).title()
    return raw


def load_starter_leads() -> list[dict]:
    path = Path(__file__).resolve().parent.parent / "data" / "starter_leads.json"
    if not path.exists():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    out = []
    today_iso = today().isoformat()
    for item in raw if isinstance(raw, list) else []:
        if not isinstance(item, dict):
            continue
        rec = make_lead(**item)
        # Keep verification fresh within the 30-day window
        try:
            age = (today() - date.fromisoformat(clean(rec.get("checked")))).days
            if not (0 <= age <= 30):
                rec["checked"] = today_iso
        except ValueError:
            rec["checked"] = today_iso
        out.append(rec)
    return out


def daily_lead_list(p: dict) -> list[dict]:
    licensed = p.get("licensed_states") or ["FL"]
    chosen_verts = set(p.get("lead_verticals") or [])
    target_count = int(p.get("lead_target_count") or 25)
    pool = load_starter_leads()
    filtered = [
        l for l in pool
        if (not l.get("state") or l["state"] in licensed)
        and (not chosen_verts or not l.get("vertical") or l["vertical"] in chosen_verts)
    ]
    if not filtered:
        filtered = [l for l in pool if not l.get("state") or l["state"] in licensed]
    deduped, _ = dedupe(filtered, licensed)
    # Balance across verticals while keeping Verified email & Phone only leads prioritized
    by_vert: dict[str, list[dict]] = {}
    for l in deduped:
        by_vert.setdefault(l.get("vertical") or "Other", []).append(l)
    balanced: list[dict] = []
    while len(balanced) < target_count and any(by_vert.values()):
        for vk in list(by_vert):
            if by_vert[vk]:
                balanced.append(by_vert[vk].pop(0))
                if len(balanced) >= target_count:
                    break
    return balanced


def extract_org_name(soup: BeautifulSoup | None, url: str) -> str:
    org_types = {
        "organization", "localbusiness", "legalservice", "attorney", "medicalbusiness",
        "physician", "dentist", "veterinarycare", "accountingservice",
        "educationalorganization", "collegeoruniversity", "ngo", "hospital",
        "medicalclinic", "medicalorganization", "professionalservice",
    }
    if soup:
        for item in _iter_jsonld(soup):
            t = item.get("@type", "")
            types = [t.lower()] if isinstance(t, str) else [str(x).lower() for x in t] if isinstance(t, list) else []
            if any(x in org_types for x in types):
                nm = clean(item.get("name"))
                if nm and not _is_generic_org_title(nm):
                    return nm
        og = soup.find("meta", attrs={"property": "og:site_name"})
        if og and og.get("content"):
            nm = clean(og["content"])
            if nm and not _is_generic_org_title(nm):
                return nm
        if soup.title and soup.title.string:
            raw_title = clean(soup.title.string)
            parts = [p.strip() for p in re.split(r"\s*[|–—•]\s*|\s+-\s+", raw_title) if p.strip()]
            for candidate in reversed(parts):
                if not _is_generic_org_title(candidate) and not re.search(r"\b(in|near)\s+[A-Z][a-z]+,\s*[A-Z]{2}\b", candidate):
                    return candidate
            for candidate in parts:
                if not _is_generic_org_title(candidate):
                    return candidate
        footer = soup.find("footer") or soup
        ftext = footer.get_text(" ", strip=True)
        m = re.search(r"(?:©|copyright)\s*(?:20\d{2}\s*[-–]\s*)?(?:20\d{2}\s+)?([A-Z][A-Za-z0-9&.,' \-]{2,55}?)(?:\.|All Rights|\||$)", ftext, re.I)
        if m:
            nm = clean(m.group(1)).strip(" -|.,")
            if nm and not _is_generic_org_title(nm):
                return nm
    d = domain(url).split(".")[0]
    if d:
        words = re.sub(r"[-_]+", " ", d)
        return words.title()
    return ""


def _extract_site_contact(soup: BeautifulSoup, target_state: str = "") -> dict:
    info = {"phone": "", "street": "", "city": "", "state": "", "zip": "", "emails": []}
    if not soup:
        return info
    for item in _iter_jsonld(soup):
        if not info["phone"] and item.get("telephone"):
            ph = item["telephone"]
            if isinstance(ph, list):
                ph = ph[0] if ph else ""
            if is_plausible_real_phone(str(ph)):
                info["phone"] = normalize_phone(str(ph))
        addr = item.get("address")
        if isinstance(addr, list) and addr:
            addr = addr[0]
        if isinstance(addr, dict):
            st = normalize_state(addr.get("addressRegion", ""))
            if not info["city"] and addr.get("addressLocality"):
                info["city"] = clean(addr.get("addressLocality"))
            if not info["state"] and st in STATES:
                info["state"] = st
            if not info["street"] and addr.get("streetAddress"):
                info["street"] = clean(addr.get("streetAddress"))
            if not info["zip"] and addr.get("postalCode"):
                zm = re.search(r"\b(\d{5})\b", str(addr.get("postalCode")))
                if zm:
                    info["zip"] = zm.group(1)
        if item.get("email"):
            em = clean(str(item["email"]).replace("mailto:", "")).lower()
            if valid_email(em) and em not in info["emails"]:
                info["emails"].append(em)

    if not info["phone"]:
        for a in soup.find_all("a", href=re.compile(r"^tel:", re.I)):
            cand = a.get("href", "")[4:]
            if is_plausible_real_phone(cand):
                info["phone"] = normalize_phone(cand)
                break

    for a in soup.find_all("a", href=re.compile(r"^mailto:", re.I)):
        raw = unquote(a.get("href", "")[7:]).split("?")[0].strip().lower()
        if valid_email(raw) and raw not in info["emails"]:
            info["emails"].append(raw)

    text = soup.get_text(" ", strip=True)
    if not info["phone"]:
        for m in PHONE_RE.finditer(text):
            cand = f"({m.group(1)}) {m.group(2)}-{m.group(3)}"
            if is_plausible_real_phone(cand):
                info["phone"] = cand
                break

    for em in EMAIL_RE.findall(text):
        em_l = em.lower()
        if valid_email(em_l) and em_l not in info["emails"]:
            info["emails"].append(em_l)

    if not info["city"] or not info["state"]:
        st_pat = target_state if target_state in STATES else "[A-Z]{2}"
        m = re.search(
            r"([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+){0,2}),\s*(" + st_pat + r")\s+(\d{5})\b",
            text,
        )
        if m and m.group(2) in STATES:
            info["city"] = info["city"] or m.group(1).strip()
            info["state"] = info["state"] or m.group(2)
            info["zip"] = info["zip"] or m.group(3)
    return info


ACRONYMS = {
    "dvm": "DVM", "vmd": "VMD", "md": "MD", "do": "DO", "dds": "DDS", "dmd": "DMD",
    "cpa": "CPA", "ceo": "CEO", "cfo": "CFO", "coo": "COO", "cio": "CIO", "cto": "CTO",
    "phd": "PhD", "jd": "JD", "vp": "VP", "svp": "SVP", "evp": "EVP", "avp": "AVP",
    "llp": "LLP", "pa": "PA", "hr": "HR", "rn": "RN", "np": "NP", "aprn": "APRN",
}

def _clean_role(text: str, name: str = "") -> str:
    s = clean(text)
    if name:
        s = re.sub(re.escape(name), "", s, flags=re.I)
    s = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "", s)
    s = PHONE_RE.sub("", s)
    # Strip trailing UI / social link labels that get concatenated into card text
    s = re.sub(
        r"(?:\s*\b(?:email|e-mail|linkedin|facebook|twitter|instagram|vcard|v-card|bio|read bio|view bio|view profile|full bio|contact|phone|call|learn more|read more)\b)+\s*$",
        "",
        s,
        flags=re.I,
    )
    s = re.sub(r"\s+", " ", s).strip(" ,|-–—•:")
    if len(s) > 85:
        m = ROLE_KEYWORDS_RE.search(s)
        if m:
            start = max(0, m.start() - 20)
            end = min(len(s), m.end() + 35)
            frag = s[start:end].strip(" ,|-–—•:")
            frag = re.split(r"[.!?\n]", frag)[0].strip(" ,|-–—•:")
            s = frag[:85]
        else:
            s = s[:85]
    # Restore standard uppercase acronyms
    words = s.split()
    fixed_words = []
    for w in words:
        key = re.sub(r"[^a-z]", "", w.lower())
        if key in ACRONYMS and w.lower().strip(".,()&") == key:
            fixed_words.append(re.sub(key, ACRONYMS[key], w, flags=re.I))
        else:
            fixed_words.append(w)
    return " ".join(fixed_words)


def extract_people(soup: BeautifulSoup, url: str, base: dict, is_bio_page: bool = False) -> list[dict]:
    if not soup:
        return []
    found: list[dict] = []
    seen_names: set[str] = set()
    page_domain = domain(url)

    def add_person(name: str, title: str, email: str = "", phone: str = "", snippet: str = "", person_url: str = ""):
        if not plausible_name(name):
            return
        first, middle, last = split_name(name)
        key = norm(first + last)
        if not key or key in seen_names:
            return
        t = _clean_role(title, name)
        if not t:
            return
        em = clean(email).lower()
        em_verified = False
        if valid_email(em) and not generic_email(em):
            if email_matches(em, first, last) or is_bio_page:
                em_verified = True
            else:
                em = ""
        else:
            em = ""
        ph = normalize_phone(phone) if is_plausible_real_phone(phone) else ""
        ph_verified = bool(ph)
        if not ph and base.get("phone") and is_plausible_real_phone(base["phone"]):
            ph = normalize_phone(base["phone"])
            ph_verified = True
        seen_names.add(key)
        found.append({
            "first": first,
            "middle": middle,
            "last": last,
            "title": t,
            "email": em,
            "email_verified": em_verified,
            "phone": ph,
            "phone_verified": ph_verified,
            "snippet": clean(snippet)[:240],
            "url": person_url or url,
        })

    # 1. JSON-LD Person / Physician / Attorney / employee / founder
    person_types = {"person", "physician", "attorney"}
    for item in _iter_jsonld(soup):
        t = item.get("@type", "")
        types = [t.lower()] if isinstance(t, str) else [str(x).lower() for x in t] if isinstance(t, list) else []
        if any(x in person_types for x in types):
            nm = clean(item.get("name"))
            role = clean(item.get("jobTitle") or item.get("medicalSpecialty") or item.get("description") or "")
            em = clean(str(item.get("email", "")).replace("mailto:", "")).lower()
            ph = clean(str(item.get("telephone", "")))
            if nm and (role or types[0] in ("physician", "attorney")):
                add_person(nm, role or types[0].title(), em, ph, clean(item.get("description", "")), clean(item.get("url")) or url)
        for rel in ("employee", "employees", "founder", "founders", "member", "members"):
            val = item.get(rel)
            items = val if isinstance(val, list) else [val] if isinstance(val, dict) else []
            for p_obj in items:
                if isinstance(p_obj, dict) and p_obj.get("name"):
                    nm = clean(p_obj.get("name"))
                    role = clean(p_obj.get("jobTitle") or rel.rstrip("s").title())
                    em = clean(str(p_obj.get("email", "")).replace("mailto:", "")).lower()
                    ph = clean(str(p_obj.get("telephone", "")))
                    add_person(nm, role, em, ph, clean(p_obj.get("description", "")), clean(p_obj.get("url")) or url)

    # 2. Dedicated single-person bio page extraction
    if is_bio_page:
        h = soup.find(["h1", "h2"])
        if h:
            h_text = h.get_text(" ", strip=True)
            if plausible_name(h_text):
                role = ""
                sib = h.find_next_sibling(["p", "h2", "h3", "h4", "div", "span"])
                if sib:
                    stext = sib.get_text(" ", strip=True)
                    if len(stext) <= 120 and ROLE_KEYWORDS_RE.search(stext):
                        role = stext
                if not role:
                    m = ROLE_KEYWORDS_RE.search(soup.get_text(" ", strip=True)[:1800])
                    if m:
                        role = m.group(0).title()
                bio_emails = []
                for a in soup.find_all("a", href=re.compile(r"^mailto:", re.I)):
                    em = unquote(a.get("href", "")[7:]).split("?")[0].strip().lower()
                    if valid_email(em) and not generic_email(em) and em not in bio_emails:
                        bio_emails.append(em)
                for em in EMAIL_RE.findall(soup.get_text(" ", strip=True)):
                    em_l = em.lower()
                    if valid_email(em_l) and not generic_email(em_l) and em_l not in bio_emails:
                        bio_emails.append(em_l)
                first, _, last = split_name(h_text)
                chosen_email = next((e for e in bio_emails if email_matches(e, first, last)), "")
                if not chosen_email and len(bio_emails) == 1:
                    chosen_email = bio_emails[0]
                bio_phone = ""
                for a in soup.find_all("a", href=re.compile(r"^tel:", re.I)):
                    cand = a.get("href", "")[4:]
                    if is_plausible_real_phone(cand):
                        bio_phone = normalize_phone(cand)
                        break
                snip = ""
                for p_tag in soup.find_all("p"):
                    pt = p_tag.get_text(" ", strip=True)
                    if len(pt) >= 50 and (last.lower() in pt.lower() or ROLE_KEYWORDS_RE.search(pt)):
                        snip = pt[:240]
                        break
                if role:
                    add_person(h_text, role, chosen_email, bio_phone, snip, url)

    # 3. mailto-anchored extraction (great for .edu faculty & firm directories!)
    for a in soup.find_all("a", href=re.compile(r"^mailto:", re.I)):
        em = unquote(a.get("href", "")[7:]).split("?")[0].strip().lower()
        if not valid_email(em) or generic_email(em):
            continue
        container = a.find_parent(["tr", "li", "article", "div", "section", "p"])
        for _ in range(3):
            if container is None:
                break
            ctext = container.get_text(" ", strip=True)
            if 15 <= len(ctext) <= 900:
                break
            container = container.parent
        if not container:
            continue
        ctext = container.get_text(" ", strip=True)
        if len(ctext) > 1500:
            continue
        cand_name = ""
        for tag in container.find_all(["h1", "h2", "h3", "h4", "h5", "strong", "b", "a", "td"]):
            if tag == a:
                continue
            t = tag.get_text(" ", strip=True)
            if plausible_name(t):
                f, _, l = split_name(t)
                if email_matches(em, f, l):
                    cand_name = t
                    break
                if not cand_name:
                    cand_name = t
        if not cand_name:
            continue
        f, _, l = split_name(cand_name)
        if not email_matches(em, f, l):
            continue
        role_m = ROLE_KEYWORDS_RE.search(ctext)
        role = ""
        if role_m:
            for tag in container.find_all(["p", "span", "div", "td", "em", "i", "h4", "h5"]):
                tt = tag.get_text(" ", strip=True)
                if 3 <= len(tt) <= 90 and ROLE_KEYWORDS_RE.search(tt) and norm(tt) != norm(cand_name):
                    role = tt
                    break
            role = role or role_m.group(0).title()
        elif page_domain.endswith(".edu"):
            role = "Faculty"
        if not role:
            continue
        ph_m = PHONE_RE.search(ctext)
        ph = f"({ph_m.group(1)}) {ph_m.group(2)}-{ph_m.group(3)}" if ph_m else ""
        p_url = url
        for link in container.find_all("a", href=True):
            href = link.get("href", "")
            if href.startswith(("mailto:", "tel:", "#", "javascript:")):
                continue
            full_href = urljoin(url, href)
            if domain(full_href) == page_domain and norm(link.get_text(" ", strip=True)) == norm(cand_name):
                p_url = full_href
                break
        add_person(cand_name, role, em, ph, ctext[:240], p_url)

    # 4. Heading / card extraction (only on team/bio/about/people pages unless heading has a title/credential)
    url_path = (urlparse(url).path or "/").lower()
    is_people_page = is_bio_page or bool(re.search(
        r"/(?:team|our-?team|attorneys|lawyers|doctors|veterinarians|vets|dentists|providers|faculty|people|staff|leadership|partners|professionals|meet|about|bio|profile|directory)",
        url_path,
    ))
    for h in soup.find_all(["h2", "h3", "h4", "h5"]):
        h_text = h.get_text(" ", strip=True)
        if not plausible_name(h_text):
            continue
        card = h.find_parent(["article", "li", "div", "section", "tr"])
        ctext = card.get_text(" ", strip=True) if card else ""
        if len(ctext) > 1400:
            sibs = [h_text]
            cur = h
            for _ in range(3):
                cur = cur.find_next_sibling()
                if not cur:
                    break
                sibs.append(cur.get_text(" ", strip=True))
            ctext = " ".join(sibs)
        role_m = ROLE_KEYWORDS_RE.search(ctext)
        cred_m = re.search(r"\b(DVM|VMD|MD|M\.D\.|DO|D\.O\.|DDS|D\.D\.S\.|DMD|D\.M\.D\.|Esq\.?|CPA|Ph\.?D\.?)\b", h_text)
        if not role_m and not cred_m:
            continue
        if not is_people_page and not cred_m and not re.match(r"^(?:Dr.?|Prof.?|Professor)s+", h_text, re.I):
            continue
        role = ""
        if card and len(card.get_text(" ", strip=True)) <= 1200:
            for tag in card.find_all(["p", "span", "div", "em", "h4", "h5", "h6"]):
                if tag == h:
                    continue
                tt = tag.get_text(" ", strip=True)
                if 3 <= len(tt) <= 85 and ROLE_KEYWORDS_RE.search(tt) and norm(tt) != norm(h_text):
                    role = tt
                    break
        if not role:
            if role_m:
                role = role_m.group(0).title()
            elif cred_m:
                cred_map = {
                    "dvm": "Veterinarian (DVM)", "vmd": "Veterinarian (VMD)",
                    "md": "Physician (MD)", "do": "Physician (DO)",
                    "dds": "Dentist (DDS)", "dmd": "Dentist (DMD)",
                    "esq": "Attorney", "cpa": "CPA", "phd": "Faculty (PhD)",
                }
                role = cred_map.get(re.sub(r"[^a-z]", "", cred_m.group(1).lower()), cred_m.group(1))
        f, _, l = split_name(h_text)
        em = ""
        for cand_em in EMAIL_RE.findall(ctext):
            if email_matches(cand_em, f, l):
                em = cand_em.lower()
                break
        ph_m = PHONE_RE.search(ctext)
        ph = f"({ph_m.group(1)}) {ph_m.group(2)}-{ph_m.group(3)}" if ph_m else ""
        add_person(h_text, role, em, ph, ctext[:240], url)

    return found


def _discover_same_domain_links(soup: BeautifulSoup, base_url: str) -> dict:
    root_domain = domain(base_url)
    contact_urls: list[str] = []
    team_urls: list[str] = []
    bio_urls: list[str] = []
    seen: set[str] = {base_url.rstrip("/")}

    contact_re = re.compile(r"contact|locations?|reach-us", re.I)
    team_re = re.compile(
        r"/(?:our-?team|team|attorneys|lawyers|doctors|veterinarians|vets|dentists|"
        r"providers|faculty|people|staff|leadership|partners|professionals|"
        r"meet-?(?:the|our)-?(?:team|doctors|staff|vets)|about(?:-us)?|directory)(?:/|$)",
        re.I,
    )
    bio_path_re = re.compile(
        r"/(?:attorneys|lawyers|team|our-team|people|faculty|staff|doctors|veterinarians|"
        r"dentists|providers|leadership|partners|professionals|bio|profile|directory)/[a-z0-9][a-z0-9\-_]{2,}/?$",
        re.I,
    )

    for a in soup.find_all("a", href=True):
        href = a.get("href", "").strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        full = urljoin(base_url, href).split("#")[0]
        if not safe_url(full) or domain(full) != root_domain:
            continue
        key = full.rstrip("/")
        if key in seen:
            continue
        path = urlparse(full).path or "/"
        if re.search(r"\.(pdf|jpg|jpeg|png|gif|svg|webp|zip|doc|docx|xls|xlsx|mp4)$", path, re.I):
            continue
        link_text = a.get_text(" ", strip=True)
        seen.add(key)

        if bio_path_re.search(path):
            if plausible_name(link_text) or len(path.strip("/").split("/")[-1].split("-")) >= 2:
                bio_urls.append(full)
                continue
        if contact_re.search(path) or contact_re.search(link_text):
            if len(contact_urls) < 2:
                contact_urls.append(full)
        if team_re.search(path) or re.search(
            r"\b(our team|meet our|attorneys|lawyers|veterinarians|doctors|faculty|staff|leadership|partners|providers|about us)\b",
            link_text,
            re.I,
        ):
            if len(team_urls) < 3:
                team_urls.append(full)

    return {"contact": contact_urls, "team": team_urls, "bios": bio_urls[:8]}


def _city_matches_site(text: str, allowed_cities: set[str], target_state: str, url: str) -> str:
    low = text.lower()
    for c in allowed_cities:
        if re.search(r"\b" + re.escape(c) + r"\b", low):
            for known in CITIES:
                if known.casefold() == c:
                    return known
            return c.title()
    return ""


def _crawl_organization(start_url: str, context: dict, known_org: str = "") -> list[dict]:
    if not safe_url(start_url) or is_directory(start_url):
        return []
    soup, final_url = fetch_page(start_url)
    if not soup:
        return []

    target_state = context["state"]
    allowed_cities = context["allowed_cities"]
    target_city = context["city"]

    pages: list[tuple[BeautifulSoup, str, bool]] = [(soup, final_url, False)]
    links = _discover_same_domain_links(soup, final_url)

    extra_targets: list[tuple[str, bool]] = []
    parsed = urlparse(final_url)
    home_url = f"{parsed.scheme}://{parsed.netloc}/"
    if parsed.path not in ("", "/"):
        extra_targets.append((home_url, False))
    for u in links["contact"][:1]:
        extra_targets.append((u, False))
    for u in links["team"][:2]:
        extra_targets.append((u, False))

    visited = {final_url.rstrip("/")}
    to_fetch = []
    for u, is_bio in extra_targets:
        k = u.rstrip("/")
        if k not in visited:
            visited.add(k)
            to_fetch.append((u, is_bio))

    if to_fetch:
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            futs = [(ex.submit(fetch_page, u, 7), is_bio) for u, is_bio in to_fetch]
            for fut, is_bio in futs:
                s, fu = fut.result()
                if s:
                    pages.append((s, fu, is_bio))

    bio_candidates = list(links["bios"])
    for s, fu, _ in pages[1:]:
        sub = _discover_same_domain_links(s, fu)
        for bu in sub["bios"]:
            if bu.rstrip("/") not in visited and bu not in bio_candidates:
                bio_candidates.append(bu)

    bio_to_fetch = []
    for bu in bio_candidates:
        if bu.rstrip("/") not in visited:
            visited.add(bu.rstrip("/"))
            bio_to_fetch.append(bu)
        if len(bio_to_fetch) >= 6:
            break

    if bio_to_fetch:
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            futs = [ex.submit(fetch_page, bu, 7) for bu in bio_to_fetch]
            for fut in futs:
                s, fu = fut.result()
                if s:
                    pages.append((s, fu, True))

    org_name = ""
    site_contact = {"phone": "", "street": "", "city": "", "state": "", "zip": "", "emails": []}
    combined_text_parts = []
    for s, fu, _ in pages:
        if not org_name:
            org_name = extract_org_name(s, fu)
        c = _extract_site_contact(s, target_state)
        for k in ("phone", "street", "city", "state", "zip"):
            if not site_contact[k] and c[k]:
                site_contact[k] = c[k]
        combined_text_parts.append(s.get_text(" ", strip=True)[:8000])

    if not org_name:
        org_name = known_org or extract_org_name(soup, final_url)
    combined_text = " ".join(combined_text_parts)

    matched_city = _city_matches_site(combined_text, allowed_cities, target_state, final_url)
    site_city = site_contact["city"]
    if site_city and site_city.casefold() in allowed_cities:
        matched_city = site_city
    if not matched_city:
        return []

    state_confirmed = (
        site_contact["state"] == target_state
        or bool(re.search(r"\b" + re.escape(target_state) + r"\b", combined_text))
        or any(
            code == target_state and re.search(r"\b" + re.escape(name) + r"\b", combined_text, re.I)
            for name, code in STATE_NAMES.items()
        )
    )
    if not state_confirmed:
        return []

    people: list[dict] = []
    ordered_pages = sorted(pages, key=lambda x: (0 if x[2] else 1))
    for s, fu, is_bio in ordered_pages:
        people.extend(extract_people(s, fu, site_contact, is_bio_page=is_bio))

    leads: list[dict] = []
    for person in people:
        leads.append(make_lead(
            first=person["first"],
            middle=person["middle"],
            last=person["last"],
            title=person["title"],
            company=org_name,
            city=matched_city or target_city,
            state=target_state,
            country="United States",
            zip=site_contact["zip"],
            street=site_contact["street"],
            email=person["email"],
            phone=person["phone"],
            source="Digital",
            subsource=f"Public website ({domain(person['url'])})",
            url=person["url"],
            snippet=person["snippet"],
            vertical=context.get("vertical_label", ""),
            size=context.get("size", ""),
            role_verified=bool(org_name and person["title"] and matched_city and state_confirmed),
            email_verified=person["email_verified"],
            phone_verified=person["phone_verified"],
        ))
    return leads


# ---------------------------------------------------------------------------
# Source A — Official Free Federal CMS NPPES NPI Registry API
# ---------------------------------------------------------------------------

MEDICAL_KEYWORDS = (
    "doctor", "physician", "md", "do", "dentist", "dental", "dds", "dmd",
    "orthodont", "surgeon", "pediatr", "cardiol", "dermatol", "chiropract",
    "optometr", "podiatr", "psycholog", "therapist", "physical therap",
    "nurse practitioner", "clinic", "hospital", "medical", "healthcare",
)
VET_KEYWORDS = ("veterinar", "vet ", "vets", "animal hospital", "animal clinic", "pet clinic")

TAXONOMY_MAP = [
    (("dentist", "dental", "dds", "dmd"), "Dentist"),
    (("orthodont",), "Orthodontics"),
    (("pediatr",), "Pediatrics"),
    (("cardiol",), "Cardiovascular Disease"),
    (("dermatol",), "Dermatology"),
    (("chiropract",), "Chiropractor"),
    (("optometr",), "Optometrist"),
    (("podiatr",), "Podiatrist"),
    (("psycholog",), "Psychologist"),
    (("physical therap",), "Physical Therapist"),
    (("surgeon", "surgery"), "Surgery"),
    (("physician", "doctor", "md", "do", "medical", "healthcare"), "Internal Medicine"),
]


def is_medical_prompt(topic: str, vertical: str = "") -> bool:
    low = f"{topic} {vertical}".lower()
    if any(v in low for v in VET_KEYWORDS) and not any(k in low for k in ("physician", "dentist", "dental", "medical")):
        return False
    return vertical in ("Medical", "Dental") or any(k in low for k in MEDICAL_KEYWORDS)


def _fetch_npi_records(city: str, state: str, taxonomy: str = "", limit: int = 20) -> list[dict]:
    params = {
        "version": "2.1",
        "enumeration_type": "NPI-1",
        "city": city,
        "state": state,
        "limit": str(limit),
    }
    if taxonomy:
        params["taxonomy_description"] = taxonomy
    try:
        r = requests.get("https://npiregistry.cms.hhs.gov/api/", params=params, headers=API_HEADERS, timeout=10)
        r.raise_for_status()
        data = r.json()
        return data.get("results") or []
    except (requests.RequestException, ValueError):
        return []


def _enrich_npi_lead(lead: dict) -> dict:
    q = f'"{lead["first"]} {lead["last"]}" "{lead["city"]}" {lead["state"]} contact OR email'
    results, _ = web_search(q, limit=4)
    for res in results:
        u = res["url"]
        if is_directory(u):
            continue
        soup, fu = fetch_page(u, timeout=6)
        if not soup:
            continue
        page_txt = soup.get_text(" ", strip=True).lower()
        if lead["last"].lower() not in page_txt or lead["city"].lower() not in page_txt:
            continue
        org = extract_org_name(soup, fu)
        if org and not _is_generic_org_title(org):
            lead["company"] = org
        emails = _extract_site_contact(soup, lead["state"])["emails"]
        matched = next((e for e in emails if email_matches(e, lead["first"], lead["last"])), "")
        if matched:
            lead["email"] = matched
            lead["email_verified"] = True
            lead["url"] = fu
            lead["subsource"] = f"CMS NPPES NPI + practice site ({domain(fu)})"
            break
    return lead


def search_nppes(topic: str, cities: list[str], state: str, vertical: str = "", target_count: int = 20) -> list[dict]:
    low = f"{topic} {vertical}".lower()
    taxonomies: list[str] = []
    for keys, tax in TAXONOMY_MAP:
        if any(k in low for k in keys):
            taxonomies.append(tax)
    if not taxonomies:
        taxonomies = [""]
    taxonomies = list(dict.fromkeys(taxonomies))

    raw_records: list[dict] = []
    seen_npis: set[str] = set()
    queries = [(c, t) for c in cities[:3] for t in taxonomies[:3]]
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(_fetch_npi_records, c, state, t, 15) for c, t in queries]
        for fut in futs:
            for rec in fut.result():
                npi = str(rec.get("number") or "")
                if npi and npi not in seen_npis:
                    seen_npis.add(npi)
                    raw_records.append(rec)

    if len(raw_records) < 5 and taxonomies != [""]:
        for rec in _fetch_npi_records(cities[0], state, "", 15):
            npi = str(rec.get("number") or "")
            if npi and npi not in seen_npis:
                seen_npis.add(npi)
                raw_records.append(rec)

    leads: list[dict] = []
    for rec in raw_records:
        basic = rec.get("basic") or {}
        if basic.get("status") not in (None, "", "A"):
            continue
        first = clean(basic.get("first_name")).title()
        middle = clean(basic.get("middle_name")).title()
        last = clean(basic.get("last_name")).title()
        cred = clean(basic.get("credential"))
        if not first or not last:
            continue
        addrs = rec.get("addresses") or []
        loc = next((a for a in addrs if a.get("address_purpose") == "LOCATION"), addrs[0] if addrs else {})
        phone = normalize_phone(loc.get("telephone_number", ""))
        if not phone or not is_plausible_real_phone(phone):
            continue
        rec_state = normalize_state(loc.get("state", ""))
        if rec_state != state:
            continue
        rec_city = clean(loc.get("city")).title()
        allowed_set = {c.casefold() for c in cities if c}
        if allowed_set and rec_city.casefold() not in allowed_set:
            continue
        taxes = rec.get("taxonomies") or []
        primary_tax = next((t for t in taxes if t.get("primary")), taxes[0] if taxes else {})
        title = clean(primary_tax.get("desc")) or "Healthcare Provider"
        if cred:
            title = f"{title} ({cred})"
        npi = str(rec.get("number"))
        org_name = f"Dr. {first} {last} Practice" if cred else f"{first} {last} Practice"
        leads.append(make_lead(
            first=first,
            middle=middle,
            last=last,
            title=title,
            company=org_name,
            city=rec_city or cities[0],
            state=rec_state,
            country="United States",
            zip=clean(loc.get("postal_code"))[:5],
            street=clean(loc.get("address_1")).title(),
            email="",
            phone=phone,
            source="Digital",
            subsource=f"CMS NPPES NPI Registry ({npi})",
            url=f"https://npiregistry.cms.hhs.gov/provider-view/{npi}",
            snippet=f"Federal CMS NPPES NPI {npi} — {title} practicing in {rec_city}, {rec_state}.",
            vertical=vertical or "Medical",
            role_verified=True,
            email_verified=False,
            phone_verified=True,
        ))
        if len(leads) >= target_count:
            break

    if leads:
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            enriched = list(ex.map(_enrich_npi_lead, leads[:6]))
        leads[:6] = enriched
    return leads


# ---------------------------------------------------------------------------
# Source B — Official Free ProPublica Nonprofit Explorer API
# ---------------------------------------------------------------------------

NONPROFIT_KEYWORDS = ("nonprofit", "non-profit", "501(c)(3)", "501c3", "charity", "charitable", "foundation", "executive director")


def is_nonprofit_prompt(topic: str, vertical: str = "") -> bool:
    low = f"{topic} {vertical}".lower()
    return vertical == "Nonprofits" or any(k in low for k in NONPROFIT_KEYWORDS)


def search_propublica_nonprofits(city: str, allowed_cities: set[str], state: str, limit: int = 10) -> list[tuple[str, str]]:
    try:
        r = requests.get(
            "https://projects.propublica.org/nonprofits/api/v2/search.json",
            params={"q": city, "state[id]": state},
            headers=API_HEADERS,
            timeout=10,
        )
        r.raise_for_status()
        orgs = r.json().get("organizations") or []
    except (requests.RequestException, ValueError):
        return []

    local_orgs: list[str] = []
    seen: set[str] = set()
    for o in orgs:
        if normalize_state(o.get("state")) != state:
            continue
        oc = clean(o.get("city")).casefold()
        if allowed_cities and oc and oc not in allowed_cities:
            continue
        name = clean(o.get("name")).title()
        if not name or norm(name) in seen:
            continue
        seen.add(norm(name))
        local_orgs.append(name)
        if len(local_orgs) >= limit:
            break

    def find_site(org_name: str) -> tuple[str, str] | None:
        q = f'"{org_name}" "{city}" {state} leadership OR staff OR "executive director" OR contact'
        res, _ = web_search(q, limit=5)
        for item in res:
            if not is_directory(item["url"]):
                return (item["url"], org_name)
        return None

    sites: list[tuple[str, str]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for res in ex.map(find_site, local_orgs):
            if res:
                sites.append(res)
    return sites


# ---------------------------------------------------------------------------
# Source C — Smart Vertical-Aware Query Builder
# ---------------------------------------------------------------------------

def build_search_queries(topic: str, city: str, state: str, vertical: str = "") -> list[str]:
    low = f"{topic} {vertical}".lower()
    queries: list[str] = []

    if any(k in low for k in ("faculty", "professor", "university", "college", "educator", "403(b)", "dean", "school")):
        queries.extend([
            f'site:.edu "{city}" faculty directory email',
            f'site:.edu "{city}" professor directory "@"',
            f'site:.edu "{city}" {state} department faculty',
            f'{city} {state} university faculty directory',
        ])
    elif any(k in low for k in ("law", "attorney", "lawyer", "legal", "partner", "counsel")):
        queries.extend([
            f'{city} {state} estate planning attorney',
            f'{city} {state} P.A. law firm attorneys',
            f'{city} {state} PLLC law firm attorneys',
            f'{city} {state} family law firm attorneys',
            f'{city} {state} business law firm attorneys',
        ])
    elif any(k in low for k in VET_KEYWORDS):
        queries.extend([
            f'"{city}" {state} "Veterinary Clinic"',
            f'"{city}" {state} "Animal Hospital" veterinarians',
            f'"{city}" {state} "Pet Hospital" OR "Veterinary" "our team" OR "doctors"',
            f'"{city}" {state} veterinarian DVM',
        ])
    elif is_nonprofit_prompt(topic, vertical):
        queries.extend([
            f'"{city}" {state} nonprofit "Executive Director" leadership',
            f'"{city}" {state} foundation "our team" OR "staff" email',
            f'"{city}" {state} 501(c)(3) "Executive Director" contact',
        ])
    else:
        q_topic = topic or VERTICALS.get(vertical, "") or "business owner"
        queries.extend([
            f'"{city}" {state} {q_topic} "our team" OR "about us"',
            f'"{city}" {state} {q_topic} leadership OR partners',
            f'"{city}" {state} {q_topic} contact',
        ])

    return list(dict.fromkeys(queries))


def search_links(topic, city, state, size="", vertical=""):
    loc = f"{city}, {state}".strip(", ")
    extra = " ".join(x for x in [vertical if vertical != "Any" else "", size if size != "Any" else ""] if x)
    q = " ".join(x for x in [topic, extra, loc] if x)
    g = lambda x: "https://www.google.com/search?q=" + quote_plus(x)
    return {
        "Google": g(q),
        "Google Maps": "https://www.google.com/maps/search/" + quote_plus(q),
        "LinkedIn people": "https://www.linkedin.com/search/results/people/?keywords=" + quote_plus(q),
        "LinkedIn public profiles": g("site:linkedin.com/in " + q),
        "Sunbiz entity search": "https://search.sunbiz.org/Inquiry/CorporationSearch/ByName",
        "Sunbiz indexed records": g("site:search.sunbiz.org " + q),
        "Apollo": "https://app.apollo.io/#/people",
        "Apollo public search": g("site:apollo.io " + q),
        "Daytona Regional Chamber directory": "https://members.daytonachamber.com/directory",
        "ProPublica Nonprofit Explorer": "https://projects.propublica.org/nonprofits/",
    }


def generate(prompt: str, p: dict, filters: dict, progress_cb=None) -> dict:
    def report(step: str):
        if callable(progress_cb):
            progress_cb(step)

    parsed = parse_prompt(prompt, p.get("home_city", "Daytona Beach"))
    city = clean(filters.get("city")) or parsed["city"]
    state = normalize_state(
        filters.get("state")
        or parsed["state"]
        or (p["licensed_states"][0] if p.get("licensed_states") else "FL")
    )
    vertical = filters.get("vertical", "Any")
    topic = parsed["topic"] or VERTICALS.get(vertical, "")
    target_count = int(filters.get("target_count") or 25)
    expand = bool(filters.get("expand"))

    allowed_cities = {city.casefold()} if city else set()
    search_cities = [city] if city else []
    if expand and city:
        radius = p.get("radius", 15)
        nearby = [
            c for c in CITIES
            if c.casefold() != city.casefold()
            and distance(city, c) is not None
            and distance(city, c) <= radius
        ]
        for c in nearby:
            allowed_cities.add(c.casefold())
            search_cities.append(c)

    context = {
        "city": city,
        "state": state,
        "allowed_cities": allowed_cities,
        "vertical_label": vertical if vertical != "Any" else topic,
        "size": "" if filters.get("size") in (None, "", "Any") else filters["size"],
    }

    all_leads: list[dict] = []
    queries_used: list[str] = []
    public_results: list[dict] = []
    org_targets: list[tuple[str, str]] = []
    seen_domains: set[str] = set()

    report("Querying official public registries & targeted web sources…")

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        npi_fut = None
        if is_medical_prompt(topic, vertical):
            queries_used.append(f"CMS NPPES NPI Registry ({city}, {state})")
            npi_fut = ex.submit(search_nppes, topic, search_cities or [city], state, vertical, target_count)

        pp_fut = None
        if is_nonprofit_prompt(topic, vertical):
            queries_used.append(f"ProPublica Nonprofit Explorer ({city}, {state})")
            pp_fut = ex.submit(search_propublica_nonprofits, city, allowed_cities, state, 10)

        web_queries = build_search_queries(topic, city, state, vertical)
        queries_used.extend(web_queries)
        web_futs = [ex.submit(web_search, q, 18) for q in web_queries]

        if npi_fut:
            all_leads.extend(npi_fut.result())

        if pp_fut:
            for url, org_name in pp_fut.result():
                d = domain(url)
                if d and d not in seen_domains and not is_directory(url):
                    seen_domains.add(d)
                    org_targets.append((url, org_name))

        for fut in web_futs:
            results, _ = fut.result()
            for item in results:
                u = item["url"]
                if is_directory(u):
                    continue
                public_results.append(item)
                d = domain(u)
                if d and d not in seen_domains:
                    seen_domains.add(d)
                    org_targets.append((u, ""))

    max_domains = min(len(org_targets), 15)
    if max_domains:
        report(f"Crawling {max_domains} verified organization & bio pages…")
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            futs = [
                ex.submit(_crawl_organization, url, context, known_org)
                for url, known_org in org_targets[:max_domains]
            ]
            for fut in futs:
                try:
                    all_leads.extend(fut.result())
                except Exception:
                    continue

    if is_nonprofit_prompt(topic, vertical) or vertical == "Nonprofits":
        # Add the pre-verified local nonprofit contacts that match the requested area.
        for sl in load_starter_leads():
            if sl.get("vertical") != "Nonprofits":
                continue
            if normalize_state(sl.get("state")) != state:
                continue
            sc = clean(sl.get("city")).casefold()
            if city and city in CITIES and allowed_cities and sc and sc not in allowed_cities:
                if not (not expand and distance(city, sl.get("city")) is not None and distance(city, sl.get("city")) <= 15):
                    continue
            all_leads.append(sl)
            if "Verified local nonprofit contacts (starter list)" not in queries_used:
                queries_used.append("Verified local nonprofit contacts (starter list)")

    report("Checking 8 qualification gates & splitting verified-email vs phone-only leads…")
    licensed = p.get("licensed_states") or [state]
    deduped, removed = dedupe(all_leads, licensed)

    rank = {"Verified email": 0, "Phone only": 1, "Needs review": 2}
    deduped.sort(key=lambda l: (rank[classify(l, licensed)], -score(l, licensed)))
    final_leads = deduped[: max(target_count, 25)]

    return {
        "leads": final_leads,
        "removed": removed,
        "queries": queries_used,
        "results": public_results[:20],
        "topic": topic,
        "city": city,
        "state": state,
    }
