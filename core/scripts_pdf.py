from __future__ import annotations

import re
from collections import Counter

from fpdf import FPDF

from core.common import signature_block, today
from core.search import (
    clean,
    formal_greeting,
    normalize_phone,
    split_leads,
)

LIFE_FIXED_SCOPE = "Life & Fixed Products Only"


def _ascii(text: str) -> str:
    """Convert Unicode punctuation into clean Latin-1/ASCII so core Helvetica never fails."""
    s = str(text or "")
    replacements = {
        "\u2014": " - ",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "*",
        "\u2026": "...",
        "\u00a0": " ",
        "\u2011": "-",
    }
    for k, v in replacements.items():
        s = s.replace(k, v)
    return s.encode("latin-1", errors="replace").decode("latin-1")


def _slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", clean(text).lower()).strip("_")
    return s[:48] or "lead_list"


def detect_lead_vertical(lead: dict | None = None, list_context: dict | None = None) -> str:
    parts = []
    if lead:
        parts.extend([
            clean(lead.get("title")),
            clean(lead.get("company")),
            clean(lead.get("vertical")),
            clean(lead.get("url")),
            clean(lead.get("subsource")),
        ])
    if list_context:
        parts.extend([
            clean(list_context.get("prompt")),
            clean(list_context.get("topic")),
            clean(list_context.get("vertical")),
        ])
    low = " ".join(parts).lower()
    if any(k in low for k in ("veterinar", "dvm", "vmd", "animal hospital", "animal clinic", "petfolk", "pet clinic")):
        return "veterinary"
    if any(k in low for k in ("professor", "faculty", "university", "college", ".edu", "educator", "403(b)", "dean", "provost", "ucf")):
        return "faculty"
    if any(k in low for k in ("dentist", "dental", "dds", "dmd", "physician", "nppes", "npiregistry", "medical", "orthodont", "surgeon", "cardiolog", "pediatr", "dermatol", "chiropract", "optometr", "podiatr", "psycholog", "m.d.", "d.o.")):
        return "medical"
    if any(k in low for k in ("attorney", "lawyer", "law firm", "law office", "esq", "counsel", "litigation", "p.a.", "pllc", "legal")):
        return "legal"
    if any(k in low for k in ("nonprofit", "non-profit", "501(c)(3)", "501c3", "foundation", "charity", "executive director", "economic partnership", "propublica")):
        return "nonprofit"
    return "custom"


VERTICAL_DISPLAY = {
    "faculty": ("Higher-Ed Faculty & Educators", "university faculty and educators"),
    "medical": ("Physicians & Dentists", "physicians and dentists"),
    "legal": ("Law Firm Partners & Attorneys", "law firm partners and attorneys"),
    "veterinary": ("Veterinary Clinic Owners", "veterinary clinic owners and doctors"),
    "nonprofit": ("501(c)(3) Nonprofit Leaders", "nonprofit executives and leaders"),
    "custom": ("Local Business Owners & Professionals", "local business owners and professionals"),
}


