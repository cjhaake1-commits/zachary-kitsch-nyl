from __future__ import annotations

import base64
import copy
import csv
import io
import json
import math
import re
import zlib
from datetime import datetime
from urllib.parse import urlparse, quote_plus
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

TZ = ZoneInfo("America/New_York")

def now():
    return datetime.now(TZ)

def today():
    return now().date()

# Approximate city centers, used only for radius filtering.
CITIES = {
    "Daytona Beach": (29.2108, -81.0228, "Volusia County", ["32114", "32117", "32118", "32119", "32120", "32124"]),
    "Daytona Beach Shores": (29.1761, -80.9828, "Volusia County", ["32118"]),
    "Ormond Beach": (29.2858, -81.0559, "Volusia County", ["32174", "32176"]),
    "Ormond-by-the-Sea": (29.3491, -81.0665, "Volusia County", ["32176"]),
    "Holly Hill": (29.2436, -81.0376, "Volusia County", ["32117"]),
    "South Daytona": (29.1658, -81.0045, "Volusia County", ["32119"]),
    "Port Orange": (29.1383, -80.9956, "Volusia County", ["32127", "32128", "32129"]),
    "Ponce Inlet": (29.0964, -80.9370, "Volusia County", ["32127"]),
    "New Smyrna Beach": (29.0258, -80.9270, "Volusia County", ["32168", "32169", "32170"]),
    "Edgewater": (28.9889, -80.9023, "Volusia County", ["32132", "32141"]),
    "Oak Hill": (28.8647, -80.8540, "Volusia County", ["32759"]),
    "DeLand": (29.0283, -81.3031, "Volusia County", ["32720", "32721", "32723", "32724"]),
    "Orange City": (28.9489, -81.2987, "Volusia County", ["32763"]),
    "DeBary": (28.8831, -81.3087, "Volusia County", ["32713"]),
    "Deltona": (28.9005, -81.2637, "Volusia County", ["32725", "32738"]),
    "Palm Coast": (29.5845, -81.2078, "Flagler County", ["32135", "32137", "32164"]),
    "Flagler Beach": (29.4749, -81.1270, "Flagler County", ["32136"]),
    "Bunnell": (29.4661, -81.2578, "Flagler County", ["32110"]),
}

