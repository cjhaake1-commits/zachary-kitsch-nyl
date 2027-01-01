from datetime import date, timedelta, datetime
import re
import pandas as pd
import streamlit as st
from core.common import *
from core import events_data as ed
from core.search import web_search

def city_of(e):
    if e.get("city"): return e["city"]
    loc=e.get("location","")
    for c in CITIES:
        if c.casefold() in loc.casefold(): return c
    return ""

def market(e):
    if e.get("market"): return e["market"]
    c=city_of(e)
    if c: return CITIES[c][2]
    t=f"{e.get('organization','')} {e.get('location','')}".casefold()
    if any(x in t for x in ("flagler","palm coast","bunnell")): return "Flagler County"
    if any(x in t for x in ("volusia","daytona","ormond","port orange","smyrna","deland","deltona")): return "Volusia County"
    return "Volusia County"

def start_hour(t):
    m=re.search(r"(\d{1,2})(?::(\d{2}))?\s*(AM|PM)?",str(t or ""),re.I)
    if not m: return None
    h=int(m.group(1)); minute=int(m.group(2) or 0)
    ap=m.group(3)
    if not ap:
        later=re.search(r"(AM|PM)",str(t),re.I)
        if not later: return None
        ap=later.group(1)
    h=h%12+(12 if ap.upper()=="PM" else 0)
    return h+minute/60

def catalog():
    p=profile()
    home=CITIES[p["home_city"]][2]
    unique={}
    for e in ed.ORIGINAL["events"]+ed.NEW_EVENTS+store("custom_events",[]):
        try: date.fromisoformat(e["date"])
        except (ValueError,KeyError,TypeError): continue
        key=(e["date"],e["event"].strip().casefold())
        unique[key]=e
    def order(e):
        m=market(e)
        c=city_of(e)
        d=distance(p["home_city"],c) if c else None
        local=m==home or (d is not None and d<=p["radius"])
        return (0 if local else 1,e["date"],-int(e.get("importance",0)))
    return sorted(unique.values(),key=order)

def evening_filter(e,choice):
    if choice=="All times": return True
    h=start_hour(e.get("time"))
    threshold=17 if choice=="5:00 PM or later" else 18
    return h is not None and h>=threshold

def filtered(days,evening,area,query=""):
    p=profile(); t=today()
    out=[]
    for e in catalog():
        d=date.fromisoformat(e["date"])
        if d<t or (days is not None and d>t+timedelta(days=days)): continue
        if not evening_filter(e,evening): continue
        c=city_of(e)
        if area=="Within my home radius":
            dist=distance(p["home_city"],c) if c else None
            if not ((dist is not None and dist<=p["radius"]) or (not c and market(e)==CITIES[p["home_city"]][2])): continue
        elif area!="All areas" and c!=area and market(e)!=area:
            continue
        if query and query.casefold() not in " ".join(str(v) for v in e.values()).casefold(): continue
        out.append(e)
    return out

def event_rows(events):
    return [{"Date":e["date"],"Time":e.get("time","See organizer"),"Market":market(e),"Event":e["event"],
      "Organizer":e.get("organization",""),"Location":e.get("location",""),"Fit":e.get("fit",""),
      "Access / cost":e.get("access","Confirm with organizer"),
      "Verification":e.get("verification","Organizer-listed; verify current details"),
      "Source / RSVP":e.get("url","")} for e in events]

def filters(key,default=1):
    p=profile()
    a,b=st.columns(2)
    horizon=a.selectbox("Show events",["Next 30 days","Next 60 days","All upcoming"],index=default,key=key+"_h")
    evening=b.selectbox("Start time",["All times","5:00 PM or later","6:00 PM or later"],key=key+"_e")
    areas=["All areas","Within my home radius","Volusia County","Flagler County"]+list(CITIES)
    area=st.selectbox("Area",areas,key=key+"_a")
    st.caption(f"{p['home_city']} and surrounding areas are shown first. Evening filters include only events with a known start time.")
    return {"Next 30 days":30,"Next 60 days":60}.get(horizon),evening,area

def recurring(key):
    st.subheader("Recurring and unconfirmed networking")
    st.caption("These are recurring patterns, not confirmation of a specific upcoming occurrence.")
    table(ed.RECURRING,links=["Source"])
    download("Download recurring events CSV",ed.RECURRING,"recurring_events.csv",key+"_rec")

