from urllib.parse import quote_plus
from datetime import timedelta
import xml.etree.ElementTree as ET
import requests
import streamlit as st
from core.common import *
from core.search import *
from views.leads import lead_store
from views import events

PLAYBOOKS = {
"Group / Affinity Benefits": ("🤝 Group / Affinity Benefits", [
 ("Prepare","Identify the employer or association, its decision makers, and the public reason for reaching out."),
 ("Open the conversation","Ask how the organization currently supports its employees or members and what questions come up most often."),
 ("Discover","Listen for benefits education, employee protection, and retirement education needs."),
 ("Follow up","Offer an educational session only with the organization's permission and required New York Life review.")]),
"Community Prospecting": ("🌱 Community Prospecting", [
 ("Local chambers","Daytona Regional Chamber, Ormond Beach Chamber, Port Orange South Daytona Chamber, West Volusia (DeLand) Chamber, Southeast Volusia Chamber, and Palm Coast-Flagler Chamber."),
 ("Education","Volusia County Schools, Flagler Schools, Embry-Riddle, Bethune-Cookman, Stetson and Daytona State: use public professional directories and approved workplace channels."),
 ("Community organizations","Local Rotary clubs, nonprofit organizations, libraries, and small-business associations."),
 ("Boundaries","Community membership is not permission to solicit. Avoid sensitive personal information and follow each organization's rules.")]),
"401(k) Rollover Playbook": ("📘 401(k) Rollover Playbook", [
 ("1. Understand the transition","Ask about the person's situation and record exact timing of any prior employer or plan change."),
 ("2. Explain available choices","Discuss leaving assets in the current or former employer plan, moving to a new employer plan, rolling to an IRA, and cash distribution, as applicable."),
 ("3. Compare carefully","Compare fees, services, investment options, taxes, creditor protection, and distribution features."),
 ("4. Review and document","Use approved New York Life procedures, disclosures, and systems. Confirm licensing and suitability before any recommendation."),
 ("Guardrail","A job change does not establish retirement-plan participation, account balance, or a need to roll over.")]),
"First-Sale Program": ("🚀 First-Sale Program", [
 ("Week 1","Define your territory, organize your professional network, and practice a short introduction."),
 ("Week 2","Research local businesses, verify named contacts, and attend a suitable networking event."),
 ("Week 3","Hold discovery conversations and record permission-based follow-ups."),
 ("Week 4","Review your pipeline, prepare approved next steps with your manager, and improve the weakest funnel stage.")]),
"Practice Strategy": ("💎 Practice Strategy", [
 ("Positioning","A local, relationship-first financial professional who listens before recommending."),
 ("Centers of influence","CPAs, attorneys, HR consultants, commercial bankers, and business associations."),
 ("Relationship sequence","Meet → listen → ask permission → provide useful follow-up → schedule discovery → maintain the relationship."),
 ("Weekly rhythm","Monday planning; Tuesday–Thursday prospecting and meetings; Friday follow-up and review.")]),
}

def playbook(name):
    title, items = PLAYBOOKS[name]
    st.title(title)
    if name == "Practice Strategy":
        st.info("Priority niches: " + (", ".join(profile()["niches"]) or "Not set"))
    for heading, body in items:
        with st.container(border=True):
            st.subheader(heading)
            st.write(body)
    if name == "Community Prospecting":
        for c in nearby_cities()[:6]:
            st.link_button(f"Find community organizations in {c}", google(f"{c} Florida nonprofit community organizations business association"))

