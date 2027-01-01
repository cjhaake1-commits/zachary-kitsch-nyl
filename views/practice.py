import json
import math
from datetime import timedelta, date
import xml.etree.ElementTree as ET

import pandas as pd
import requests
import streamlit as st

from core.common import *
from core.planner import FunnelAssumptions, build_plan
from core.war_room import count_selling_days, adaptive_assumptions, funnel_health, weakest_link, build_daily_mission, build_weekly_mission
from core.search import *
from views.leads import lead_store, exports, display_rows, review_section
from views import events

def go(name):
    st.session_state.navigate_to=name
    st.rerun()

def home():
    p=profile()
    st.title(f"Welcome, {p['display_name']}")
    st.write(f"Your relationship-first command center for {p['home_city']} and the surrounding area.")
    a,b=st.columns(2)
    if "Lead Generation" in p["modules"] and a.button("🔎 Generate leads",type="primary",width="stretch"):
        go("Lead Generation")
    if "Event Prospecting" in p["modules"] and b.button("🤝 Find networking events",width="stretch"):
        go("Event Prospecting")
    groups,_=split_leads(lead_store(),p["licensed_states"])
    upcoming=events.filtered(60,"All times","Within my home radius")
    cols=st.columns(4)
    cols[0].metric("Verified-email leads",len(groups["Verified email"]))
    cols[1].metric("Phone-only leads",len(groups["Phone only"]))
    cols[2].metric("Needs review",len(groups["Needs review"]))
    cols[3].metric("Local events · 60 days",len([e for e in upcoming if events.verified(e)]))
    st.subheader("Growth priorities")
    st.write(" · ".join(p["niches"]) or "Choose your target markets in Customize My App.")
    st.caption(f"Home market: {p['home_city']} · {p['radius']}-mile radius · Licensed states: {', '.join(p['licensed_states']) or 'None'}")
    st.subheader("Upcoming local events")
    table(events.event_rows([e for e in upcoming if events.verified(e)][:5]),links=["Source / RSVP"])
    st.subheader("Operating priorities")
    st.markdown("1. Research and verify a focused list of local professionals.\n2. Prepare for one networking event and plan thoughtful opening questions.\n3. Follow up with people who gave permission to reconnect.\n4. Log today's activity in Daily War Room.")
    st.subheader("Quick links")
    if p["bookmarks"]:
        st.markdown(" · ".join(md_link(b["label"],b["url"]) for b in p["bookmarks"]))

def activity_totals():
    rows=store("activity",[])
    return {k:sum(float(r.get(k,0)) for r in rows) for k in ["outreach_attempts","conversations","appointments_booked","appointments_held","sales","commission"]}