def refresh(key):
    with st.expander("Refresh Log and event updates"):
        logs=store("refresh_log",[
          {"Checked (ET)":ed.RESEARCH_UPDATED,"Scope":"Daytona Beach, Volusia County and Flagler County chambers and networking groups","Result":f"{len(ed.NEW_EVENTS)} organizer-listed dates added; {len(ed.RECURRING)} recurring groups listed separately."}
        ])
        st.caption("Refresh searches the public web for new event leads. Search results remain unverified until you check the organizer's page. The app does not register for events or contact organizers.")
        if st.button("Refresh event search",key=key+"_refresh"):
            p=profile()
            q=f"{p['home_city']} Florida business networking chamber events {today():%B %Y}"
            with st.spinner("Checking public event listings…"):
                found,provider=web_search(q,10)
            st.session_state.event_search=found
            logs.append({"Checked (ET)":now().strftime("%Y-%m-%d %I:%M %p"),"Scope":q,"Result":f"{len(found)} unverified search results; {provider}"})
        if st.session_state.get("event_search"):
            table([{"Unverified result":r["title"],"Summary":r["snippet"],"Source":r["url"]} for r in st.session_state.event_search],links=["Source"])
        table(logs)
        download("Download refresh log CSV",logs,"event_refresh_log.csv",key+"_log")
    with st.expander("Add an event"):
        with st.form(key+"_add"):
            name=st.text_input("Event name")
            a,b=st.columns(2)
            d=a.date_input("Event date",value=today(),min_value=today())
            time=b.text_input("Time",placeholder="6:00 PM - 7:30 PM")
            city=st.selectbox("Event city",list(CITIES),index=list(CITIES).index(profile()["home_city"]))
            venue=st.text_input("Venue")
            org=st.text_input("Organizer")
            url=st.text_input("Organizer URL")
            objective=st.selectbox("Objective",["Introductions","401(k) rollovers","Business-owner benefits"])
            checked=st.checkbox("I checked this date and event on the organizer's page")
            add=st.form_submit_button("Add event")
        if add:
            if not name.strip() or not safe_url(url):
                st.error("Enter an event name and a valid organizer URL.")
            else:
                store("custom_events",[]).append(ed.ev(d.isoformat(),time.strip() or "See organizer",name.strip(),city,
                  f"{venue.strip()}, {city}" if venue.strip() else city,url.strip(),org.strip(),objective=objective,
                  verification="Organizer-listed; checked by user" if checked else "User entry — unconfirmed"))
                store("refresh_log",[]).append({"Checked (ET)":now().strftime("%Y-%m-%d %I:%M %p"),"Scope":name.strip(),"Result":"User added event"})
                st.success("Event added for this session.")
                st.rerun()

def calendars():
    st.markdown("**Daytona-area organizer calendars:** "+" · ".join(md_link(k,v) for k,v in ed.CALENDARS.items()))

def verified(e):
    return "unconfirmed" not in e.get("verification","").lower()

def schedule():
    st.title("🗓️ Event Schedule")
    st.caption(f"Organizer-listed networking events. {profile()['home_city']} and surrounding areas are prioritized, including nearby Flagler County.")
    st.caption(f"Daytona-area catalog checked {ed.RESEARCH_UPDATED}. Confirm registration, access, and NYL requirements with the organizer.")
    days,evening,area=filters("schedule")
    query=st.text_input("Search events",key="schedule_query")
    events=filtered(days,evening,area,query)
    rows=event_rows([e for e in events if verified(e)])
    st.metric("Scheduled opportunities",len(rows))
    st.subheader("Verified organizer-listed events")
    if rows:
        table(rows,links=["Source / RSVP"])
    else:
        st.info("No catalogued events fall within this date range. Check the live search links on Event Prospecting for current listings.")
    download("Download schedule CSV",rows,f"event_schedule_{today():%Y%m%d}.csv","schedule_csv")
    other=event_rows([e for e in events if not verified(e)])
    if other:
        st.subheader("Unconfirmed entries")
        table(other,links=["Source / RSVP"])
    recurring("schedule")
    calendars()
    refresh("schedule")
    st.warning("Listings are public organizer information, not confirmed attendance or eligibility. Verify current date, venue, registration, fees, and New York Life approval before attending or conducting business.")

