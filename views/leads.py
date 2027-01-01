import io
import json
import zipfile
from datetime import date

import pandas as pd
import streamlit as st

from core.common import *
from core.search import *
from core.scripts_pdf import build_scripts_pdf, pdf_filename, summarize_list_context

def lead_store():
    if "leads" not in st.session_state:
        st.session_state.leads=daily_lead_list(profile())
    return st.session_state.leads

def merge(new):
    combined,removed=dedupe(lead_store()+new,profile()["licensed_states"])
    st.session_state.leads=combined
    return removed

def display_rows(leads,priority=True):
    p=profile()
    rows=[]
    for l in leads:
        status=classify(l,p["licensed_states"])
        g=gates(l,p["licensed_states"])
        band=clean(l.get("age_band"))
        rows.append({
          "Verification Status":status,
          "Qualification Score":score(l,p["licensed_states"]),
          "Threshold":"PASS" if status=="Verified email" else ("PHONE ONLY" if status=="Phone only" else "HOLD"),
          "Named Contact":" ".join(x for x in [l["first"],l.get("middle",""),l["last"]] if x),
          "Title":l["title"],"Current Organization":l["company"],
          "City/State":", ".join(x for x in [l["city"],l["state"]] if x),
          "Country/Territory":l["country"],
          "Verified Direct Email":l["email"] if status=="Verified email" else "",
          "Normalized Phone":normalize_phone(l["phone"]),
          "Source":l["source"],"Sub-Source":l["subsource"][:255],
          "Public Source URL":l["url"],
          "Age-band priority":("Priority: 45–55" if priority and band=="45–55" else (band or "Unknown")),
          "Outreach angle":outreach_angle(l),
          "Prior employer / plan":l.get("prior",""),
          "Prior timing":l.get("prior_timing",""),
          "Missing requirements":"; ".join(k for k,v in g.items() if not v) + ("; Verified direct email required for primary export" if status=="Phone only" else ""),
          "Checked":l["checked"],
        })
    rows.sort(key=lambda r:({"PASS":0,"PHONE ONLY":1,"HOLD":2}[r["Threshold"]],0 if r["Age-band priority"].startswith("Priority") else 1,-r["Qualification Score"]))
    return rows

def exports(leads,key,list_context=None):
    p=profile()
    groups,removed=split_leads(leads,p["licensed_states"])
    email=groups["Verified email"]; phone=groups["Phone only"]
    st.subheader("Download leads")
    st.caption(f"{len(email)} verified-email leads · {len(phone)} phone-only leads · {len(groups['Needs review'])} on hold · {removed} duplicates removed. Only verified-email leads enter the primary Salesforce file.")
    include_country=st.checkbox("Add Country/Territory column to Salesforce CSV",value=False,key=key+"_country",
        help="Leave off to preserve Christopher's exact 18-column NYL Consumers Import Template. Every exported lead is still checked for a matching country and licensed state.")
    def sf(items):
        rows=salesforce_rows(items)
        if include_country:
            for r,l in zip(rows,items): r["Country/Territory"]="United States"
        return to_csv(rows,SF_COUNTRY_COLUMNS if include_country else SF_COLUMNS)
    a,b,c=st.columns(3)
    if len(email)<=200:
        a.download_button("(a) Verified-Email Salesforce Import CSV",sf(email),f"verified_email_salesforce_{today():%Y%m%d}.csv","text/csv",key=key+"_email",disabled=not email,width="stretch",type="primary")
    else:
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w",zipfile.ZIP_DEFLATED) as z:
            for i in range(0,len(email),200):
                z.writestr(f"verified_email_salesforce_{i//200+1}.csv",sf(email[i:i+200]))
        a.download_button("(a) Verified-Email Salesforce Import CSV files",buf.getvalue(),"verified_email_salesforce.zip","application/zip",key=key+"_email",width="stretch",type="primary")
    phone_rows=salesforce_rows(phone)
    for r in phone_rows: r["Work Email "]=""
    b.download_button("(b) Phone-Only Leads CSV",to_csv(phone_rows,SF_COLUMNS),f"phone_only_leads_{today():%Y%m%d}.csv","text/csv",key=key+"_phone",disabled=not phone,width="stretch")
    dossier=display_rows([l for group in groups.values() for l in group])
    c.download_button("(c) Lead Dossier / Outreach Prep CSV",to_csv(dossier),f"lead_dossier_{today():%Y%m%d}.csv","text/csv",key=key+"_dossier",disabled=not dossier,width="stretch")
    pdf_summary=summarize_list_context(p,leads,list_context)
    pdf_bytes=build_scripts_pdf(p,leads,list_context=list_context)
    pdf_name=pdf_filename(p,leads,list_context=list_context)
    d1,d2=st.columns(2)
    d1.download_button(
        f"Download Personalized Scripts PDF ({pdf_summary['audience_title']})" if leads else "Download Email Templates & Scripts (PDF)",
        pdf_bytes,
        pdf_name,
        "application/pdf",
        key=key+"_scripts_pdf",
        width="stretch",
        type="primary",
    )
    if dossier:
        d2.download_button("(c2) Full Research Dossier JSON",json.dumps(dossier,indent=2),f"lead_dossier_{today():%Y%m%d}.json","application/json",key=key+"_dossier_json",width="stretch")