def summarize_list_context(p: dict, leads: list[dict] | None = None, list_context: dict | None = None) -> dict:
    leads = leads or []
    ctx = list_context or {}
    home_city = clean(p.get("home_city")) or "Daytona Beach"
    default_state = (p.get("licensed_states") or ["FL"])[0]

    # Detect cities from exported leads or list_context
    lead_cities = [clean(l.get("city")) for l in leads if clean(l.get("city"))]
    lead_states = [clean(l.get("state")) for l in leads if clean(l.get("state"))]
    top_cities = [c for c, _ in Counter(lead_cities).most_common(3)]
    city = clean(ctx.get("city")) or (top_cities[0] if top_cities else home_city)
    state = clean(ctx.get("state")) or (Counter(lead_states).most_common(1)[0][0] if lead_states else default_state)
    cities_label = ", ".join(top_cities) if len(top_cities) > 1 else city

    # Detect dominant vertical across the exported leads (or context if leads is empty)
    if leads:
        v_counts = Counter(detect_lead_vertical(l, ctx) for l in leads)
        dominant_vertical = v_counts.most_common(1)[0][0]
    else:
        dominant_vertical = detect_lead_vertical(None, ctx)

    raw_topic = clean(ctx.get("topic")) or clean(ctx.get("prompt"))
    if raw_topic:
        # Clean leading verbs and trailing city/state from prompt for crisp phrasing
        cleaned_topic = re.sub(
            r"^(?:please\s+)?(?:find|search for|show me|get|generate|look for)\s+",
            "",
            raw_topic,
            flags=re.I,
        ).strip(" .")
        if city:
            cleaned_topic = re.sub(r"\b(?:in|near|around)\s+" + re.escape(city) + r"(?:,?\s*" + re.escape(state) + r")?\b", "", cleaned_topic, flags=re.I).strip(" ,.")
        cleaned_topic = re.sub(r"\b" + re.escape(state) + r"\b$", "", cleaned_topic).strip(" ,.")
    else:
        cleaned_topic = ""

    if dominant_vertical == "custom" and cleaned_topic:
        audience_title = cleaned_topic.title()
        audience_phrase = cleaned_topic.lower()
    else:
        audience_title, audience_phrase = VERTICAL_DISPLAY[dominant_vertical]
        if cleaned_topic and len(cleaned_topic) <= 55:
            audience_title = cleaned_topic.title()

    label = f"{audience_title} in {cities_label}, {state}"
    slug = _slug(f"{audience_title}_{city}") if (leads or raw_topic) else "vertical_templates"
    return {
        "label": label,
        "slug": slug,
        "dominant_vertical": dominant_vertical,
        "audience_title": audience_title,
        "audience_phrase": audience_phrase,
        "city": city,
        "cities_label": cities_label,
        "state": state,
        "raw_prompt": clean(ctx.get("prompt")),
    }


def pdf_filename(p: dict, leads: list[dict] | None = None, list_context: dict | None = None) -> str:
    summary = summarize_list_context(p, leads, list_context)
    return f"Email_Templates_and_Scripts_{summary['slug']}_{today():%Y%m%d}.pdf"


def _vertical_value_angle(vertical: str, audience_phrase: str, is_life_fixed: bool) -> dict[str, str]:
    extra = (
        ""
        if is_life_fixed
        else " We can also coordinate broader long-term retirement planning alongside your guaranteed fixed income floor."
    )
    if vertical == "faculty":
        return {
            "email_angle": (
                "Many faculty members I meet have built strong university retirement benefits over the years, and sometimes also have older plans from prior institutions, "
                "yet want to explore how a guaranteed, pension-like fixed lifetime income floor ('self-pensioning') and family life protection fit alongside what they already have in place."
                + extra
            ),
            "phone_angle": (
                "coordinating existing university or prior-institution benefits, family life protection, "
                "and building a guaranteed, pension-like fixed lifetime income floor for retirement"
            ),
            "vm_angle": "family life protection and guaranteed fixed retirement income options that complement university benefits",
        }
    if vertical == "medical":
        return {
            "email_angle": (
                "Between caring for patients and managing a busy clinical schedule, many physicians and dentists tell me they rarely have time to review "
                "whether their family life protection, long-term care planning, and a carved-out guaranteed fixed lifetime income stream ('self-pensioning') "
                "are aligned alongside what they have already built."
                + extra
            ),
            "phone_angle": (
                "reviewing family life protection, long-term care planning, and carving out a predictable, "
                "guaranteed fixed lifetime income floor alongside their existing plans"
            ),
            "vm_angle": "family protection, long-term care, and guaranteed fixed lifetime income planning for clinicians",
        }
    if vertical == "legal":
        return {
            "email_angle": (
                "I work with local attorneys and firm partners on practical family and partnership life protection, long-term care planning, "
                "and building a guaranteed, pension-like fixed income stream for retirement - including coordinating older benefit plans from prior firms or public service."
                + extra
            ),
            "phone_angle": (
                "family and partnership life protection, coordinating prior benefit plans, "
                "and establishing a predictable, guaranteed fixed lifetime income floor"
            ),
            "vm_angle": "partner life protection and guaranteed fixed income planning for attorneys",
        }
    if vertical == "veterinary":
        return {
            "email_angle": (
                "Many veterinary clinic owners and doctors I speak with have put tremendous energy into building their practice, and want to make sure their practice protection "
                "(such as key-person or buy-sell life coverage), family protection, and a personal guaranteed fixed lifetime income floor outside the clinic are set up cleanly."
                + extra
            ),
            "phone_angle": (
                "practice continuity life coverage (key-person or buy-sell), family protection, "
                "and building a personal guaranteed fixed lifetime income floor outside the clinic"
            ),
            "vm_angle": "practice continuity life protection and guaranteed fixed retirement income for veterinary clinic leaders",
        }
    if vertical == "nonprofit":
        return {
            "email_angle": (
                "Nonprofit leaders often spend all day taking care of their mission and staff, while having very little time to look at how to supplement "
                "nonprofit benefits with family life protection, long-term care planning, and a guaranteed, pension-like fixed lifetime income floor."
                + extra
            ),
            "phone_angle": (
                "supplementing nonprofit benefits with family life protection, long-term care planning, "
                "and a guaranteed, pension-like fixed lifetime income floor"
            ),
            "vm_angle": "family life protection and guaranteed fixed retirement income options for nonprofit leaders",
        }
    # Custom audience (e.g. bakery owners, contractors, CPAs, restaurant owners)
    return {
        "email_angle": (
            f"I work with {audience_phrase} on practical business continuity life protection (key-person and buy-sell coverage), "
            "family and long-term care protection, and establishing a predictable, guaranteed fixed lifetime income floor ('self-pensioning') outside the business."
            + extra
        ),
        "phone_angle": (
            f"helping {audience_phrase} with business continuity life protection, family protection, "
            "and building a predictable, guaranteed fixed lifetime income floor"
        ),
        "vm_angle": f"business continuity life protection and guaranteed fixed retirement income for {audience_phrase}",
    }


