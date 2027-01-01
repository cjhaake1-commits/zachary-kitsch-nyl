import csv
import io
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from streamlit.testing.v1 import AppTest
from core.common import *
from core.search import *

def lead(**kw):
    base=dict(first="Jane",last="Example",title="Owner",company="Example Veterinary",city="Lake Mary",state="FL",
              country="United States",email="jane@example.com",phone="407-555-0123",source="Digital",
              subsource="Public web research",url="https://example.com/team",role_verified=True,email_verified=True,phone_verified=True)
    base.update(kw)
    return make_lead(**base)

def test_qualification_and_exports():
    good=lead()
    phone=lead(first="John",last="Sample",email="",email_verified=False)
    generic=lead(first="Mary",last="Generic",email="info@example.com",phone="",phone_verified=False)
    outside=lead(first="Alex",last="Outside",email="alex@example.com",state="GA")
    missing=lead(first="Pat",last="Prior",email="pat@example.com",prior="Previous employer")
    duplicate=lead(first="Janet",last="Other")
    duplicate2=lead(email="jane2@example.com")
    groups,removed=split_leads([good,phone,generic,outside,missing,duplicate,duplicate2],["FL"])
    assert [l["first"] for l in groups["Verified email"]]==["Jane"]
    assert [l["first"] for l in groups["Phone only"]]==["John"]
    assert len(groups["Needs review"])==3
    assert removed==2
    rows=list(csv.reader(io.StringIO(to_csv(salesforce_rows(groups["Verified email"]),SF_COLUMNS).decode("utf-8-sig"))))
    assert rows[0]==SF_COLUMNS
    assert len(rows)==2
    assert salesforce_rows([good])[0]["Work Phone"]=="(407) 555-0123"
    assert classify(lead(subsource="x"*256),["FL"])=="Needs review"
    assert classify(lead(country=""),["FL"])=="Needs review"
    assert classify(lead(do_not_contact=True),["FL"])=="Needs review"

def test_profile_roundtrip():
    p=validate_profile(dict(DEFAULT,display_name="Test User",theme="Clean light"))
    assert decode_profile(encode_profile(p))==p

def test_all_pages():
    at=AppTest.from_file(str(ROOT/"app.py"),default_timeout=30).run()
    assert not at.exception
    for name in MODULES:
        at.session_state["navigate_to"]=name
        at.run()
        assert not at.exception, (name,[e.message for e in at.exception])

def test_customize_and_direct_link():
    at=AppTest.from_file(str(ROOT/"app.py"),default_timeout=30)
    at.query_params["customize"]="1"
    at.run()
    assert not at.exception
    assert any("Customize My App" in t.value for t in at.title)
    next(t for t in at.text_input if t.label=="Display name").set_value("Melissa Test")
    next(b for b in at.button if b.label=="Save my customization").click()
    at.run()
    assert not at.exception
    assert at.session_state["profile"]["display_name"]=="Melissa Test"
    encoded=at.query_params["settings"]
    if isinstance(encoded,list): encoded=encoded[0]
    other=AppTest.from_file(str(ROOT/"app.py"),default_timeout=30)
    other.query_params["settings"]=encoded
    other.run()
    assert not other.exception
    assert other.session_state["profile"]["display_name"]=="Melissa Test"

def test_lead_page_with_records():
    at=AppTest.from_file(str(ROOT/"app.py"),default_timeout=30).run()
    at.session_state["leads"]=[lead(),lead(first="John",last="Sample",email="",email_verified=False)]
    at.session_state["navigate_to"]="Lead Generation"
    at.run()
    assert not at.exception
    assert [m.value for m in at.metric][:3]==["1","1","0"]