ALIASES={
 "first":["first","First Name","first_name"],
 "middle":["middle","Middle Name"],
 "last":["last","Last Name","last_name"],
 "title":["title","Title","Role"],
 "company":["company","Company","Current Organization","Organization"],
 "city":["city","City"],"state":["state","State","State/Province"],
 "country":["country","Country/Territory","Country"],
 "zip":["zip","Postal Code","ZIP"],"street":["street","Street"],
 "email":["email","Email","Work Email ","Verified Direct Email"],
 "phone":["phone","Phone","Work Phone","Mobile Phone "],
 "source":["source","Source"],"subsource":["subsource","Sub-Source"],
 "url":["url","Public Source URL","Source URL"],
 "prior":["prior","Prior employer / plan"],"prior_timing":["prior_timing","Prior timing"],
 "age_band":["age_band","Age band"],"checked":["checked","Checked"],
 "role_verified":["role_verified","Role verified"],"email_verified":["email_verified","Email verified"],
 "phone_verified":["phone_verified","Phone verified"],
 "vertical":["vertical","Vertical"],"size":["size","Company size"],
 "segment":["segment","Target Segment"],"outreach":["outreach","Outreach angle"],
}

def import_csv(data):
    df=pd.read_csv(io.BytesIO(data),dtype=str,keep_default_na=False,encoding="utf-8-sig")
    if len(df)>1000: raise ValueError("Import up to 1,000 rows at a time.")
    out=[]
    for row in df.to_dict("records"):
        vals={}
        for k,aliases in ALIASES.items():
            for a in aliases:
                if a in row and clean(row[a]):
                    vals[k]=clean(row[a]);break
        if not vals.get("first") and row.get("Name"):
            vals["first"],vals["middle"],vals["last"]=split_name(row["Name"])
        # Imported records must be reviewed in this session before qualifying.
        vals.update(role_verified=False,email_verified=False,phone_verified=False)
        if "phone" in vals:
            vals["phone"]=normalize_phone(vals["phone"]) or vals["phone"]
        out.append(make_lead(**vals))
    return out