def personalized_lead_email(l: dict, p: dict, list_summary: dict) -> tuple[str, str]:
    sender = clean(p.get("display_name")) or "Zachary Kitsch"
    sender_title = clean(p.get("title")) or "Financial Professional"
    scope = p.get("registration_scope", LIFE_FIXED_SCOPE)
    is_life_fixed = scope == LIFE_FIXED_SCOPE

    greeting = formal_greeting(l)
    company = clean(l.get("company")) or "your organization"
    title = clean(l.get("title"))
    city = clean(l.get("city")) or list_summary["city"]
    vertical = detect_lead_vertical(l, list_summary)
    angles = _vertical_value_angle(vertical, list_summary["audience_phrase"], is_life_fixed)

    role_phrase = f"as {title} at {company}" if title else f"at {company}"
    prior = clean(l.get("prior"))
    prior_timing = clean(l.get("prior_timing"))
    prior_line = ""
    if prior and prior_timing:
        prior_line = (
            f" I also noticed your earlier time with {prior} ({prior_timing}) - many professionals in that position "
            "find it helpful to review how older benefit plans coordinate with their current protection and guaranteed fixed income goals."
        )

    subject = f"Quick hello from {city} - {company}"
    body = "\n\n".join([
        greeting,
        f"I came across your profile {role_phrase} here in {city} and wanted to send a brief note.{prior_line}",
        angles["email_angle"],
        (
            "There is no fee or hourly charge to compare notes - evaluating a situation is complimentary, "
            "and New York Life compensates me only if someone chooses to participate. "
            "If a brief 15-minute conversation at your convenience is ever helpful, I would be glad to connect."
        ),
        "Warm regards,\n" + signature_block(p),
        "If you would prefer not to receive future emails from me, just reply and let me know.",
    ])
    return subject, body