def test_directory_blocklist_and_org_name():
    from bs4 import BeautifulSoup
    for blocked in (
        "https://www.findlaw.com/attorneys/lake-mary",
        "https://bizprofile.net/fl/lake-mary/acme",
        "https://clearlyrated.ai/about",
        "https://www.linkedin.com/in/jane-doe",
        "https://www.topnpi.com/fl/lake-mary",
        "https://www.wikihow.com/Find-a-Dentist",
    ):
        assert is_directory(blocked), blocked
    assert not is_directory("https://lakeemmaanimalhospital.com/our-veterinarians/")
    assert not is_directory("https://nursing.ucf.edu/people/elizabeth-ammann/")

    soup = BeautifulSoup(
        "<html><head><title>Meet Our Veterinarians | Lake Emma Animal Hospital</title></head><body></body></html>",
        "html.parser",
    )
    assert extract_org_name(soup, "https://lakeemmaanimalhospital.com/our-veterinarians/") == "Lake Emma Animal Hospital"

    soup_ld = BeautifulSoup(
        '<html><head><title>Attorneys</title><script type="application/ld+json">{"@type":"LegalService","name":"David Law Group, P.A."}</script></head><body></body></html>',
        "html.parser",
    )
    assert extract_org_name(soup_ld, "https://davidlaw.com/attorneys/") == "David Law Group, P.A."


def test_extract_people_edu_and_shared_clinic_phone():
    from bs4 import BeautifulSoup
    html = """
    <html><body>
      <table>
        <tr>
          <td><a href="/people/jane-smith/">Jane Smith</a></td>
          <td>Associate Professor</td>
          <td><a href="mailto:jane.smith@ucf.edu">jane.smith@ucf.edu</a></td>
          <td>(407) 823-2660</td>
        </tr>
      </table>
    </body></html>
    """
    soup = BeautifulSoup(html, "html.parser")
    ppl = extract_people(soup, "https://nursing.ucf.edu/faculty/", {"phone": "(407) 823-2660"})
    assert len(ppl) == 1
    assert ppl[0]["first"] == "Jane" and ppl[0]["last"] == "Smith"
    assert ppl[0]["email"] == "jane.smith@ucf.edu" and ppl[0]["email_verified"] is True
    assert ppl[0]["phone"] == "(407) 823-2660" and ppl[0]["phone_verified"] is True

    d1 = lead(first="Tami", last="Groberg", email="", email_verified=False, phone="(407) 333-2901", phone_verified=True)
    d2 = lead(first="Claudia", last="Calderon", email="", email_verified=False, phone="(407) 333-2901", phone_verified=True)
    groups, _ = split_leads([d1, d2], ["FL"])
    assert len(groups["Phone only"]) == 2


def test_formal_greeting_and_draft_starter():
    doc = lead(first="Tami", last="Groberg", title="Veterinarian (DVM)", company="Lake Emma Animal Hospital", city="Lake Mary")
    prof = lead(first="Frances", last="Armstrong", title="Clinical Assistant Professor", company="UCF", city="Orlando")
    owner = lead(first="Tim", last="Giuliani", title="President & CEO", company="Orlando Economic Partnership", city="Orlando")
    assert formal_greeting(doc) == "Dear Dr. Groberg,"
    assert formal_greeting(prof) == "Dear Professor Armstrong,"
    assert formal_greeting(owner) == "Hi Tim,"
    subj, body = outreach_draft_starter(doc, {"display_name": "Melissa Millan", "title": "Financial Professional", "home_city": "Lake Mary"})
    assert "Lake Mary" in subj
    assert "Dear Dr. Groberg," in body
    assert "Melissa Millan" in body