TARGETS=[
 ("Daytona Regional Chamber networking","Introductions","High","Daytona Beach"),
 ("Ormond Beach Chamber networking","Introductions","High","Ormond Beach"),
 ("Port Orange South Daytona Chamber networking","Introductions","High","Port Orange"),
 ("West Volusia (DeLand) Chamber networking","Introductions","Medium","DeLand"),
 ("Southeast Volusia Chamber networking","Introductions","Medium","New Smyrna Beach"),
 ("Palm Coast-Flagler Chamber networking","Introductions","Medium","Palm Coast"),
 ("Daytona-area BNI chapters","Introductions","High","Daytona Beach"),
 ("Daytona-area Rotary clubs","Introductions","Medium","Volusia County"),
 ("Volusia nonprofit leader and funder gatherings","Introductions","High","Volusia County"),
 ("Daytona young professional and entrepreneur meetups","Introductions","Medium","Daytona Beach"),
 ("Volusia employer HR and benefits contacts","401(k) rollovers","High","Volusia County"),
 ("Embry-Riddle, Stetson and Daytona State employee benefits education","401(k) rollovers","Medium","Daytona Beach / DeLand"),
]

def prospecting():
    p=profile();t=today()
    st.title("🤝 Event Prospecting & Introductions")
    st.caption(f"Networking and Marketing use the same event catalog (Daytona-area catalog checked {ed.RESEARCH_UPDATED}). Confirm RSVP and NYL requirements before attending.")
    actions=store("event_actions",{})
    all60=filtered(60,"All times","All areas")
    a,b,c,d=st.columns(4)
    a.metric("Upcoming organizer-listed events",len([e for e in all60 if verified(e)]))
    b.metric("To verify",len(TARGETS)+len(ed.RECURRING))
    c.metric("Recorded introductions",sum(int(v["introductions"]) for v in actions.values()))
    d.metric("Appointments booked",sum(int(v["appointments"]) for v in actions.values()))
    objectives=["Introductions","401(k) rollovers","Business-owner benefits"]
    goal=st.multiselect("Prospecting objectives",objectives,default=objectives)

    st.subheader("Live evening event finder")
    st.caption("Generate current public-search links for two event types on each date. Search results are not verified event records.")
    regions=[
      "Volusia (home market): Daytona Beach, Ormond Beach, Port Orange, New Smyrna Beach, DeLand, Daytona Beach Shores",
      "Daytona Beach, Holly Hill and South Daytona","Ormond Beach and Ormond-by-the-Sea","Port Orange and Daytona Beach Shores",
      "New Smyrna Beach, Edgewater and Ponce Inlet","DeLand, Orange City, DeBary and Deltona",
      "Flagler County: Palm Coast, Flagler Beach and Bunnell"]
    if p["home_city"]!="Daytona Beach":
        regions.insert(0,f"{p['home_city']} (home market): "+", ".join(nearby_cities()))
    left,right=st.columns(2)
    region=left.selectbox("Search market",regions)
    after=right.selectbox("Preferred start time",["After 5:00 PM","After 6:00 PM"],index=1)
    window=right.date_input("Daily event search window",value=(t,t+timedelta(days=13)),min_value=t,max_value=t+timedelta(days=60))
    if isinstance(window,(tuple,list)):
        first=window[0] if window else t
        last=window[-1] if window else t
    else: first=last=window
    live=[];day=first
    while day<=last:
        ds=day.strftime("%B %d, %Y")
        live.append({"Date":day.isoformat(),
          "Search lane 1 — chamber / business after-hours":google(f"business networking chamber after hours {region} {ds} {after}"),
          "Search lane 2 — entrepreneur / professional":google(f"entrepreneur small business professional meetup happy hour {region} {ds} {after}")})
        day+=timedelta(days=1)
    with st.expander("Daily evening search links",expanded=False):
        table(live,links=list(live[0].keys())[1:] if live else [])
    calendars()
    st.markdown("**Additional discovery:** "+md_link("Eventbrite Daytona Beach","https://www.eventbrite.com/d/fl--daytona-beach/business--events/")+" · "+md_link("Meetup Daytona Beach","https://www.meetup.com/find/?keywords=business%20networking&location=us--fl--daytona-beach"))
    st.warning("Verify date, time, venue, cost, registration, audience fit, and travel before attending. Confirm NYL approval and organizer rules before solicitation, marketing, sponsorship, or lead collection.")

    st.subheader("Event opportunities")
    a,b=st.columns(2)
    evening=a.selectbox("Filter catalog by start time",["All times","5:00 PM or later","6:00 PM or later"],key="ep_evening")
    area=b.selectbox("Filter catalog by area",["All areas","Within my home radius","Volusia County","Flagler County"]+list(CITIES),key="ep_area")
    show=st.toggle("Show unverified research targets",value=True)
    rows=[]
    for e in filtered(60,evening,area):
        if e.get("objective","Introductions") in goal and verified(e):
            imp=int(e.get("importance",0))
            rows.append(dict(Event=e["event"],Date=e["date"],Time=e.get("time",""),Market=market(e),Area=e.get("location",""),
              Objective=e.get("objective","Introductions"),Priority="High" if imp>=90 else ("Medium" if imp>=80 else "Low"),
              Verification=e.get("verification",""),Source=e.get("url",""),Target_audience=e.get("fit",""),Access=e.get("access","")))
    st.subheader("Verified organizer-listed events — next 60 days")
    table(rows,links=["Source"])
    target_rows=[]
    if show:
        for name,category,priority,location in TARGETS:
            if category in goal:
                target_rows.append(dict(Event=name,Date="",Time="",Market="Research target",Area=location,Objective=category,Priority=priority,
                  Verification="Research target — no date confirmed",Source=google(name+" Florida"),Target_audience="Find a future scheduled event and verify details",Access="Not a scheduled event"))
        for e in filtered(60,evening,area):
            if not verified(e) and e.get("objective","Introductions") in goal:
                target_rows.append(dict(Event=e["event"],Date=e["date"],Time=e["time"],Market=market(e),Area=e["location"],Objective=e["objective"],
                  Priority="Medium",Verification=e["verification"],Source=e["url"],Target_audience=e["fit"],Access=e["access"]))
        with st.expander("Unverified research targets"):
            table(target_rows,links=["Source"])
    download("Download prospecting research CSV",rows+target_rows,f"event_prospecting_{t:%Y%m%d}.csv","ep_csv")
    recurring("ep")

    st.subheader("Booth and Exhibitor Research")
    st.caption("Potential applications and sponsor inquiries, not reservations. Verify each deadline, category rules and NYL compliance approval.")
    booths=list(ed.ORIGINAL["booths"])
    booth_rows=[{k:b.get(k) for k in ["date","event","location","participation_type","application_deadline","application_status","fit","url"]}
                for b in booths if t<=date.fromisoformat(b["date"])<=t+timedelta(days=60)]
    booth_rows.sort(key=lambda b:b["date"])
    table(booth_rows,links=["url"])
    download("Download booth research CSV",booth_rows,"booth_research.csv","booth_csv")

    st.subheader("Event action plan")
    st.markdown("""**Before:** Verify organizer details and NYL requirements; RSVP; identify 3–5 relevant professional or business-owner roles; prepare two non-product opening questions.
**At event:** Focus on personal introductions, listen for planning triggers, request permission to reconnect; avoid collecting sensitive client data.
**Within 24–48 hours:** Send individually reviewed follow-up through approved channels; offer a discovery meeting; request a warm introduction only with permission.
**Track:** Conversations → permission-based introductions → follow-ups → appointments. These are activity measurements, not promised sales.
**Compliance:** No investment recommendations, client financial details, automatic outreach, or Salesforce exports from this module. Confirm NYL rules on events, advertising, gifts and recordkeeping.""")
    st.caption("Suggested per-event target: 5 substantive conversations, 2 permission-based introductions, 3 follow-ups, 1 meeting. Adjustable goals, not performance claims.")
    st.subheader("Record an event outcome")
    names=list(dict.fromkeys(x["Event"] for x in rows+target_rows))
    if names:
        chosen=st.selectbox("Event / research target",names)
        current=actions.get(chosen,{})
        with st.form("event_action_"+chosen):
            statuses=["Research","RSVP pending","Registered","Attended","Follow-up","Completed","Declined"]
            status=st.selectbox("Status",statuses,index=statuses.index(current.get("status","Research")))
            cols=st.columns(4)
            vals={}
            for col,k in zip(cols,["conversations","introductions","followups","appointments"]):
                vals[k]=int(col.number_input(k.title(),min_value=0,value=int(current.get(k,0))))
            notes=st.text_area("Non-sensitive notes only",value=current.get("notes",""))
            if st.form_submit_button("Save activity"):
                actions[chosen]=dict(status=status,notes=notes,**vals)
                st.success("Event activity saved.")
                st.rerun()
    if actions:
        download("Download event activity CSV",[dict(Event=k,**v) for k,v in actions.items()],"event_activity.csv","event_activity_csv")
    refresh("ep")