def war_room():
    st.title("🎯 Daily War Room")
    st.caption("Turn a commission goal and deadline into a daily activity plan. Starting assumptions are editable placeholders, not New York Life compensation facts.")
    t=today()
    with st.expander("Mission Setup",expanded=True):
        a,b=st.columns(2)
        goal=a.number_input("Commission goal ($)",min_value=0.0,value=3000.0,step=250.0)
        deadline=b.date_input("Deadline",value=t+timedelta(days=29),min_value=t)
        days=st.multiselect("Selling days",["Mon","Tue","Wed","Thu","Fri","Sat","Sun"],default=["Mon","Tue","Wed","Thu","Fri"])
        mode=st.selectbox("Record mode",["Gate","1.25x","1.5x","2x","3x"])
    st.subheader("Baseline Funnel Assumptions")
    a,b,c=st.columns(3)
    avg=a.number_input("Average commission per placed sale ($)",min_value=1.0,value=750.0,step=50.0)
    close=b.number_input("Held appointment close rate (%)",1,100,30)/100
    show=c.number_input("Appointment show rate (%)",1,100,75)/100
    a,b=st.columns(2)
    booking=a.number_input("Conversation-to-booking rate (%)",1,100,25)/100
    contact=b.number_input("Outreach-to-conversation rate (%)",1,100,30)/100
    baseline=FunnelAssumptions(avg,close,show,booking,contact)
    totals=activity_totals()
    adaptive=st.checkbox("Blend assumptions with logged actual results",value=True)
    assumptions=adaptive_assumptions(totals,baseline) if adaptive else baseline
    n=count_selling_days(t,deadline,days)
    plan=build_plan(goal,totals["commission"],n,assumptions)
    buffer=1.0 if mode=="Gate" else float(mode[:-1])
    daily=build_daily_mission(plan,buffer)
    weekly=build_weekly_mission(plan,min(n,len(days)),buffer)
    if not n: st.warning("There are no selected selling days in this period.")
    st.subheader("Today’s Mission")
    cols=st.columns(5)
    for col,label,val in zip(cols,["Outreach","Conversations","Appointments booked","Appointments held","Placed sales"],
        [daily.outreach_attempts,daily.conversations,daily.booked_appointments,daily.held_appointments,daily.sales]):
        col.metric(label,val)
    st.caption(f"Remaining commission: {plan.remaining_commission:,.0f} USD · Selling days remaining: {n} · Today's commission target: {daily.commission:,.0f} USD")
    st.subheader("This Week’s Mission")
    table([{"Commission":round(weekly.commission,2),"Sales":weekly.sales,"Held appointments":weekly.held_appointments,
            "Booked appointments":weekly.booked_appointments,"Conversations":weekly.conversations,"Outreach":weekly.outreach_attempts}])
    st.subheader("Adaptive Forecast and Weakest Link")
    health=funnel_health(totals,assumptions)
    table([h.to_dict() for h in health])
    weak=weakest_link(health)
    if weak: st.info(f"Stage furthest below its target: {weak.stage}.")
    st.subheader("Record-Setting Scenarios")
    scenarios=[]
    for label,mult in [("Gate",1),("1.25x",1.25),("1.5x",1.5),("2x",2),("3x",3)]:
        m=build_daily_mission(plan,mult)
        scenarios.append({"Mode":label,**m.to_dict()})
    table(scenarios)
    st.subheader("Log Today’s Actuals")
    activity=store("activity",[])
    d=st.date_input("Activity date",value=t,max_value=t)
    existing=next((r for r in activity if r["activity_date"]==d.isoformat()),{})
    with st.form("activity_"+d.isoformat()):
        vals={}
        cols=st.columns(3)
        for i,(k,label) in enumerate([("outreach_attempts","Outreach attempts"),("conversations","Conversations"),("appointments_booked","Appointments booked"),("appointments_held","Appointments held"),("sales","Planned sales".replace("Planned","Placed"))]):
            vals[k]=int(cols[i%3].number_input(label,min_value=0,value=int(existing.get(k,0))))
        vals["commission"]=float(st.number_input("Commission earned ($)",min_value=0.0,value=float(existing.get("commission",0))))
        vals["notes"]=st.text_input("Non-sensitive notes",existing.get("notes",""))
        if st.form_submit_button("Save daily activity",type="primary"):
            st.session_state.activity=[r for r in activity if r["activity_date"]!=d.isoformat()]+[dict(activity_date=d.isoformat(),**vals)]
            st.success("Activity saved.")
            st.rerun()
    st.subheader("Performance History")
    table(sorted(activity,key=lambda r:r["activity_date"],reverse=True))
    download("Download activity CSV",activity,"daily_activity.csv","activity_csv")

STAGES=["New","Researching","Contacted","Conversation","Appointment","Proposal","Won","Closed / no interest"]

def pipeline():
    st.title("🧭 Prospecting & Pipeline")
    leads=lead_store()
    if not leads:
        st.info("Your pipeline is empty. Generate leads or add a named prospect in Lead Generation.")
        if "Lead Generation" in profile()["modules"] and st.button("Open Lead Generation"): go("Lead Generation")
        return
    counts=[{"Stage":s,"Leads":sum(l.get("stage","New")==s for l in leads)} for s in STAGES]
    table(counts)
    selected=st.multiselect("Filter stages",STAGES,default=STAGES)
    rows=[{"Name":f'{l["first"]} {l["last"]}',"Organization":l["company"],"City":l["city"],"Stage":l.get("stage","New"),
           "Follow-up":l.get("follow_up",""),"Qualification":classify(l,profile()["licensed_states"]),
           "Do not contact":bool(l.get("do_not_contact")),"Notes":l.get("notes","")} for l in leads if l.get("stage","New") in selected]
    table(rows)
    download("Download pipeline CSV",rows,"pipeline.csv","pipeline_csv")
    st.subheader("Update prospect")
    lookup={l["id"]:l for l in leads}
    chosen=st.selectbox("Prospect",list(lookup),format_func=lambda x:f'{lookup[x]["first"]} {lookup[x]["last"]} — {lookup[x]["company"]}')
    l=lookup[chosen]
    with st.form("pipeline_"+chosen):
        stage=st.selectbox("Stage",STAGES,index=STAGES.index(l.get("stage","New")))
        follow=st.date_input("Next follow-up",value=date.fromisoformat(l["follow_up"]) if l.get("follow_up") else today()+timedelta(days=2))
        notes=st.text_area("Non-sensitive business notes",l.get("notes",""))
        dnc=st.checkbox("Do not contact / opted out",value=bool(l.get("do_not_contact")))
        if st.form_submit_button("Update prospect",type="primary"):
            l.update(stage=stage,follow_up=follow.isoformat(),notes=notes,do_not_contact=dnc)
            st.success("Prospect updated.")
            st.rerun()