def test_registration_scope_and_scripts_pdf():
    from core.scripts_pdf import build_scripts_pdf
    import zlib, re

    # 1. Default registration_scope is Life & Fixed Products Only
    assert DEFAULT["registration_scope"] == "Life & Fixed Products Only"
    p_fixed = validate_profile(dict(DEFAULT))
    assert p_fixed["registration_scope"] == "Life & Fixed Products Only"
    assert decode_profile(encode_profile(p_fixed))["registration_scope"] == "Life & Fixed Products Only"

    # 2. PDF generation in Life & Fixed Products Only mode returns valid >5KB PDF with ZERO prohibited terms
    sample_leads = [
        lead(first="Tami", last="Groberg", title="Veterinarian (DVM)", company="Lake Emma Animal Hospital", email="tgroberg@lakeemmavet.com", email_verified=True),
        lead(first="Leslie", last="Andujar", title="Dentist (DDS)", company="Dr. Leslie Andujar Practice", email="", email_verified=False, phone="(407) 547-1359", phone_verified=True),
    ]
    pdf_bytes = build_scripts_pdf(p_fixed, sample_leads)
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 5000

    # Decompress all PDF streams to inspect full rendered text
    streams = []
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf_bytes, re.S):
        try:
            streams.append(zlib.decompress(m.group(1)).decode("latin-1", errors="ignore"))
        except Exception:
            streams.append(m.group(1).decode("latin-1", errors="ignore"))
    full_text = "\n".join(streams).lower()
    assert "life & fixed products only" in full_text
    assert "dear dr. groberg" in full_text
    assert "tgroberg@lakeemmavet.com" in full_text
    for prohibited in (
        "variable annuity",
        "variable annuities",
        "mutual fund",
        "brokerage",
        "securities",
        "investment management",
        "investment planning",
        "series 7",
        "series 6",
        "nylife securities",
    ):
        assert prohibited not in full_text, f"Prohibited term leaked in Life & Fixed mode: {prohibited}"

    # 3. Switching registration_scope to Life, Fixed & Securities-Registered updates PDF cleanly
    p_reg = validate_profile(dict(DEFAULT, registration_scope="Life, Fixed & Securities-Registered"))
    assert p_reg["registration_scope"] == "Life, Fixed & Securities-Registered"
    pdf_reg = build_scripts_pdf(p_reg, sample_leads)
    assert pdf_reg.startswith(b"%PDF-")
    reg_streams = []
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf_reg, re.S):
        try:
            reg_streams.append(zlib.decompress(m.group(1)).decode("latin-1", errors="ignore"))
        except Exception:
            reg_streams.append(m.group(1).decode("latin-1", errors="ignore"))
    assert "life, fixed & securities-registered" in "\n".join(reg_streams).lower()