def marketing():
    p = profile()
    st.title("📣 Marketing Command Center")
    st.subheader("Local priority markets")
    table([{"City":c,"County":CITIES[c][2],"Approximate miles":round(distance(p["home_city"],c),1),
            "Business directory search":google(f"{c} Florida business directory")} for c in nearby_cities()],links=["Business directory search"])
    st.subheader("90-day relationship campaign")
    campaign = [
      {"Days":"1–30","Activity":"Introduce yourself","Content":f"Meet local professionals in {p['home_city']} and share an approved introduction."},
      {"Days":"31–60","Activity":"Educate","Content":"Share an approved educational resource relevant to "+", ".join(p["niches"])+"."},
      {"Days":"61–90","Activity":"Reconnect","Content":"Invite interested contacts to an approved event or individual conversation."}]
    table(campaign)
    download("Download campaign CSV",campaign,"marketing_campaign.csv","marketing_csv")
    st.subheader("Upcoming networking calendar")
    table(events.event_rows([e for e in events.filtered(60,"All times","All areas") if events.verified(e)][:10]),links=["Source / RSVP"])
    st.warning("Use New York Life-approved advertising and obtain required approval before publishing or co-branding materials.")

def network():
    p = profile()
    st.title("🔗 Referral & LinkedIn Network")
    a,b = st.columns(2)
    role = a.selectbox("Referral partner type",["CPA","Estate planning attorney","HR consultant","Commercial banker","Business coach","Nonprofit director","Real estate broker"])
    city = b.selectbox("City",list(CITIES),index=list(CITIES).index(p["home_city"]))
    q = f"{role} {city} Florida"
    st.link_button("Search LinkedIn","https://www.linkedin.com/search/results/people/?keywords="+quote_plus(q))
    st.link_button("Search public web",google(q))
    st.subheader("Connection note")
    note = st.text_area("Edit connection note",value=f"Hello, I'm {p['display_name']} with New York Life in {p['home_city']}. I'd enjoy connecting with other local professionals in {city} and learning more about your work.",height=130)
    st.caption(f"{len(note)} characters. Check LinkedIn's current invitation limits.")
    st.code(note,language=None,wrap_lines=True)

def mailing():
    p = profile()
    st.title("📬 Mailing & Targeting")
    cities = st.multiselect("Business mailing areas",list(CITIES),default=nearby_cities())
    table([{"City":c,"County":CITIES[c][2],"ZIP codes":", ".join(CITIES[c][3]),"Approximate miles":round(distance(p["home_city"],c),1)} for c in cities])
    st.subheader("Qualified business mailing list")
    leads = [l for l in lead_store() if l["city"] in cities and classify(l,p["licensed_states"]) in ("Verified email","Phone only") and l.get("street")]
    unique,_ = dedupe(leads,p["licensed_states"])
    mail = [{"Name":l["first"]+" "+l["last"],"Organization":l["company"],"Street":l["street"],"City":l["city"],"State":l["state"],"Postal Code":l["zip"],"Country/Territory":l["country"]} for l in unique]
    table(mail)
    download("Download business mailing CSV",mail,"business_mailing.csv","mail_csv")
    st.caption("Only qualified leads with a recorded business street address are included. Use approved materials and honor do-not-contact requests.")

def intelligence():
    p = profile()
    st.title("🕵️ Prospect Intelligence")
    leads = lead_store()
    if leads:
        lookup = {l["id"]:l for l in leads}
        chosen = st.selectbox("Saved prospect",list(lookup),format_func=lambda x:lookup[x]["first"]+" "+lookup[x]["last"]+" — "+lookup[x]["company"])
        l = lookup[chosen]
        table([{"Quality gate":k,"Result":"Pass" if v else "Missing / needs review"} for k,v in gates(l,p["licensed_states"]).items()])
        query = f'{l["first"]} {l["last"]} {l["company"]}'
    else:
        query = st.text_input("Person or business to research",placeholder=f"Business name, {p['home_city']}")
    if query:
        feeds = {
          "Official website and leadership":query+" leadership",
          "Local news":query+" news",
          "Florida business registry":"site:search.sunbiz.org "+query,
          "Professional profile":"site:linkedin.com "+query,
          "Hiring and expansion":query+" hiring expansion",
          "Community involvement":query+" community"}
        table([{"Research feed":k,"Search":google(v)} for k,v in feeds.items()],links=["Search"])
    st.caption("Keep public facts separate from planning hypotheses. Do not infer private financial circumstances.")