def distance(a, b):
    if a not in CITIES or b not in CITIES:
        return None
    lat1, lon1 = map(math.radians, CITIES[a][:2])
    lat2, lon2 = map(math.radians, CITIES[b][:2])
    h = math.sin((lat2-lat1)/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2
    return 3958.8 * 2 * math.asin(math.sqrt(h))

GROUPS = {
    "COMMAND": ["Command Center", "Daily War Room", "Growth Plan", "Relationship Quarterback"],
    "TARGET MARKETS": ["501(c)(3) Nonprofits", "Networking Hub", "401(k) Rollover Center", "Email Scripts"],
    "PROSPECTING": ["Lead Generation", "Prospecting & Pipeline", "Lead Lists & Export", "Event Prospecting", "Event Schedule", "Opportunity Radar", "Group / Affinity Benefits", "Community Prospecting"],
    "MARKETING & NETWORK": ["Outreach Drafts", "Marketing Command Center", "Referral & LinkedIn Network", "Mailing & Targeting"],
    "INTELLIGENCE": ["Prospect Intelligence", "Meeting Intelligence", "Business & Networking Desk", "Market Monitor"],
    "EXECUTION & COACHING": ["Practice Strategy", "Sales Coach & Practice", "401(k) Rollover Playbook", "First-Sale Program", "Sales Autopilot", "Study Desk"],
    "PRACTICE": ["Customize My App"],
}
MODULES = [m for g in GROUPS.values() for m in g]
ICONS = {
    "Command Center":"📈","Daily War Room":"🎯","Growth Plan":"🏆","Relationship Quarterback":"🏈",
    "Lead Generation":"🔎","Prospecting & Pipeline":"🧭","Lead Lists & Export":"📋",
    "Event Prospecting":"🤝","Event Schedule":"🗓️","Opportunity Radar":"📡","Group / Affinity Benefits":"🏢",
    "Community Prospecting":"🌱","Outreach Drafts":"✍️","Marketing Command Center":"📣",
    "Referral & LinkedIn Network":"🔗","Mailing & Targeting":"📬","Prospect Intelligence":"🕵️",
    "Meeting Intelligence":"🎙️","Business & Networking Desk":"🏢","Market Monitor":"📊",
    "Practice Strategy":"💎","Sales Coach & Practice":"🎭","401(k) Rollover Playbook":"📘",
    "First-Sale Program":"🚀","Sales Autopilot":"⚡","Study Desk":"📚","Customize My App":"🎨",
    "501(c)(3) Nonprofits":"🏛️", "Networking Hub":"🤝", "401(k) Rollover Center":"🔁", "Email Scripts":"✉️",
}
THEMES = {
    "Clean light": dict(bg="#F7F9FC", panel="#FFFFFF", border="#D8DEE7", text="#14202E", muted="#465467", accent="#0B3A67"),
    "New York Life dark": dict(bg="#080B10", panel="#11161D", border="#27303B", text="#F4F7FB", muted="#AEB8C5", accent="#D7A449"),
    "Lake teal": dict(bg="#F3F8F6", panel="#FFFFFF", border="#C9DDD6", text="#12352F", muted="#3D5D55", accent="#0F766E"),
    "Midnight blue": dict(bg="#081426", panel="#10223B", border="#29415F", text="#F3F7FF", muted="#B5C4D8", accent="#78B7FF"),
    "Warm rose": dict(bg="#FFF8F6", panel="#FFFFFF", border="#EBD6D1", text="#3D2528", muted="#6B4D50", accent="#A33D62"),
}
TONES = ["Warm and curious", "Brief and professional", "Event follow-up"]
REGISTRATION_SCOPES = ["Life & Fixed Products Only", "Life, Fixed & Securities-Registered"]
LEAD_VERTICAL_OPTIONS = [
    "Nonprofits", "401(k) Rollover", "Networking / Referral Partners",
    "Education / 403(b)", "Medical", "Dental", "Veterinary", "Legal",
    "Accounting / CPA", "Real estate", "Construction / home services",
    "Women-owned businesses", "Technology", "Restaurants / hospitality",
]
DEFAULT = {
    "display_name": "Zachary Kitsch",
    "title": "Financial Professional",
    "subtitle": "Daytona Beach, Volusia County & Flagler County",
    "theme": "Clean light",
    "accent": "#0B3A67",
    "home_city": "Daytona Beach",
    "radius": 25,
    "niches": ["501(c)(3) nonprofits", "Networking and referral partners", "401(k) rollovers"],
    "tone": "Warm and curious",
    "language": "English",
    "licensed_states": ["FL"],
    "registration_scope": "Life & Fixed Products Only",
    "lead_verticals": ["Nonprofits", "401(k) Rollover", "Networking / Referral Partners"],
    "lead_target_count": 25,
    "contact_phone": "",
    "contact_email": "",
    "modules": MODULES.copy(),
    "bookmarks": [
        {"label": "Daytona Regional Chamber events", "url": "https://members.daytonachamber.com/events?oe=true"},
        {"label": "ProPublica Nonprofit Explorer", "url": "https://projects.propublica.org/nonprofits/"},
        {"label": "Florida WARN notices (layoffs)", "url": "https://reactwarn.floridajobs.org/WarnList/Records"},
        {"label": "Florida Sunbiz", "url": "https://search.sunbiz.org/Inquiry/CorporationSearch/ByName"},
    ],
}

def safe_url(value):
    value = str(value or "").strip()
    try:
        p = urlparse(value)
        return value if p.scheme in ("http", "https") and p.netloc else ""
    except ValueError:
        return ""

def validate_profile(data):
    if not isinstance(data, dict):
        raise ValueError("Preset must be a JSON object.")
    p = copy.deepcopy(DEFAULT)
    for key in ("display_name", "title", "subtitle"):
        if key in data:
            if not isinstance(data[key], str):
                raise ValueError(f"{key} must be text.")
            p[key] = data[key].strip()[:120]
    if not p["display_name"]:
        p["display_name"] = DEFAULT["display_name"]
    for key, options in (("theme", THEMES), ("home_city", CITIES), ("tone", TONES), ("language", ["English", "Spanish"]), ("registration_scope", REGISTRATION_SCOPES)):
        if key in data:
            if data[key] not in options:
                raise ValueError(f"Invalid {key}.")
            p[key] = data[key]
    if "accent" in data:
        if not isinstance(data["accent"], str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", data["accent"]):
            raise ValueError("Accent must be a six-digit hex color.")
        p["accent"] = data["accent"]
    if "radius" in data:
        try:
            p["radius"] = max(1, min(100, int(data["radius"])))
        except (TypeError, ValueError):
            raise ValueError("Radius must be a number.")
    for key in ("niches", "licensed_states", "modules"):
        if key in data:
            if not isinstance(data[key], list) or not all(isinstance(x, str) for x in data[key]):
                raise ValueError(f"{key} must be a list of text values.")
            p[key] = list(dict.fromkeys(x.strip()[:100] for x in data[key] if x.strip()))[:50]
    p["licensed_states"] = [x.upper() for x in p["licensed_states"] if x.upper() in STATES]
    if "lead_verticals" in data:
        if not isinstance(data["lead_verticals"], list) or not all(isinstance(x, str) for x in data["lead_verticals"]):
            raise ValueError("lead_verticals must be a list of text values.")
        chosen_v = [x for x in dict.fromkeys(data["lead_verticals"]) if x in LEAD_VERTICAL_OPTIONS]
        p["lead_verticals"] = chosen_v or DEFAULT["lead_verticals"].copy()
    if "lead_target_count" in data:
        try:
            tc = int(data["lead_target_count"])
            p["lead_target_count"] = tc if tc in (15, 25, 40) else 25
        except (TypeError, ValueError):
            raise ValueError("lead_target_count must be 15, 25, or 40.")
    for key in ("contact_phone", "contact_email"):
        if key in data:
            if not isinstance(data[key], str):
                raise ValueError(f"{key} must be text.")
            p[key] = data[key].strip()[:120]
    p["modules"] = [m for m in MODULES if m in p["modules"] or m in ("Command Center", "Customize My App")]
    if "bookmarks" in data:
        if not isinstance(data["bookmarks"], list):
            raise ValueError("Bookmarks must be a list.")
        p["bookmarks"] = []
        for b in data["bookmarks"][:30]:
            if not isinstance(b, dict) or not safe_url(b.get("url")):
                raise ValueError("Each bookmark needs an http or https URL.")
            p["bookmarks"].append({"label": str(b.get("label") or b["url"])[:80], "url": safe_url(b["url"])[:1000]})
    return p

STATES = "AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()

def encode_profile(p):
    raw = json.dumps(p, separators=(",", ":"), ensure_ascii=False).encode()
    return base64.urlsafe_b64encode(zlib.compress(raw)).decode()

def decode_profile(value):
    if len(value) > 20000:
        raise ValueError("Saved profile link is too large.")
    d = zlib.decompressobj()
    raw = d.decompress(base64.urlsafe_b64decode(value.encode()), 100000)
    return validate_profile(json.loads(raw))

def signature_block(p):
    """Signature lines for drafts. Phone and email appear only after they are entered in Customize My App."""
    lines = [p.get("display_name", ""), f"{p.get('title', 'Financial Professional')}, New York Life"]
    if p.get("contact_phone"):
        lines.append(p["contact_phone"])
    if p.get("contact_email"):
        lines.append(p["contact_email"])
    return "\n".join(x for x in lines if x)

def profile():
    return st.session_state.profile

def nearby_cities():
    p = profile()
    return sorted([c for c in CITIES if distance(p["home_city"], c) <= p["radius"]],
                  key=lambda c: distance(p["home_city"], c))

def store(name, default):
    if name not in st.session_state:
        st.session_state[name] = copy.deepcopy(default)
    return st.session_state[name]

def csv_safe(v):
    if v is None:
        return ""
    if isinstance(v, float) and math.isnan(v):
        return ""
    if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + v
    return v

def to_csv(rows, columns=None):
    if isinstance(rows, pd.DataFrame):
        df = rows.copy()
    else:
        df = pd.DataFrame(rows, columns=columns)
    if columns is not None:
        df = df.reindex(columns=columns)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(list(df.columns))
    for row in df.itertuples(index=False, name=None):
        w.writerow([csv_safe(v) for v in row])
    return buf.getvalue().encode("utf-8-sig")

def download(label, rows, filename, key, columns=None):
    st.download_button(label, to_csv(rows, columns), file_name=filename, mime="text/csv", key=key)

def table(rows, links=(), key=None):
    df = rows if isinstance(rows, pd.DataFrame) else pd.DataFrame(rows)
    if df.empty:
        st.info("No matching records.")
        return
    cfg = {c: st.column_config.LinkColumn(c) for c in links if c in df.columns}
    st.dataframe(df, hide_index=True, width="stretch", column_config=cfg, key=key)

def google(q):
    return "https://www.google.com/search?q=" + quote_plus(q)

def md_link(label, url):
    url = safe_url(url)
    label = re.sub(r"[\[\]<>*_\x60]", "", str(label))
    if not url:
        return label
    return f"[{label}](<{url.replace('>', '%3E').replace(' ', '%20')}>)"