def lead_form(existing=None,key="new"):
    l=existing or make_lead(source="Digital",country="United States",state="FL",city=profile()["home_city"])
    with st.form(key):
        st.caption("Use public professional information only. Check the linked source before marking anything verified.")
        a,b,c=st.columns(3)
        first=a.text_input("First name",l["first"])
        middle=b.text_input("Middle name",l["middle"])
        last=c.text_input("Last name",l["last"])
        a,b=st.columns(2)
        title=a.text_input("Current title / role",l["title"])
        company=b.text_input("Current organization",l["company"])
        a,b,c=st.columns(3)
        city=a.text_input("City",l["city"])
        state=b.text_input("State (two letters)",l["state"])
        country=c.text_input("Country/Territory",l["country"] or "United States")
        a,b=st.columns(2)
        email=a.text_input("Direct professional email",l["email"])
        phone=b.text_input("Direct professional phone",l["phone"])
        a,b=st.columns(2)
        source=a.selectbox("Source",SOURCES,index=SOURCES.index(l["source"]) if l["source"] in SOURCES else SOURCES.index("Digital"))
        sub=b.text_input("Sub-Source (maximum 255 characters)",l["subsource"],max_chars=255)
        url=st.text_input("Public source URL",l["url"])
        a,b,c=st.columns(3)
        vertical=a.text_input("Vertical",l["vertical"])
        sizes=["","1–10","11–50","51–200","201–500","500+"]
        size=b.selectbox("Company size",sizes,index=sizes.index(l["size"]) if l["size"] in sizes else 0)
        ages=["","Under 35","35–44","45–55","56–64","65+"]
        age=c.selectbox("Publicly supported age band (optional)",ages,index=ages.index(l["age_band"]) if l["age_band"] in ages else 0)
        a,b=st.columns(2)
        prior=a.text_input("Prior employer / benefit plan (optional)",l["prior"])
        timing=b.text_input("Exact timing of prior employer / plan",l["prior_timing"],placeholder="e.g., left March 2026")
        a,b=st.columns(2)
        street=a.text_input("Business street address (optional)",l["street"])
        zipcode=b.text_input("Postal code (optional)",l["zip"])
        segment=st.selectbox("Target Segment",SEGMENTS,index=SEGMENTS.index(l["segment"]) if l["segment"] in SEGMENTS else 0)
        angle=st.text_area("Personalized outreach angle",l["outreach"])
        role_v=st.checkbox("I verified the current employer and role on the public source",value=truth(l["role_verified"]))
        email_v=st.checkbox("I verified this is the person's direct email on the public source",value=truth(l["email_verified"]))
        phone_v=st.checkbox("I verified this is the person's direct professional phone",value=truth(l["phone_verified"]))
        dnc=st.checkbox("Do not contact / opted out",value=truth(l["do_not_contact"]))
        submitted=st.form_submit_button("Save and check lead",type="primary")
    if submitted:
        if phone and not normalize_phone(phone):
            st.error("Enter a valid 10-digit US phone number.")
            return
        if email and not valid_email(email):
            st.error("Enter a valid email address or leave it blank.")
            return
        if not safe_url(url):
            st.error("Enter a public http or https source URL.")
            return
        if not first.strip() or not last.strip():
            st.error("Enter the named individual's first and last name.")
            return
        vals=dict(l)
        vals.update(first=first.strip(),middle=middle.strip(),last=last.strip(),title=title.strip(),company=company.strip(),
          city=city.strip(),state=normalize_state(state),country=country.strip(),email=email.strip().lower(),
          phone=normalize_phone(phone),source=source,subsource=sub.strip(),url=url.strip(),vertical=vertical.strip(),
          size=size,age_band=age,prior=prior.strip(),prior_timing=timing.strip(),street=street.strip(),zip=zipcode.strip(),
          segment=segment,outreach=angle.strip(),role_verified=role_v,email_verified=email_v,phone_verified=phone_v,
          do_not_contact=dnc,checked=today().isoformat())
        current=[x for x in lead_store() if x["id"]!=vals["id"]]
        st.session_state.leads=current
        removed=merge([make_lead(**vals)])
        st.session_state["lead_notice"]="Lead saved." + (" A duplicate was merged." if removed else "")
        st.rerun()

def review_section():
    with st.expander("Review, verify, or add a named lead",expanded=False):
        leads=lead_store()
        options=["__new__"]+[l["id"] for l in leads]
        lookup={l["id"]:l for l in leads}
        chosen=st.selectbox("Choose a lead",options,format_func=lambda x:"Add a new named lead" if x=="__new__" else f'{lookup[x]["first"]} {lookup[x]["last"]} — {lookup[x]["company"]}',key="review_choice")
        lead_form(lookup.get(chosen),key="edit_"+chosen)
        if chosen!="__new__":
            if st.button("Delete this lead",key="delete_"+chosen):
                st.session_state.leads=[l for l in leads if l["id"]!=chosen]
                st.rerun()
    with st.expander("Import a researched lead CSV"):
        st.caption("Imported leads remain on hold until you review their public sources. Use the template headers below.")
        template={c:"" for c in ["First Name","Last Name","Title","Company","City","State","Country/Territory","Postal Code","Email","Phone","Source","Sub-Source","Public Source URL","Age band","Prior employer / plan","Prior timing"]}
        download("Download import template",[template],"lead_import_template.csv","import_template")
        f=st.file_uploader("Lead CSV",type=["csv"],key="lead_upload")
        if st.button("Import leads",disabled=f is None):
            try:
                imported=import_csv(f.getvalue())
                removed=merge(imported)
                st.success(f"Imported {len(imported)} rows; {removed} duplicates removed.")
            except Exception as e:
                st.error(f"Could not import CSV: {e}")