def personalized_lead_phone_and_vm(l: dict, p: dict, list_summary: dict) -> tuple[str, str]:
    sender = clean(p.get("display_name")) or "Zachary Kitsch"
    scope = p.get("registration_scope", LIFE_FIXED_SCOPE)
    is_life_fixed = scope == LIFE_FIXED_SCOPE

    gr = formal_greeting(l).rstrip(",")
    company = clean(l.get("company")) or "your organization"
    title = clean(l.get("title")) or "a leader"
    city = clean(l.get("city")) or list_summary["city"]
    vertical = detect_lead_vertical(l, list_summary)
    angles = _vertical_value_angle(vertical, list_summary["audience_phrase"], is_life_fixed)

    phone_opener = (
        f"{gr}, this is {sender} with New York Life here in {city}. "
        f"I saw your work as {title} at {company} and wanted to briefly introduce myself. "
        f"I work with local professionals on {angles['phone_angle']}. "
        "Evaluating a situation is completely complimentary with no fee or hourly rate - "
        "would a quick 15-minute introductory call next week ever be helpful?"
    )
    voicemail = (
        f"Hello {gr.replace('Dear ', '').replace('Hi ', '')}, this is {sender} with New York Life in {city}. "
        f"I saw your profile at {company} and wanted to say a quick hello. "
        f"I help local professionals with {angles['vm_angle']}. "
        "No rush at all - if a complimentary 15-minute conversation is ever useful, you can reach me at [Your Phone]. Have a great week."
    )
    return phone_opener, voicemail