def meetings():
    st.title("🎙️ Meeting Intelligence")
    st.caption("Prepare for meetings and save a structured debrief. Do not enter sensitive client or financial information.")
    kind = st.selectbox("Meeting type",["Prospect / client","NYL internal / training","Referral partner / networking","Recruiting / interview","Other"])
    with st.form("meeting"):
        name = st.text_input("Meeting / organization")
        goals = st.text_area("Goals and priorities discussed")
        questions = st.text_area("Open questions")
        objections = st.text_area("Concerns raised")
        actions = st.text_area("Agreed next actions")
        follow = st.date_input("Follow-up date",value=today()+timedelta(days=2))
        if st.form_submit_button("Save meeting debrief",type="primary"):
            if name.strip():
                store("meetings",[]).append({"Date":today().isoformat(),"Type":kind,"Meeting":name.strip(),"Goals":goals,"Questions":questions,"Concerns":objections,"Next actions":actions,"Follow-up":follow.isoformat()})
                st.success("Meeting saved.")
            else:
                st.error("Enter a meeting or organization name.")
    table(store("meetings",[]))
    download("Download meeting notes CSV",store("meetings",[]),"meeting_notes.csv","meetings_csv")
    st.subheader("Discovery questions")
    st.markdown("- What is going well in your business or work right now?\n- What would you like to make easier over the next year?\n- Who else is involved in these decisions?\n- What would be a useful next step for you?")

def business_desk():
    st.title("🏢 Business & Networking Desk")
    entity = st.text_input("Business or entity name")
    person = st.text_input("Officer or registered agent (optional)")
    a,b,c = st.columns(3)
    a.link_button("Sunbiz entity search","https://search.sunbiz.org/Inquiry/CorporationSearch/ByName"+("?searchTerm="+quote_plus(entity) if entity else ""))
    b.link_button("Sunbiz officer search","https://search.sunbiz.org/Inquiry/CorporationSearch/ByOfficerOrRegisteredAgent"+("?searchTerm="+quote_plus(person) if person else ""))
    c.link_button("Local business map","https://www.google.com/maps/search/"+quote_plus((entity or "businesses")+" "+profile()["home_city"]+" FL"))
    st.markdown("[Daytona Regional Chamber](https://www.daytonachamber.com/) · [Ormond Beach Chamber directory](https://business.ormondchamber.com/list/) · [ProPublica Nonprofit Explorer](https://projects.propublica.org/nonprofits/) · [FINRA BrokerCheck](https://brokercheck.finra.org/) · [SBA local assistance](https://www.sba.gov/local-assistance)")
    st.subheader("Walk-in or phone prep · 30 seconds")
    st.write(f"1. Introduce yourself as {profile()['display_name']} with New York Life.")
    st.write("2. Ask who is best placed to discuss employee benefits or financial education.")
    st.write("3. Ask permission for a short follow-up. Respect a request not to continue.")
    st.caption("A business registration does not establish that a named person is a decision maker or has a planning need.")

@st.cache_data(ttl=900,show_spinner=False)
def market_feed(url):
    r = requests.get(url,timeout=10,headers={"User-Agent":"Mozilla/5.0"})
    r.raise_for_status()
    root = ET.fromstring(r.content)
    return [{"Headline":item.findtext("title") or "","Published":item.findtext("pubDate") or "","Source":safe_url(item.findtext("link"))} for item in root.findall("./channel/item")[:12]]

def market_monitor():
    st.title("📊 Market Monitor")
    st.caption("Public headlines for general awareness. Check the original source before sharing.")
    feeds = {"Federal Reserve":"https://www.federalreserve.gov/feeds/press_all.xml","CNBC":"https://www.cnbc.com/id/100003114/device/rss/rss.html"}
    choice = st.selectbox("News source",list(feeds))
    if st.button("Load latest headlines",type="primary"):
        try:
            st.session_state["market_"+choice] = market_feed(feeds[choice])
        except Exception:
            st.warning("Headlines are temporarily unavailable. Use the source links below.")
    if st.session_state.get("market_"+choice):
        table(st.session_state["market_"+choice],links=["Source"])
    st.markdown("[Federal Reserve](https://www.federalreserve.gov/newsevents.htm) · [SEC Investor.gov](https://www.investor.gov/) · [FINRA](https://www.finra.org/)")
    st.info("Use market information responsibly. Headlines are not personalized investment recommendations.")