def render():
    p=profile()
    st.title("🔎 Lead Generation")
    st.write("Describe exactly who you want to find. The app searches public sources and returns named professionals for qualification.")
    if "lead_notice" in st.session_state:
        st.success(st.session_state.pop("lead_notice"))
    quick_prompts=[
        ("501(c)(3) Nonprofit Leaders", f"501(c)(3) nonprofit executive directors in {p['home_city']} FL"),
        ("Nonprofit CFOs & Boards", f"nonprofit CFO finance director in {p['home_city']} FL"),
        ("401(k) Rollover: HR & Benefits", f"human resources benefits managers in {p['home_city']} FL"),
        ("University & College Staff", "university faculty and staff in Daytona Beach FL"),
        ("Networking: CPAs & Attorneys", f"CPA firms and estate planning attorneys in {p['home_city']} FL"),
    ]
    st.caption("Quick-fill a vertical prompt:")
    qcols=st.columns(len(quick_prompts))
    for col,(qlabel,qtext) in zip(qcols,quick_prompts):
        if col.button(qlabel,key="qp_"+qlabel,width="stretch"):
            st.session_state["last_prompt"]=qtext
            st.rerun()

    with st.form("lead_search"):
        prompt=st.text_area("What type of lead are you looking for?",value=st.session_state.get("last_prompt",""),placeholder="e.g., 501(c)(3) nonprofit executive directors in Daytona Beach FL",height=90)
        a,b,c=st.columns(3)
        vertical=a.selectbox("Vertical",list(VERTICALS))
        city=b.text_input("City or ZIP (optional)",placeholder="Uses your prompt or home city")
        states=p["licensed_states"] or ["FL"]
        state=c.selectbox("State",states,index=0)
        a,b,c,d=st.columns(4)
        age=a.selectbox("Age-band preference",["Prioritize 45–55","No age preference","Prioritize 35–44","Prioritize 56–64","Prioritize 65+"])
        size=b.selectbox("Company size",["Any","1–10","11–50","51–200","201–500","500+"])
        target_count=c.selectbox("Target lead count",[15,25,40],index=[15,25,40].index(p.get("lead_target_count",25)))
        expand=d.checkbox("Include nearby cities",value=False)
        submitted=st.form_submit_button("Generate leads",type="primary",width="stretch")
    if submitted:
        if not prompt.strip() and vertical=="Any":
            st.warning("Enter a description or choose a vertical.")
        elif not p["licensed_states"]:
            st.warning("Add at least one licensed state in Customize My App.")
        else:
            parsed=parse_prompt(prompt,p["home_city"])
            chosen_city=city.strip()
            if chosen_city.isdigit():
                match=next((c for c,v in CITIES.items() if chosen_city in v[3]),"")
                chosen_city=match or chosen_city
            with st.status("Running live multi-source lead generation…",expanded=True) as status_box:
                def _on_progress(msg):
                    status_box.write(msg)
                result=generate(
                    prompt,
                    p,
                    dict(city=chosen_city,state=state,vertical=vertical,size=size,expand=expand,target_count=target_count),
                    progress_cb=_on_progress,
                )
                status_box.update(label="Lead generation complete",state="complete",expanded=False)
            # Keep explicit filters strict. Unknown values are retained only for review.
            filtered=[]
            for l in result["leads"]:
                if l["state"] and l["state"]!=state: continue
                if size!="Any" and l["size"] and l["size"]!=size: continue
                filtered.append(l)
            result["leads"]=filtered
            st.session_state.last_search=result
            st.session_state.last_prompt=prompt
            st.session_state.age_preference=age
            merge(filtered)
            st.rerun()

    result=st.session_state.get("last_search")
    with st.expander("Quality Gate checklist — required for every qualified lead",expanded=True):
        st.markdown(f"""
- **Named individual:** first and last name; no company-only records.
- **Verified direct contact:** a verified direct email is required for the primary Salesforce CSV. Generic addresses such as info@ and office@ do not qualify. Phone-only leads go into a separate file.
- **Current employer and role:** verified against a public source checked within 30 days. Any prior employer or benefit plan must include exact timing.
- **Source tracking:** valid Salesforce Source and a Sub-Source of 255 characters or fewer.
- **Phone:** valid US number, normalized to (xxx) xxx-xxxx.
- **Location:** Country/Territory paired with State; licensed states: **{", ".join(p["licensed_states"]) or "None selected"}**.
- **No duplicates:** deduplicated by email and by name + company.
- **Age preference:** 45–55 receives priority by default. Age is optional and never excludes a lead; unknown ages stay unknown.
""")
        st.caption("Verification means the information was published by the cited public source or checked by you. It does not guarantee email deliverability or consent to contact.")

    leads=lead_store()
    scope="All saved leads"
    if result:
        scope=st.radio("Show",["Latest search","All saved leads"],horizontal=True,index=1)
    shown=leads
    if result and scope=="Latest search":
        ids={l["id"] for l in result["leads"]}
        keys={(norm(l["first"]+l["last"]),norm(l["company"])) for l in result["leads"]}
        shown=[l for l in leads if l["id"] in ids or (norm(l["first"]+l["last"]),norm(l["company"])) in keys]
    shown=[l for l in shown if not l["state"] or l["state"] in p["licensed_states"]]
    avail_verts=sorted({l.get("vertical") for l in shown if l.get("vertical")})
    vf1,vf2=st.columns([2.5,1.2],vertical_alignment="bottom")
    chosen_vert_filter=vf1.selectbox(
        "Filter active lead list by vertical (also personalizes your exported PDF)",
        ["All verticals"]+avail_verts,
        key="active_vertical_filter",
    )
    if chosen_vert_filter!="All verticals":
        shown=[l for l in shown if l.get("vertical")==chosen_vert_filter]
    if vf2.button("🔄 Refresh Live Leads Now",key="refresh_live_leads_btn",width="stretch"):
        refresh_vert=chosen_vert_filter if chosen_vert_filter!="All verticals" else (p.get("lead_verticals") or ["Education / 403(b)"])[0]
        refresh_prompt=f"{VERTICALS.get(refresh_vert, refresh_vert)} in {p['home_city']} {(p['licensed_states'] or ['FL'])[0]}"
        with st.status(f"Refreshing live {refresh_vert} leads…",expanded=True) as rbox:
            refreshed=generate(
                refresh_prompt,
                p,
                dict(city="",state=(p["licensed_states"] or ["FL"])[0],vertical=refresh_vert,size="Any",expand=False,target_count=p.get("lead_target_count",25)),
                progress_cb=lambda m: rbox.write(m),
            )
            rbox.update(label="Live refresh complete",state="complete",expanded=False)
        for rl in refreshed["leads"]:
            rl["vertical"]=refresh_vert
        st.session_state.last_search=refreshed
        st.session_state.last_prompt=refresh_prompt
        merge(refreshed["leads"])
        st.rerun()

    if result:
        st.caption("Search: "+" | ".join(result["queries"]))
        if not result["leads"]:
            st.info("The search did not extract named individuals from accessible public pages. Use the public search results below to research a business, or add and review a named lead. No leads have been invented.")
    pref=st.session_state.get("age_preference","Prioritize 45–55")
    groups,_=split_leads(shown,p["licensed_states"])
    a,b,c=st.columns(3)
    a.metric("Verified-email leads",len(groups["Verified email"]))
    b.metric("Phone-only leads",len(groups["Phone only"]))
    c.metric("Needs review",len(groups["Needs review"]))

    def rows_for(items):
        rows=display_rows(items,priority=pref!="No age preference")
        target=pref.replace("Prioritize ","") if pref!="No age preference" else ""
        for r in rows:
            if r["Age-band priority"]=="Priority: 45–55": r["Age-band priority"]="45–55"
            if target and r["Age-band priority"]==target: r["Age-band priority"]="Priority: "+target
        rows.sort(key=lambda r:({"PASS":0,"PHONE ONLY":1,"HOLD":2}[r["Threshold"]],0 if r["Age-band priority"].startswith("Priority") else 1,-r["Qualification Score"]))
        return rows

    tabs=st.tabs(["Qualified email leads","Phone-only leads","Needs review","All leads"])
    for tab,items in zip(tabs,[groups["Verified email"],groups["Phone only"],groups["Needs review"],shown]):
        with tab:
            if not items:
                st.info("No leads in this group yet.")
            else:
                rows=rows_for(items)
                table(rows,links=["Public Source URL"])
                for r in rows[:12]:
                    with st.container(border=True):
                        st.markdown(f"**{r['Named Contact']}** — {r['Title']}, {r['Current Organization']}")
                        st.write(f"{r['Threshold']} · {r['Qualification Score']}/100 · {r['Verification Status']} · {r['City/State']}")
                        st.write("Email: "+(r["Verified Direct Email"] or "Not verified")+" | Phone: "+(r["Normalized Phone"] or "Not listed"))
                        st.write(r["Outreach angle"])
                        if safe_url(r["Public Source URL"]):
                            st.link_button("View public source",r["Public Source URL"])
    if groups["Verified email"]:
        with st.expander(f"One-to-One Outreach Draft Starters ({len(groups['Verified email'])} verified-email leads)",expanded=False):
            st.caption("Each draft is individualized, non-salesy, and uses formal Dr./Professor greetings where appropriate. Review and send one-to-one through approved New York Life channels.")
            for vl in groups["Verified email"][:25]:
                subj,body=outreach_draft_starter(vl,p)
                st.markdown(f"**{vl['first']} {vl['last']}** — {vl['title']}, {vl['company']} (`{vl['email']}`)")
                st.code(f"To: {vl['email']}\nSubject: {subj}\n\n{body}",language=None,wrap_lines=True)
    if chosen_vert_filter!="All verticals":
        active_ctx=dict(prompt="",topic=chosen_vert_filter,vertical=chosen_vert_filter,city="",state=(p["licensed_states"] or ["FL"])[0])
    elif result and scope=="Latest search":
        active_ctx=dict(prompt=st.session_state.get("last_prompt",""),topic=result["topic"],city=result["city"],state=result["state"])
    else:
        active_ctx=None
    exports(shown,"leadgen",list_context=active_ctx)
    review_section()

    st.subheader("Public search and research links")
    if result:
        topic,city,state=result["topic"],result["city"],result["state"]
    else:
        topic,city,state=(p["niches"][0] if p["niches"] else "small business owners"),p["home_city"],(p["licensed_states"] or ["FL"])[0]
    links=search_links(topic,city,state)
    st.markdown(" · ".join(md_link(k,v) for k,v in links.items()))
    st.caption("These links open external searches. Apollo and LinkedIn may require your own account.")
    if result and result["results"]:
        with st.expander("Web search results and business research",expanded=not result["leads"]):
            st.caption("Business websites and directories are research sources, not qualified individual leads.")
            rows=[]
            for r in result["results"]:
                rows.append({"Result":r["title"],"Summary":r["snippet"],"Website":r["url"],
                  "Type":"Directory / social" if is_directory(r["url"]) else "Public website",
                  "Sunbiz lookup":google('site:search.sunbiz.org "'+company_from_title(r["title"])+'"')})
            table(rows,links=["Website","Sunbiz lookup"])