class _ScriptsPDF(FPDF):
    def __init__(self, header_title: str, scope_label: str):
        super().__init__(orientation="P", unit="mm", format="Letter")
        self._header_title = _ascii(header_title)
        self._scope_label = _ascii(scope_label)
        self.set_auto_page_break(auto=True, margin=15)
        self.set_margins(15, 15, 15)

    def header(self):
        if self.page_no() == 1:
            return
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(100, 110, 125)
        self.cell(0, 6, f"{self._header_title}  |  Scope: {self._scope_label}", align="L")
        self.ln(8)
        self.set_text_color(20, 32, 46)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(110, 120, 135)
        self.cell(0, 6, f"Page {self.page_no()}  |  One-to-One Outreach Guide  |  New York Life", align="C")
        self.set_text_color(20, 32, 46)

    def section_heading(self, title: str):
        self.ln(3)
        self.set_fill_color(16, 34, 59)
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 11)
        self.cell(0, 8, "  " + _ascii(title), fill=True, new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(20, 32, 46)
        self.ln(2)

    def sub_heading(self, title: str):
        self.ln(2)
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(16, 55, 92)
        self.multi_cell(0, 5.5, _ascii(title), new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(20, 32, 46)

    def body_text(self, text: str, italic: bool = False):
        self.set_font("Helvetica", "I" if italic else "", 9.5)
        self.multi_cell(0, 5, _ascii(text), new_x="LMARGIN", new_y="NEXT")
        self.ln(1.5)

    def script_box(self, label: str, text: str):
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(50, 65, 85)
        self.multi_cell(0, 4.8, _ascii(label), new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(20, 32, 46)
        self.set_fill_color(246, 248, 251)
        self.set_draw_color(210, 218, 228)
        self.set_font("Helvetica", "", 9)
        self.multi_cell(0, 4.8, _ascii(text), border=1, fill=True, padding=2.5, new_x="LMARGIN", new_y="NEXT")
        self.ln(2.5)


def _reference_vertical_templates(p: dict) -> list[dict]:
    sender = clean(p.get("display_name")) or "Zachary Kitsch"
    title = clean(p.get("title")) or "Financial Professional"
    city = clean(p.get("home_city")) or "Daytona Beach"
    is_life_fixed = p.get("registration_scope", LIFE_FIXED_SCOPE) == LIFE_FIXED_SCOPE
    sig = "Warm regards,\n" + signature_block(p) + "\n\nIf you would prefer not to receive future emails from me, just reply and let me know."

    specs = [
        ("faculty", "Higher-Ed Faculty & Educators", "Dear Professor [LastName],", "[University/College]"),
        ("medical", "Physicians & Dentists", "Dear Dr. [LastName],", "[Practice Name]"),
        ("legal", "Law Firm Partners & Attorneys", "Hi [FirstName],", "[Firm Name]"),
        ("veterinary", "Veterinary Clinic Owners", "Dear Dr. [LastName],", "[Clinic Name]"),
        ("nonprofit", "501(c)(3) Nonprofit Leaders", "Hi [FirstName],", "[Organization Name]"),
        ("custom", "Local Business Owners & CPAs", "Hi [FirstName],", "[Company Name]"),
    ]
    out = []
    for idx, (vkey, vlabel, greeting, org_ph) in enumerate(specs, 1):
        _, phrase = VERTICAL_DISPLAY[vkey]
        angles = _vertical_value_angle(vkey, phrase, is_life_fixed)
        out.append({
            "name": f"{idx}. {vlabel} (Greeting: {greeting})",
            "subject": f"Quick hello from {city} - {org_ph}",
            "email": (
                f"{greeting}\n\n"
                f"I came across your profile at {org_ph} here in {city} and wanted to send a brief note.\n\n"
                f"{angles['email_angle']}\n\n"
                "There is no fee or hourly charge to compare notes - evaluating a situation is complimentary, "
                "and New York Life compensates me only if someone chooses to participate. "
                "Would a brief 15-minute conversation at your convenience be helpful?\n\n"
                + sig
            ),
            "phone": (
                f"{greeting.rstrip(',')} - this is {sender} with New York Life here in {city}. "
                f"I work with local {phrase} on {angles['phone_angle']}. "
                "No sales pitch - would a brief 15-minute introductory call next week ever be useful?"
            ),
            "voicemail": (
                f"Hello, this is {sender} with New York Life in {city}. "
                f"I work with local {phrase} on {angles['vm_angle']}. "
                "If a complimentary 15-minute conversation is ever helpful, you can reach me at [Your Phone]."
            ),
        })
    return out


def _reply_scripts(p: dict) -> list[tuple[str, str]]:
    sender = clean(p.get("display_name")) or "Zachary Kitsch"
    return [
        (
            "Reply A: 'I'm already covered / I already have an advisor'",
            "Thank you for letting me know, and congratulations on having a trusted advisor and plan in place. "
            "I never look to replace what is already working well for someone - my outreach was simply about whether carving out a portion "
            "for predictable, guaranteed pension-like fixed lifetime income or supplemental life/long-term care protection could ever complement your current setup. "
            f"I work smoothly alongside existing advisors and CPAs. Wishing you a wonderful rest of the year! - {sender}",
        ),
        (
            "Reply B: 'My spouse handles our planning'",
            "That is wonderful - it sounds like you are in great hands! "
            "If the two of you ever want to look at New York Life's guaranteed fixed income or life protection options together as a supplemental piece, "
            f"I would be glad to be a resource anytime. Wishing you both all the best! - {sender}",
        ),
        (
            "Reply C: 'What do you charge? / Do you charge a fee?'",
            "Great question - I do not charge clients a fee or an hourly rate. "
            "Evaluating your situation and reviewing options is completely complimentary, and New York Life compensates me based on participation "
            f"only if you ever decide a solution makes sense for you. - {sender}",
        ),
        (
            "Reply D: Opt-Out / Unsubscribe Request (MANDATORY RULE)",
            "Reply briefly and politely confirming removal ('Thank you for letting me know - I have removed you from my list and will not reach out again.'), "
            "mark the lead 'Do not contact / opted out' in the Pipeline immediately, and never contact them again.",
        ),
    ]


def build_scripts_pdf(p: dict, leads: list[dict] | None = None, list_context: dict | None = None) -> bytes:
    leads = leads or []
    sender = clean(p.get("display_name")) or "Zachary Kitsch"
    title = clean(p.get("title")) or "Financial Professional"
    subtitle = clean(p.get("subtitle")) or f"{clean(p.get('home_city')) or 'Daytona Beach'} & Volusia & Flagler"
    scope = p.get("registration_scope", LIFE_FIXED_SCOPE)
    licensed = ", ".join(p.get("licensed_states") or ["FL"])
    is_life_fixed = scope == LIFE_FIXED_SCOPE

    summary = summarize_list_context(p, leads, list_context)
    groups, _ = split_leads(leads, p.get("licensed_states") or ["FL"]) if leads else ({"Verified email": [], "Phone only": [], "Needs review": []}, 0)
    ver_email = groups["Verified email"]
    phone_only = groups["Phone only"]
    has_exported_leads = bool(ver_email or phone_only)

    header_title = (
        f"{sender} - {summary['label']}"
        if has_exported_leads
        else f"{sender} - Email Templates & Outreach Scripts"
    )
    pdf = _ScriptsPDF(header_title, scope)
    pdf.add_page()

    # Title Banner
    pdf.set_fill_color(16, 34, 59)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 10, _ascii(f"  {sender} - Personalized Email Templates & Call Scripts"), fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9.5)
    banner_sub = (
        f"  Lead List: {summary['label']}  |  {len(ver_email)} Verified Email, {len(phone_only)} Phone-Only  |  {today().isoformat()}"
        if has_exported_leads
        else f"  {title}, New York Life  |  {subtitle}  |  Generated {today().isoformat()}"
    )
    pdf.cell(0, 7, _ascii(banner_sub), fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(20, 32, 46)
    pdf.ln(3)

    # Compliance & Registration Scope Banner
    pdf.set_fill_color(255, 248, 232)
    pdf.set_draw_color(215, 164, 73)
    pdf.set_font("Helvetica", "B", 9.2)
    scope_note = (
        f"REGISTRATION SCOPE: {scope}  |  LICENSED STATES: {licensed}\n"
        + (
            "IMPORTANT: Stay strictly within Life Insurance (whole life, term life, key-person/buy-sell), Fixed Annuities, "
            "Guaranteed Lifetime Income ('self-pensioning' / predictable fixed income floor), and Long-Term Care protection. "
            "Do NOT discuss or imply non-fixed market products until additional exams and registrations are active."
            if is_life_fixed
            else "Expanded registration scope enabled. Always follow New York Life compliance and required disclosures."
        )
        + "\nOUTREACH RULES: Send strictly one-to-one (never mass blasts). Verify current role and direct contact before sending. "
        "Never send cold outreach before 8:00 AM in the recipient's local time zone. Include your automatic NYL signature and opt-out line. "
        "Evaluating a situation is complimentary (no client fee or hourly rate); New York Life compensates you based on participation. "
        "Never promise anything beyond contractual guarantees."
    )
    pdf.multi_cell(0, 4.7, _ascii(scope_note), border=1, fill=True, padding=3, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    if has_exported_leads:
        # SECTION 1: Custom Outreach Playbook for THIS Exported Lead List
        pdf.section_heading(f"Section 1: Custom Outreach Playbook - {summary['label']}")
        pdf.body_text(
            f"Exported Lead List: {summary['label']} - {len(ver_email)} Verified Email, {len(phone_only)} Phone-Only. "
            "The campaign template and every individual draft below are tailored specifically to this list's audience, organizations, and local market.",
            italic=True,
        )
        dom = summary["dominant_vertical"]
        angles = _vertical_value_angle(dom, summary["audience_phrase"], is_life_fixed)
        sample_greeting = (
            "Dear Professor [LastName]," if dom == "faculty"
            else ("Dear Dr. [LastName]," if dom in ("medical", "veterinary") else "Hi [FirstName],")
        )
        sig = "Warm regards,\n" + signature_block(p) + "\n\nIf you would prefer not to receive future emails from me, just reply and let me know."
        campaign_email = (
            f"{sample_greeting}\n\n"
            f"I came across your profile at [Organization] here in {summary['cities_label']} and wanted to reach out briefly.\n\n"
            f"{angles['email_angle']}\n\n"
            "There is no fee or hourly charge to compare notes - evaluating a situation is complimentary, "
            "and New York Life compensates me only if someone chooses to participate. "
            "If a brief 15-minute conversation at your convenience would be helpful, I would love to connect.\n\n"
            + sig
        )
        campaign_phone = (
            f"{sample_greeting.rstrip(',')} - this is {sender} with New York Life here in {summary['cities_label']}. "
            f"I work with {summary['audience_phrase']} in {summary['cities_label']} on {angles['phone_angle']}. "
            "Evaluating a situation is complimentary with no fee - would a quick 15-minute introductory call next week ever be helpful?"
        )
        campaign_vm = (
            f"Hello, this is {sender} with New York Life in {summary['cities_label']}. "
            f"I work with {summary['audience_phrase']} on {angles['vm_angle']}. "
            "No rush at all - if a complimentary 15-minute conversation is ever helpful, you can reach me at [Your Phone]."
        )
        pdf.script_box(
            f"List Campaign Email Template ({summary['audience_title']})  |  Subject: Quick hello from {summary['city']} - [Organization]",
            campaign_email,
        )
        pdf.script_box(f"List Phone Call Opener ({summary['audience_title']})", campaign_phone)
        pdf.script_box(f"List Voicemail Script ({summary['audience_title']})", campaign_vm)

        # SECTION 2: Personalized One-to-One Drafts for EVERY Exported Lead (NO 30-lead cap!)
        pdf.add_page()
        pdf.section_heading(
            f"Section 2: Personalized One-to-One Drafts for Every Exported Lead ({len(ver_email)} Email, {len(phone_only)} Phone)"
        )
        if ver_email:
            pdf.sub_heading(f"Individualized One-to-One Email Drafts ({len(ver_email)} Verified-Email Leads)")
            for idx, l in enumerate(ver_email, 1):
                subj, body = personalized_lead_email(l, p, summary)
                header_line = (
                    f"{idx}. {l['first']} {l['last']} - {l['title']}, {l['company']} "
                    f"({l['city']}, {l['state']})  |  To: {l['email']}"
                )
                pdf.script_box(header_line, f"Subject: {subj}\n\n{body}")
        if phone_only:
            pdf.sub_heading(f"Tailored Phone Call Openers & Voicemails ({len(phone_only)} Phone-Only Leads)")
            for idx, l in enumerate(phone_only, 1):
                opener, vm = personalized_lead_phone_and_vm(l, p, summary)
                ph = normalize_phone(l.get("phone")) or clean(l.get("phone"))
                header_line = (
                    f"{idx}. {l['first']} {l['last']} - {l['title']}, {l['company']} "
                    f"({l['city']}, {l['state']})  |  Phone: {ph}"
                )
                pdf.script_box(header_line, f"LIVE CALL OPENER:\n{opener}\n\nVOICEMAIL SCRIPT:\n{vm}")

        # SECTION 3: Warm Reply Scripts & Opt-Out Protocol
        pdf.section_heading("Section 3: Warm One-to-One Reply Scripts & Opt-Out Protocol")
        for label, text in _reply_scripts(p):
            pdf.script_box(label, text)

        # SECTION 4: General Vertical Reference Library
        pdf.add_page()
        pdf.section_heading("Section 4: General Vertical Reference Library")
        for v in _reference_vertical_templates(p):
            pdf.sub_heading(v["name"])
            pdf.script_box(f"Reference Email  |  Subject: {v['subject']}", v["email"])
            pdf.script_box("Phone Opener", v["phone"])
            pdf.script_box("Voicemail", v["voicemail"])
    else:
        # Pre-search general vertical template guide
        pdf.section_heading("Section 1: Vertical Email Templates & Phone / Voicemail Scripts")
        pdf.body_text(
            "Generate or select a lead list to automatically personalize Section 1 & Section 2 to that exact exported list. "
            "Use 'Dear Dr. LastName,' for physicians, dentists, veterinarians, and PhDs; 'Dear Professor LastName,' for university faculty; "
            "and 'Hi FirstName,' for business owners, attorneys, and nonprofit leaders.",
            italic=True,
        )
        for v in _reference_vertical_templates(p):
            pdf.sub_heading(v["name"])
            pdf.script_box(f"One-to-One Email  |  Subject: {v['subject']}", v["email"])
            pdf.script_box("Phone Call Opener", v["phone"])
            pdf.script_box("Voicemail Script", v["voicemail"])

        pdf.section_heading("Section 2: Warm One-to-One Reply Scripts & Opt-Out Protocol")
        for label, text in _reply_scripts(p):
            pdf.script_box(label, text)

    return bytes(pdf.output())