def coach():
    st.title("🎭 Sales Coach & Practice")
    scenarios = {
      "I'm too busy":"I understand. Would it be better if I followed up at a more convenient time?",
      "Just send me information":"Of course. What topic would make that information most useful to you?",
      "I already have an advisor":"That's good to hear. I'm always happy to be a local connection; if anything changes, feel free to reach out.",
      "How did you find me?":"I came across your professional information through a public source. I'm introducing myself to local professionals, and I'm happy to respect your preference if you'd rather not continue.",
      "Not interested":"Thank you for letting me know. I won't follow up further. Have a good day."}
    s = st.selectbox("Practice scenario",list(scenarios))
    st.text_area("Your response",height=120)
    if st.button("Show suggested response"):
        st.info(scenarios[s])
    st.caption("Self-check: acknowledge the person, avoid pressure, ask a useful question, and respect their choice.")
    st.subheader("30-second introduction")
    p = profile()
    st.write(f"I'm {p['display_name']}, a {p['title']} with New York Life. I work with people in {p['home_city']} and nearby communities, and I enjoy learning what matters to local business owners and professionals.")

def radar():
    p = profile()
    st.title("📡 Opportunity Radar")
    st.write("Look for public business developments, then verify them before adding a lead.")
    signals = ["new business opening","business expansion","hiring","new leadership","business acquisition","retirement announcement"]
    city = st.selectbox("Research city",list(CITIES),index=list(CITIES).index(p["home_city"]))
    table([{"Signal":s.title(),"Search":google(f'"{city}" Florida {s} {today().year}')} for s in signals],links=["Search"])
    st.subheader("Daily priority queue")
    groups,_ = split_leads(lead_store(),p["licensed_states"])
    st.write(f"Review {len(groups['Needs review'])} leads awaiting verification.")
    st.write(f"Prepare personalized outreach for {len(groups['Verified email'])} verified-email leads.")
    st.write(f"Keep {len(groups['Phone only'])} phone-only leads in their separate workflow.")

def autopilot():
    st.title("⚡ Sales Autopilot")
    st.caption("A guided daily checklist. Nothing is sent or registered automatically.")
    tasks = ["Review follow-ups due today","Generate and verify local leads","Prepare personalized outreach","Check upcoming networking events","Complete permission-based follow-ups","Log daily activity"]
    done = store("daily_checks",{})
    for task in tasks:
        done[task] = st.checkbox(task,value=done.get(task,False),key=f"check_{today().isoformat()}_{task}")
    st.progress(sum(bool(done.get(t)) for t in tasks)/len(tasks))
    st.subheader("Suggested sequence")
    st.write("Day 1: personalized introduction. Day 4: brief follow-up if appropriate. Day 10: final check-in. Stop immediately after an opt-out.")

def study():
    st.title("📚 Study Desk")
    st.write("Use official exam outlines and approved training materials for licensing preparation.")
    st.markdown("[FINRA Securities Industry Essentials](https://www.finra.org/registration-exams-ce/qualification-exams/securities-industry-essentials-exam) · [FINRA Series 7](https://www.finra.org/registration-exams-ce/qualification-exams/series7) · [FINRA Series 65](https://www.finra.org/registration-exams-ce/qualification-exams/series65)")
    questions = [
      ("Which action best respects a prospect who asks not to be contacted?",["Send one more product message","Stop contacting them and record the opt-out","Contact them from another account"],1),
      ("What should you compare before discussing a retirement rollover?",["Only potential returns","Only the new product's benefits","Fees, services, investments, taxes, and available alternatives"],2),
      ("Does a public business listing establish consent to receive marketing?",["Yes","No"],1)]
    for i,(q,opts,answer) in enumerate(questions):
        choice = st.radio(q,opts,index=None,key=f"quiz_{i}")
        if choice is not None:
            if opts.index(choice)==answer:
                st.success("Correct.")
            else:
                st.error("Review this answer and try again.")
