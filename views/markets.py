import json
from pathlib import Path

import pandas as pd
import streamlit as st

from core.common import *
from core.search import load_starter_leads, split_leads, formal_greeting
from core import events_data as ed
from views import events

DATA = Path(__file__).resolve().parents[1] / "data"

def _load(name):
    try:
        return json.loads((DATA / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []

def _sig(p):
    return signature_block(p)

COMPLIANCE = (
    "Drafts only. Review each message, personalize it, and send one-to-one through approved New York Life channels "
    "after any required review. Nothing is sent from this app. Honor every opt-out permanently. Do not promise returns "
    "or describe non-guaranteed results as guaranteed, and stay within your registration scope."
)

def _script_text(s, p):
    return f"Subject: {s['subject']}\n\n{s['body'].replace('{signature}', _sig(p))}"

SCRIPTS = {
 "501(c)(3) nonprofits": [
  dict(name="Introduction to an executive director",
       subject="A quick hello from a New York Life agent in {city}",
       body="Dear {last_or_first},\n\nI hope your week is off to a good start. I'm {sender}, a New York Life agent here in the Daytona Beach area, and I've been learning about the work {org} does in our community.\n\nMany nonprofit leaders I speak with are thinking about how to protect the organization if a key person leaves, how to keep good staff, and how to plan for reserves and long-term gifts from donors. If any of that is on your mind, I'd be glad to share what I've learned and listen to what matters most to {org}.\n\nThe conversation is complimentary, and there's no obligation. Would a 20-minute call or coffee sometime in the next few weeks be helpful?\n\nWarm regards,\n{signature}\n\nIf you would prefer not to receive future emails from me, just reply and let me know."),
  dict(name="Key-person and staff retention (CFO or board chair)",
       subject="Planning for key people at {org}",
       body="Dear {last_or_first},\n\nI'm {sender} with New York Life in the Daytona Beach area. I'm reaching out because boards and finance leaders at local nonprofits often ask how to prepare for the loss of a key executive and how to keep valued staff for the long term.\n\nDepending on the organization's goals and budget, options can include key-person life insurance owned by the charity and retention arrangements such as 457(b) or 457(f) plans. Every situation is different, and any plan should be reviewed with the organization's attorney and accountant.\n\nIf it would be useful, I'd be happy to offer a complimentary overview for you or your board. Would you be open to a short conversation?\n\nWarm regards,\n{signature}\n\nIf you would prefer not to receive future emails from me, just reply and let me know."),
  dict(name="Endowment, reserves and donor legacy gifts",
       subject="Long-term giving and reserves at {org}",
       body="Dear {last_or_first},\n\nI'm {sender}, a New York Life agent serving Volusia and Flagler counties. I work with nonprofit leaders and their donors on long-term planning, including how reserves or endowment funds are held and how donors can leave a legacy through life insurance or annuity beneficiary designations.\n\nI'd enjoy hearing how {org} approaches these questions today. If a complimentary conversation would be helpful for you or your development team, I'd be glad to find a time that works for you.\n\nWarm regards,\n{signature}\n\nIf you would prefer not to receive future emails from me, just reply and let me know."),
  dict(name="Follow-up after meeting at a community event",
       subject="Good to meet you at {event}",
       body="Dear {last_or_first},\n\nIt was a pleasure meeting you at {event}. I enjoyed hearing about your work at {org}.\n\nAs I mentioned, I help nonprofit leaders look at key-person protection, staff retention, and donor legacy planning. If a complimentary conversation would be useful, I'd be glad to set one up at your convenience.\n\nWarm regards,\n{signature}\n\nIf you would prefer not to receive future emails from me, just reply and let me know."),
 ],
 "Networking and referral partners": [
  dict(name="After meeting at a chamber event",
       subject="Nice meeting you at {event}",
       body="Hi {first},\n\nIt was great meeting you at {event}. I enjoyed hearing about what you do at {org}.\n\nI'm {sender} with New York Life here in the Daytona Beach area. I always enjoy getting to know other local professionals, and I'd welcome the chance to learn more about your work over coffee. If it ever makes sense, I'd also be glad to be a resource for you or your clients.\n\nWould you be open to a short coffee in the next couple of weeks?\n\nBest regards,\n{signature}\n\nIf you would prefer not to receive future emails from me, just reply and let me know."),
  dict(name="Introduction to a CPA, attorney or banker",
       subject="Connecting with fellow {city} professionals",
       body="Dear {last_or_first},\n\nI'm {sender}, a New York Life agent in the Daytona Beach area. I work alongside CPAs, attorneys and bankers who want an additional resource for clients with questions about life insurance, retirement income, or charitable giving.\n\nI'd appreciate the chance to introduce myself and learn how you work with your clients. There's no cost to meet, and I'd be glad to work around your schedule.\n\nWarm regards,\n{signature}\n\nIf you would prefer not to receive future emails from me, just reply and let me know."),
  dict(name="Thank-you after a referral",
       subject="Thank you for the introduction",
       body="Hi {first},\n\nThank you for introducing me to {referral}. I appreciate your trust, and I'll keep you posted as appropriate and with their permission.\n\nPlease let me know if there's anything I can do to support you.\n\nBest regards,\n{signature}"),
 ],
 "401(k) rollovers": [
  dict(name="Recent job change",
       subject="A resource as you settle into your new role",
       body="Hi {first},\n\nCongratulations on your new position at {org}. A job change often means decisions about a retirement plan from a former employer, and it can help to see all the options side by side.\n\nI'm {sender} with New York Life in the Daytona Beach area. If it's helpful, I can offer a complimentary review of the choices that may be available to you, such as leaving the money in the former plan, moving it to a new employer's plan, or rolling it into an IRA. The right choice depends on your situation, including fees, services, and plan rules.\n\nWould a brief conversation be useful?\n\nBest regards,\n{signature}\n\nIf you would prefer not to receive future emails from me, just reply and let me know."),
  dict(name="Approaching or entering retirement",
       subject="Planning your retirement income",
       body="Dear {last_or_first},\n\nI'm {sender}, a New York Life agent here in the Daytona Beach area. Many people approaching retirement want to understand how their workplace retirement savings could fit into a retirement income plan.\n\nIf you'd like, I can offer a complimentary review of your options and the questions to ask before making any changes. There's no obligation, and any decision should be based on your goals and circumstances.\n\nWould a short conversation be helpful?\n\nWarm regards,\n{signature}\n\nIf you would prefer not to receive future emails from me, just reply and let me know."),
  dict(name="Separation, layoff or employer restructuring",
       subject="Understanding your retirement plan options",
       body="Hi {first},\n\nI'm {sender} with New York Life in the Daytona Beach area. When employment changes because of a layoff or restructuring, questions about a workplace retirement plan often come up at the same time as other financial decisions.\n\nIf it would help, I can offer a complimentary conversation about the options that may be available and what to consider, including taxes, fees, and access to your money. There's no pressure and no obligation.\n\nBest regards,\n{signature}\n\nIf you would prefer not to receive future emails from me, just reply and let me know."),
  dict(name="HR or benefits contact at a local employer",
       subject="Financial education for your employees",
       body="Dear {last_or_first},\n\nI'm {sender}, a New York Life agent in the Daytona Beach area. I'm reaching out to see whether {org} ever offers employees educational sessions on topics such as retirement planning, workplace benefits, or preparing for retirement.\n\nIf that would be useful, I'd be glad to discuss a complimentary educational session, subject to your organization's approval and New York Life review.\n\nWarm regards,\n{signature}\n\nIf you would prefer not to receive future emails from me, just reply and let me know."),
 ],
}

def _fill(text, p, **kw):
    vals = dict(sender=p["display_name"], city=p["home_city"], first="[First name]", last_or_first="[First name]",
                org="[Organization]", event="[Event name]", referral="[Referral name]")
    vals.update({k: v for k, v in kw.items() if v})
    vals["signature"]="{signature}"
    return text.format(**vals)

def _render_scripts(market, p, key):
    for i, s in enumerate(SCRIPTS[market]):
        with st.expander(s["name"], expanded=(i == 0)):
            body = _fill(s["body"], p)
            subject = _fill(s["subject"], p)
            text = f"Subject: {subject}\n\n{body.replace('{signature}', _sig(p))}"
            st.code(text, language=None, wrap_lines=True)
            st.download_button("Download this script", text, file_name=f"{key}_{i+1}.txt", key=f"{key}_{i}")

def scripts():
    p = profile()
    st.title("✉️ Email Scripts")
    st.write("Warm, low-pressure scripts for each target market. Fill in the bracketed placeholders, then review before sending.")
    if not p.get("contact_phone") and not p.get("contact_email"):
        st.info("Your phone and email are not in the signature yet. Add them in Customize My App and they will appear under your name.")
    tabs = st.tabs(list(SCRIPTS))
    for tab, market in zip(tabs, SCRIPTS):
        with tab:
            _render_scripts(market, p, "scripts_" + market.split()[0].replace("(", "").replace(")", "").replace("/", ""))
    st.warning(COMPLIANCE)

def nonprofits():
    p = profile()
    st.title("🏛️ 501(c)(3) Nonprofits")
    st.write("Executive directors, CFOs and boards of Volusia and Flagler County nonprofits. Start with the verified contacts below, then use Lead Generation to find more.")
    leads = [l for l in load_starter_leads() if l.get("vertical") == "Nonprofits" and (not l["state"] or l["state"] in p["licensed_states"])]
    groups, _ = split_leads(leads, p["licensed_states"])
    a, b, c = st.columns(3)
    a.metric("Verified starter contacts", len(groups["Verified email"]))
    orgs = _load("nonprofit_orgs.json")
    b.metric("Local nonprofits researched", len(orgs))
    c.metric("Gift annuity partners listed", len(_load("cga_partners.json")))

    st.subheader("Solutions to discuss")
    st.markdown(
        "- **Key-person coverage:** life insurance owned by the charity on an executive director or other key leader, where the charity has an insurable interest.\n"
        "- **Retention plans for key staff:** 457(b) and 457(f) deferred compensation, and similar arrangements, reviewed with the organization's counsel.\n"
        "- **Endowment and reserves:** charity-owned annuities for reserves, and endowment planning.\n"
        "- **Donor planned giving:** donors naming the charity as beneficiary of a life insurance policy or annuity, or gifting a policy.\n"
        "- **Charitable gift annuities:** a newer charity generally cannot issue its own gift annuities in Florida until it meets state requirements, so donors may use an established partner that pays the remainder to the charity."
    )

    st.subheader("Verified starter contacts")
    st.caption("Each contact's name, title and direct email were published on the organization's own website, checked January 1, 2027. Phones are the organization's published main line. Financials come from IRS filings via ProPublica Nonprofit Explorer.")
    rows = [{
        "Name": " ".join(x for x in [l["first"], l.get("middle", ""), l["last"]] if x),
        "Title": l["title"], "Organization": l["company"], "City": l["city"],
        "Email": l["email"], "Phone": l["phone"], "Source": l["url"], "Notes": l.get("notes", ""),
    } for l in groups["Verified email"]]
    table(rows, links=["Source"])
    download("Download verified nonprofit contacts CSV", rows, "nonprofit_verified_contacts.csv", "np_contacts")

    st.subheader("Volusia and Flagler nonprofit research list")
    st.caption("501(c)(3) organizations from the IRS exempt-organization list and Form 990 filings, with leaders named on the 990 where available. These are research records, not qualified leads, until a named person and direct contact are verified.")
    f1, f2 = st.columns([1, 2])
    cities = ["All cities"] + sorted({o["city"] for o in orgs})
    city = f1.selectbox("City", cities, key="np_city")
    q = f2.text_input("Search organization or leader", key="np_q")
    orows = []
    for o in orgs:
        if city != "All cities" and o["city"] != city:
            continue
        if q and q.casefold() not in (o["name"] + " " + o["leaders"] + " " + o["board"]).casefold():
            continue
        orows.append({"Organization": o["name"], "City": o["city"], "IRS revenue": o["revenue"], "Assets": o["assets"],
                      "Leaders on Form 990": o["leaders"], "Board officers on Form 990": o["board"],
                      "Website": o["website"], "ProPublica": o["propublica"]})
    st.dataframe(pd.DataFrame(orows), hide_index=True, width="stretch",
                 column_config={"Website": st.column_config.LinkColumn("Website"), "ProPublica": st.column_config.LinkColumn("ProPublica"),
                                "IRS revenue": st.column_config.NumberColumn("IRS revenue", format="$%d"),
                                "Assets": st.column_config.NumberColumn("Assets", format="$%d")})
    download("Download nonprofit research list CSV", orows, "nonprofit_research_list.csv", "np_orgs")

    st.subheader("Charitable gift annuity partners")
    st.caption("Established organizations that issue charitable gift annuities. Confirm each partner's current terms, and whether it accepts a remainder for the charity a donor names, directly with the partner.")
    partners = _load("cga_partners.json")
    prows = [{"Rank": x["rank"], "Partner": x["partner"], "Type": x["type"], "Location": x["location"], "Minimum": x["minimum"],
              "Remainder to a designated charity": x["remainder_to_designated_charity"], "Contact": x["contact_name"],
              "Phone": x["phone"], "Verification": x["verification"], "Source": x["source_url"].split(" ; ")[0].strip()} for x in partners]
    table(prows, links=["Source"])
    download("Download gift annuity partners CSV", prows, "cga_partners.csv", "np_cga")

    st.subheader("Email scripts for nonprofit leaders")
    _render_scripts("501(c)(3) nonprofits", p, "np_scripts")
    st.warning(COMPLIANCE)

def networking():
    p = profile()
    st.title("🤝 Networking Hub")
    st.write("Daytona-area chambers, BNI, entrepreneur meetups and professional events, with the source for each listing.")
    t = today()
    upcoming = [e for e in events.filtered(90, "All times", "All areas")]
    ver = [e for e in upcoming if events.verified(e)]
    a, b, c = st.columns(3)
    a.metric("Upcoming listings · 90 days", len(upcoming))
    b.metric("Organizer-listed", len(ver))
    c.metric("Recurring groups", len(ed.RECURRING))
    st.subheader("Upcoming events")
    rows = events.event_rows(upcoming)
    table(rows, links=["Source / RSVP"])
    download("Download networking events CSV", rows, "networking_events.csv", "net_events")
    st.caption(f"Catalog checked {ed.RESEARCH_UPDATED}. 'Organizer calendar lists the date' means the date is confirmed but time or venue still needs checking. Confirm details with the organizer before attending.")
    events.recurring("networking")
    st.subheader("Organizer calendars")
    st.markdown(" · ".join(md_link(k, v) for k, v in ed.CALENDARS.items()))
    st.subheader("How to work a networking event")
    st.markdown(
        "1. Before: check the organizer page, RSVP, and pick two or three kinds of people you hope to meet, such as nonprofit leaders, CPAs, attorneys or HR professionals.\n"
        "2. At the event: ask about their work and listen. Mention that you work with local nonprofits, professionals and people planning retirement only if it fits naturally.\n"
        "3. Within 48 hours: send a short personal follow-up to people who were open to staying in touch.\n"
        "4. Keep notes on who you met and any introductions they offered."
    )
    st.subheader("Email scripts for networking follow-up")
    _render_scripts("Networking and referral partners", p, "net_scripts")
    st.warning(COMPLIANCE)

EMPLOYERS = [
 ("Embry-Riddle Aeronautical University", "Daytona Beach", "Private university", "University employees may have 403(b) plans. Confirm plan type and rollover rules."),
 ("Bethune-Cookman University", "Daytona Beach", "Private university", "Often 403(b). Confirm plan type."),
 ("Stetson University", "DeLand", "Private university", "Often 403(b). Confirm plan type."),
 ("Daytona State College", "Daytona Beach", "Public college", "Public employees may have Florida Retirement System pension or investment plan, plus 403(b)/457(b). Governmental 457(b) has no 10% early-withdrawal penalty, so compare carefully."),
 ("Volusia County Schools", "DeLand", "Public school district", "FRS pension or investment plan and 403(b)/457(b) options. Check 457(b) rules before discussing a rollover."),
 ("Flagler Schools", "Bunnell", "Public school district", "FRS and 403(b)/457(b). Check 457(b) rules."),
 ("AdventHealth Daytona Beach / Fish Memorial / DeLand / Palm Coast", "Daytona Beach", "Hospital system", "Nonprofit hospitals often use 403(b) and 457(b) plans. Confirm plan type."),
 ("Halifax Health", "Daytona Beach", "Public hospital district", "May include FRS or 403(b)/457(b). Confirm plan type."),
 ("Brown & Brown", "Daytona Beach", "Insurance brokerage headquarters", "Private employer 401(k). Watch for job changes and retirements."),
 ("NASCAR / International Speedway Corporation", "Daytona Beach", "Motorsports", "Private employer 401(k)."),
 ("B/E Aerospace (Collins Aerospace)", "DeLand / Deltona area", "Aerospace manufacturing", "Private employer 401(k). Confirm current site locations."),
 ("Volusia County Government", "DeLand", "County government", "FRS pension or investment plan and 457(b). Check 457(b) rules."),
 ("Security First Insurance", "Ormond Beach", "Insurance", "Private employer 401(k)."),
 ("Boston Whaler", "Edgewater", "Boat manufacturing", "Private employer 401(k)."),
]

def rollovers():
    p = profile()
    st.title("🔁 401(k) Rollover Center")
    st.write("Job changers, retirees and people leaving employers in Volusia and Flagler counties. A rollover is not right for everyone; the goal is a complimentary review of the options.")
    st.subheader("Where rollover conversations usually start")
    st.markdown(
        "1. **Recent job changers.** A new job often leaves a plan behind at the former employer.\n"
        "2. **Retirees and near-retirees.** People within about ten years of retirement are deciding how to turn savings into income.\n"
        "3. **Layoffs and restructuring.** Florida WARN notices list employers, locations and dates of mass layoffs or closures.\n"
        "4. **Plan terminations.** When a small plan ends, participants must choose what to do with the balance.\n"
        "5. **Old plans from former employers.** Some people have several forgotten workplace plans.\n"
        "6. **Public-sector and nonprofit employees.** Many have 403(b) or 457(b) plans. A governmental 457(b) has no 10% early-withdrawal penalty, so rolling it out can give up a benefit."
    )
    st.subheader("Large local employers")
    rows = [{"Employer": e, "City": c, "Type": t, "Plan notes": n} for e, c, t, n in EMPLOYERS]
    table(rows)
    download("Download local employer list CSV", rows, "local_employers.csv", "roll_employers")
    st.subheader("Research links")
    st.markdown(" · ".join([
        md_link("Florida WARN notices", "https://reactwarn.floridajobs.org/WarnList/Records"),
        md_link("Search WARN notices for Volusia", google("WARN notice Volusia County Florida 2026 2027")),
        md_link("Search job changes in Daytona Beach", google("\"joins\" OR \"appointed\" OR \"named\" Daytona Beach 2027")),
        md_link("DOL Form 5500 search", "https://www.efast.dol.gov/5500Search/"),
    ]))
    st.subheader("Review checklist")
    st.markdown(
        "- Ask about the person's situation and record the exact timing of any job or plan change.\n"
        "- Explain the choices: stay in the plan, move to a new employer plan, roll to an IRA, or take a distribution, as applicable.\n"
        "- Compare fees, services, investment options, taxes, creditor protection and access to funds.\n"
        "- Use approved New York Life procedures and disclosures, and confirm suitability and licensing before any recommendation.\n"
        "- Never assume a job change means someone has a plan balance or needs a rollover."
    )
    st.subheader("Email scripts for rollover conversations")
    _render_scripts("401(k) rollovers", p, "roll_scripts")
    st.warning(COMPLIANCE)