def lead_lists():
    st.title("📋 Lead Lists & Export")
    leads=lead_store()
    q=st.text_input("Search saved leads")
    cities=st.multiselect("Cities",sorted({l["city"] for l in leads if l["city"]}))
    shown=[l for l in leads if (not q or q.casefold() in json.dumps(l,ensure_ascii=False).casefold()) and (not cities or l["city"] in cities)]
    table(display_rows(shown),links=["Public Source URL"])
    exports(shown,"lists")
    review_section()

def quarterback():
    st.title("🏈 Relationship Quarterback")
    leads=lead_store()
    due=[l for l in leads if not l.get("do_not_contact") and l.get("follow_up") and l["follow_up"]<=today().isoformat() and l.get("stage") not in ("Won","Closed / no interest")]
    st.subheader("Today’s attention queue")
    table([{"Name":f'{l["first"]} {l["last"]}',"Organization":l["company"],"Stage":l["stage"],"Follow-up":l["follow_up"],"Next step":outreach_angle(l)} for l in due])
    st.subheader("Referral engine")
    st.markdown(f"Build relationships with CPAs, estate attorneys, business bankers, and community leaders in {profile()['home_city']}. Ask for introductions only after a useful conversation, and get permission before contacting the referred person.")
    refs=store("referrals",[])
    with st.form("referral"):
        a,b=st.columns(2)
        source=a.text_input("Referral partner / organization")
        target=b.text_input("Introduced person / organization")
        permission=st.checkbox("Both parties agreed to the introduction")
        if st.form_submit_button("Record referral"):
            if source.strip() and target.strip():
                refs.append({"Date":today().isoformat(),"Referral partner":source.strip(),"Introduction":target.strip(),"Permission":permission})
                st.rerun()
            else: st.error("Enter both names or organizations.")
    table(refs)
    download("Download referrals CSV",refs,"referrals.csv","refs_csv")
    st.subheader("Monday reset")
    st.markdown("- Review overdue follow-ups.\n- Choose two local networking opportunities.\n- Verify new leads before exporting.\n- Thank referral partners without offering unapproved gifts.")

def growth():
    st.title("🏆 First-Year Growth Plan")
    p=profile()
    st.caption("A planning model based on your own assumptions, not a promise of income.")
    a,b,c=st.columns(3)
    target=a.number_input("Annual commission target ($)",min_value=1000,value=100000,step=5000)
    avg=b.number_input("Estimated commission per sale ($)",min_value=1,value=750,step=50)
    weeks=c.number_input("Working weeks per year",min_value=1,max_value=52,value=48)
    sales=math.ceil(target/avg)
    table([{"Period":"Year","Sales":sales,"Commission":target},{"Period":"Quarter","Sales":math.ceil(sales/4),"Commission":round(target/4,2)},
           {"Period":"Week","Sales":math.ceil(sales/weeks),"Commission":round(target/weeks,2)}])
    st.progress(min(1.0,activity_totals()["commission"]/target),text=f"Logged commission: {activity_totals()['commission']:,.0f} USD")
    st.subheader("Territory and networking")
    table([{"City":c,"County":CITIES[c][2],"Approximate miles":round(distance(p["home_city"],c),1),"ZIP codes":", ".join(CITIES[c][3])} for c in nearby_cities()])
    st.subheader("Quarterly focus")
    table([
      {"Quarter":"1","Focus":"Build a local foundation","Actions":f"Meet business owners in {p['home_city']}; establish a weekly activity routine."},
      {"Quarter":"2","Focus":"Develop referral relationships","Actions":"Build permission-based relationships with CPAs, attorneys, and community organizations."},
      {"Quarter":"3","Focus":"Expand priority niches","Actions":"Review results by niche: "+", ".join(p["niches"])},
      {"Quarter":"4","Focus":"Review and improve","Actions":"Compare conversion rates, retain good service habits, and plan next year."}])