def draft(l,p,kind="Introduction",context="",language=None,tone=None):
    language=language or p["language"]
    tone=tone or p["tone"]
    first=clean(l.get("first")) or "there"
    company=clean(l.get("company")) or "your organization"
    city=clean(l.get("city")) or p["home_city"]
    sender=p["display_name"]
    signature=signature_block(p)
    if language=="Spanish":
        greeting=f"Hola {first}:" if first!="there" else "Hola:"
        opening=f"Fue un placer coincidir con usted en {context or city}." if kind=="Event follow-up" else f"Espero que esté teniendo una buena semana. Trabajo con profesionales y negocios en {city} y quería presentarme."
        body=f"Me gustaría conocer un poco más sobre su trabajo en {company} y las prioridades que tiene para este año."
        if kind=="Follow-up": body=f"Quería retomar nuestra conversación sobre {company}, si le resulta conveniente."
        close="¿Le interesaría conversar unos 15 minutos cuando le sea conveniente? Si prefiere no recibir más mensajes, hágamelo saber."
        subject=f"Un saludo desde {city}"
        if tone=="Brief and professional": opening="Espero que se encuentre bien."
        return subject,f"{greeting}\n\n{opening} {body}\n\n{close}\n\nSaludos cordiales,\n{signature}"
    greeting=f"Hello {first},"
    if kind=="Event follow-up" or tone=="Event follow-up":
        opening=f"It was a pleasure meeting you{' at '+context if context else ''}. I enjoyed learning about your work at {company}."
    elif kind=="Follow-up":
        opening=f"I wanted to follow up on my earlier note and see whether a conversation would be useful."
    else:
        opening=f"I hope you're having a good week. I work with local professionals and businesses in {city}, and I wanted to introduce myself."
    body=f"I'd enjoy hearing about your experience at {company} and what priorities are on your mind this year."
    if context and kind!="Event follow-up" and tone!="Event follow-up":
        body=f"I noticed {context.rstrip('.')}. "+body
    if tone=="Brief and professional":
        opening=f"I'm {sender} with New York Life, and I wanted to introduce myself."
    close="Would you be open to a brief 15-minute conversation? If you'd prefer not to hear from me, just let me know."
    subject=f"Connecting in {city}" if kind=="Introduction" else f"Following up — {company}"
    return subject,f"{greeting}\n\n{opening} {body}\n\n{close}\n\nBest regards,\n{signature}"