def test_pdf_personalizes_per_exported_list_and_no_cap():
    from core.scripts_pdf import build_scripts_pdf, pdf_filename
    import zlib, re

    def extract_text(pdf_bytes: bytes) -> str:
        streams = []
        for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf_bytes, re.S):
            try:
                streams.append(zlib.decompress(m.group(1)).decode("latin-1", errors="ignore"))
            except Exception:
                streams.append(m.group(1).decode("latin-1", errors="ignore"))
        return "\n".join(streams)

    p = validate_profile(dict(DEFAULT))
    prohibited = (
        "variable annuity", "variable annuities", "mutual fund", "brokerage",
        "securities", "investment management", "investment planning",
        "series 7", "series 6", "nylife securities",
    )

    # List 1: Veterinary Clinic Owners in Lake Mary FL
    vet_leads = [
        lead(first="Tami", last="Groberg", title="DVM", company="Lake Emma Animal Hospital", city="Lake Mary", state="FL", email="tgroberg@lakeemmavet.com", email_verified=True),
        lead(first="Claudia", last="Calderon", title="Partner Veterinarian", company="Petfolk Lake Mary", city="Lake Mary", state="FL", email="", email_verified=False, phone="(689) 400-8901", phone_verified=True),
    ]
    vet_ctx = {"prompt": "veterinary clinic owners in Lake Mary FL", "topic": "veterinary clinic owners", "city": "Lake Mary", "state": "FL"}
    vet_pdf = build_scripts_pdf(p, vet_leads, list_context=vet_ctx)
    vet_txt = extract_text(vet_pdf).lower()
    assert "veterinary clinic owners" in vet_txt
    assert "lake emma animal hospital" in vet_txt
    assert "key-person or buy-sell life coverage" in vet_txt
    assert "claudia calderon" in vet_txt and "voicemail script:" in vet_txt
    assert "veterinary" in pdf_filename(p, vet_leads, vet_ctx)

    # List 2: UCF Faculty in Orlando FL
    edu_leads = [
        lead(first="Frances", last="Armstrong", title="Clinical Assistant Professor", company="UCF College of Nursing", city="Orlando", state="FL", email="frances.armstrong@ucf.edu", email_verified=True, url="https://nursing.ucf.edu/people/frances-armstrong/"),
    ]
    edu_ctx = {"prompt": "university faculty in Orlando FL", "topic": "university faculty", "city": "Orlando", "state": "FL"}
    edu_pdf = build_scripts_pdf(p, edu_leads, list_context=edu_ctx)
    edu_txt = extract_text(edu_pdf).lower()
    assert "dear professor armstrong" in edu_txt
    assert "university retirement benefits" in edu_txt
    assert "ucf college of nursing" in edu_txt
    assert "university_faculty" in pdf_filename(p, edu_leads, edu_ctx)

    # List 3: Custom vertical — Bakery Owners in Winter Park FL (35 leads to verify NO 30-lead cap!)
    bakery_leads = [
        lead(
            first=f"Owner{i}",
            last=f"Baker{i}",
            title="Founder & Owner",
            company=f"Winter Park Bakery {i}",
            city="Winter Park",
            state="FL",
            email=f"owner{i}@wpbakery{i}.com" if i <= 20 else "",
            email_verified=(i <= 20),
            phone=f"(407) 555-{1000+i:04d}",
            phone_verified=True,
        )
        for i in range(1, 36)
    ]
    bakery_ctx = {"prompt": "bakery owners in Winter Park FL", "topic": "bakery owners", "city": "Winter Park", "state": "FL"}
    bakery_pdf = build_scripts_pdf(p, bakery_leads, list_context=bakery_ctx)
    bakery_txt = extract_text(bakery_pdf).lower()
    assert "bakery owners in winter park, fl" in bakery_txt
    assert "bakery_owners_winter_park" in pdf_filename(p, bakery_leads, bakery_ctx)
    # Confirm all 35 leads (both #20 email and #35 phone-only) appear — NO 30-lead cap!
    assert "owner20@wpbakery20.com" in bakery_txt
    assert "winter park bakery 35" in bakery_txt

    # Confirm genuinely distinct personalized language & zero prohibited securities terms across all 3 PDFs
    assert vet_txt != edu_txt and edu_txt != bakery_txt
    for label, txt in (("vet", vet_txt), ("edu", edu_txt), ("bakery", bakery_txt)):
        for term in prohibited:
            assert term not in txt, f"Prohibited term {term!r} leaked in {label} PDF"


def test_company_from_title_and_last_search_results_render():
    assert company_from_title("Meet Our Veterinarians | Lake Emma Animal Hospital") == "Lake Emma Animal Hospital"
    assert company_from_title("Attorneys - David Law Group, P.A.") == "David Law Group, P.A."
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    at.session_state["last_search"] = {
        "leads": [lead()],
        "removed": 0,
        "queries": ["Lake Mary FL veterinary clinic"],
        "results": [
            {"title": "Meet Our Veterinarians | Lake Emma Animal Hospital", "url": "https://lakeemmaanimalhospital.com/", "snippet": "Lake Mary veterinary clinic"}
        ],
        "topic": "veterinary clinic owners",
        "city": "Lake Mary",
        "state": "FL",
    }
    at.session_state["navigate_to"] = "Lead Generation"
    at.run()
    assert not at.exception, [e.message for e in at.exception]


def test_fresh_login_notification_and_live_starter_leads():
    # Fresh login immediately shows New Lead List Ready banner & pre-loads verified Central Florida leads
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not at.exception
    assert any("New Lead List Ready" in m.value for m in at.markdown)
    assert len(at.session_state["leads"]) > 0

    # Navigate to Lead Generation — leads are already live (not empty!)
    at.session_state["navigate_to"] = "Lead Generation"
    at.run()
    assert not at.exception
    verified_count = int(at.metric[0].value)
    phone_count = int(at.metric[1].value)
    assert (verified_count + phone_count) > 0

    # Filtering by a specific vertical updates displayed leads cleanly
    v_select = next(s for s in at.selectbox if "Filter active lead list by vertical" in s.label)
    if "Veterinary" in v_select.options:
        v_select.set_value("Veterinary").run()
        assert not at.exception