def outreach():
    p=profile()
    st.title("✍️ Outreach Drafts")
    st.caption("Create a non-salesy draft to review and copy. This app never sends messages.")
    leads=[l for l in lead_store() if not truth(l.get("do_not_contact"))]
    lookup={l["id"]:l for l in leads}
    choice=st.selectbox("Recipient",["__manual__"]+list(lookup),format_func=lambda x:"Enter a recipient" if x=="__manual__" else f'{lookup[x]["first"]} {lookup[x]["last"]} — {lookup[x]["company"]}')
    l=lookup.get(choice)
    with st.form("outreach_form"):
        a,b,c=st.columns(3)
        first=a.text_input("First name",l["first"] if l else "")
        company=b.text_input("Organization",l["company"] if l else "")
        city=c.text_input("City",l["city"] if l else p["home_city"])
        kind=st.selectbox("Draft type",["Introduction","Event follow-up","Follow-up"])
        a,b=st.columns(2)
        tone=a.selectbox("Tone",TONES,index=TONES.index(p["tone"]))
        language=b.selectbox("Language",["English","Spanish"],index=["English","Spanish"].index(p["language"]))
        context=st.text_input("Optional public detail or event name",placeholder="e.g., the Ormond Beach Chamber Business After Hours")
        go=st.form_submit_button("Generate draft",type="primary")
    if go:
        subject,body=draft(dict(first=first,company=company,city=city),p,kind,context,language,tone)
        st.session_state.outreach_subject=subject
        st.session_state.outreach_body=body
    if "outreach_body" in st.session_state:
        subject=st.text_input("Subject",key="outreach_subject")
        body=st.text_area("Edit your draft",key="outreach_body",height=260)
        st.caption("Use the copy icon on the text below to copy the finished draft.")
        st.code(f"Subject: {subject}\n\n{body}",language=None,wrap_lines=True)
        st.download_button("Download draft",f"Subject: {subject}\n\n{body}","outreach_draft.txt",key="draft_download")
    st.warning("Review and obtain any required New York Life approval before sending through approved channels. Respect opt-outs. Stay strictly within your active registration scope (" + p.get("registration_scope","Life & Fixed Products Only") + ") and never promise more than contractual guarantees.")
