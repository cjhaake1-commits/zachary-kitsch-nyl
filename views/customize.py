import copy
import html
import json
import streamlit as st
from core.common import *

def base_url():
    try:
        url = st.context.url or ""
    except Exception:
        url = ""
    if not url:
        try:
            host = st.context.headers.get("Host","localhost:8501")
        except Exception:
            host = "localhost:8501"
        url = ("http://" if host.startswith(("localhost","127.")) else "https://") + host
    parsed = urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}/"

def link(params):
    from urllib.parse import urlencode
    return base_url()+"?"+urlencode(params)

def apply(p):
    st.session_state.profile = validate_profile(p)
    st.query_params["settings"] = encode_profile(st.session_state.profile)
    st.session_state.custom_version = st.session_state.get("custom_version",0)+1

def copy_button(url):
    data = json.dumps(url).replace("<","\\u003c")
    st.iframe(f"""
    <button id="copy" style="background:#1769aa;color:white;border:0;border-radius:8px;padding:12px 18px;font-size:16px;font-weight:600;cursor:pointer;width:100%">Copy My Customized Link</button>
    <div id="status" style="font:14px sans-serif;margin-top:6px;color:#888"></div>
    <script>
    const value={data};
    document.getElementById('copy').addEventListener('click',async()=>{{
      const status=document.getElementById('status');
      try {{
        await navigator.clipboard.writeText(value);
        status.textContent='Copied. Bookmark this link to reopen your customized app.';
      }} catch(e) {{
        const t=document.createElement('textarea');
        t.value=value; document.body.appendChild(t); t.select();
        const ok=document.execCommand('copy'); t.remove();
        status.textContent=ok?'Copied. Bookmark this link to reopen your customized app.':'Select and copy the link shown in the app.';
      }}
    }});
    </script>
    """,height=85)

def render():
    p = profile()
    st.title("🎨 Customize My App")
    st.write("Make this command center your own. Save your changes, then bookmark or copy your customized link.")
    v = st.session_state.get("custom_version",0)
    theme = st.selectbox("Theme preset",list(THEMES),index=list(THEMES).index(p["theme"]),key=f"theme_{v}")
    if theme != p["theme"]:
        st.caption("Changing the theme applies its suggested accent color when you save, unless you choose another accent below.")
    with st.form(f"customize_{v}"):
        st.subheader("Your identity")
        name = st.text_input("Display name",p["display_name"],max_chars=120)
        title = st.text_input("Professional title",p["title"],max_chars=120)
        subtitle = st.text_input("Subtitle",p["subtitle"],max_chars=120)
        a,b = st.columns(2)
        contact_phone = a.text_input("Phone for your email signature (optional)",p.get("contact_phone",""),max_chars=120,placeholder="Add your business phone")
        contact_email = b.text_input("Email for your email signature (optional)",p.get("contact_email",""),max_chars=120,placeholder="Add your New York Life email")
        accent = st.color_picker("Brand accent color",p["accent"])
        st.subheader("Your market")
        a,b = st.columns(2)
        city = a.selectbox("Home base city",list(CITIES),index=list(CITIES).index(p["home_city"]))
        radius = b.slider("Radius (miles)",1,100,int(p["radius"]))
        niches = st.text_area("Target markets / niches (one per line)",value="\n".join(p["niches"]),height=120)
        licensed = st.multiselect("States where you are licensed",STATES,default=p["licensed_states"],help="Only include states in which you currently hold the required licenses.")
        reg_scope = st.selectbox("Registration & product scope",REGISTRATION_SCOPES,index=REGISTRATION_SCOPES.index(p.get("registration_scope","Life & Fixed Products Only")))
        st.caption("All email templates, outreach scripts, and PDF exports automatically stay strictly within Life & Fixed Products (life insurance, fixed annuities, guaranteed lifetime income, and long-term care protection) until you switch this after passing your exams.")
        st.subheader("Lead generation preferences")
        lead_verts = st.multiselect("Preferred lead generation verticals",LEAD_VERTICAL_OPTIONS,default=p.get("lead_verticals",DEFAULT["lead_verticals"]),help="Choose which verticals are included in your daily live lead list.")
        lead_count = st.selectbox("Default lead list batch size",[15,25,40],index=[15,25,40].index(p.get("lead_target_count",25)))
        st.subheader("Outreach preferences")
        a,b = st.columns(2)
        tone = a.selectbox("Preferred outreach tone",TONES,index=TONES.index(p["tone"]))
        language = b.selectbox("Default outreach language",["English","Spanish"],index=["English","Spanish"].index(p["language"]))
        st.subheader("Visible modules")
        modules = st.multiselect("Choose the modules shown in your navigation",MODULES,default=p["modules"],help="Command Center and Customize My App always remain available.")
        st.subheader("Quick links / bookmarks")
        bookmark_text = st.text_area("One bookmark per line: Label | https://example.com",value="\n".join(f'{b["label"]} | {b["url"]}' for b in p["bookmarks"]),height=120)
        save = st.form_submit_button("Save my customization",type="primary",width="stretch")
    if save:
        try:
            bookmarks = []
            for line in bookmark_text.splitlines():
                if not line.strip():
                    continue
                if "|" not in line:
                    raise ValueError("Separate each bookmark label and URL with |.")
                label,url = line.split("|",1)
                bookmarks.append({"label":label.strip(),"url":url.strip()})
            if theme != p["theme"] and accent.lower()==p["accent"].lower():
                accent = THEMES[theme]["accent"]
            new = dict(p,contact_phone=contact_phone,contact_email=contact_email,display_name=name,title=title,subtitle=subtitle,theme=theme,accent=accent,home_city=city,radius=radius,
                       niches=[x.strip() for x in niches.splitlines() if x.strip()],licensed_states=licensed,registration_scope=reg_scope,lead_verticals=lead_verts or DEFAULT["lead_verticals"],lead_target_count=lead_count,tone=tone,
                       language=language,modules=modules,bookmarks=bookmarks)
            verts_changed = (new.get("lead_verticals") != p.get("lead_verticals")) or (new.get("lead_target_count") != p.get("lead_target_count"))
            apply(new)
            if verts_changed:
                from core.search import daily_lead_list
                st.session_state.leads = daily_lead_list(st.session_state.profile)
                st.session_state.pop("login_notified_date", None)
                st.session_state.lead_banner_dismissed = False
            st.session_state.custom_saved = True
            st.rerun()
        except ValueError as e:
            st.error(str(e))
    if st.session_state.pop("custom_saved",False):
        st.success("Customization saved. Copy the link below to keep these settings.")

    st.subheader("Your customized link")
    current = profile()
    url = link({"settings":encode_profile(current)})
    copy_button(url)
    st.code(url,language=None,wrap_lines=True)
    st.caption("This link contains only your app preferences, not your leads or activity. Anyone who receives the link can see those preferences.")
    st.markdown(md_link("Open a direct link to Customize My App",link({"customize":"1","settings":encode_profile(current)})))

    st.subheader("Export or import a preset")
    a,b = st.columns(2)
    a.download_button("Download customization preset",json.dumps(current,indent=2,ensure_ascii=False),"zachary_kitsch_customization.json","application/json",width="stretch")
    uploaded = b.file_uploader("Import customization preset",type=["json"],key="preset_upload")
    if uploaded is not None and st.button("Apply imported preset"):
        try:
            if uploaded.size>100000:
                raise ValueError("Preset file is too large.")
            apply(json.loads(uploaded.getvalue()))
            st.session_state.custom_saved=True
            st.rerun()
        except (ValueError,UnicodeDecodeError) as e:
            st.error(f"Could not import preset: {e}")
    if st.button("Reset customization to defaults"):
        apply(copy.deepcopy(DEFAULT))
        st.rerun()

    st.divider()
    st.subheader("Back up your workspace")
    st.caption("Leads, activity, and notes stay only in this browser session and are not shared with other visitors. Download a backup before closing the app. Store backups only in approved locations.")
    keys = ["leads","activity","event_actions","custom_events","referrals","meetings","refresh_log"]
    backup = {k:st.session_state.get(k, {} if k=="event_actions" else []) for k in keys}
    st.download_button("Download workspace backup",json.dumps(backup,indent=2,ensure_ascii=False,default=str),"zachary_kitsch_workspace_backup.json","application/json")
    restore = st.file_uploader("Restore workspace backup",type=["json"],key="workspace_upload")
    if restore is not None and st.button("Restore workspace"):
        try:
            if restore.size>5_000_000:
                raise ValueError("Backup is too large.")
            data=json.loads(restore.getvalue())
            if not isinstance(data,dict):
                raise ValueError("Backup must be an object.")
            from core.search import make_lead
            from datetime import date
            restored={}
            for k in keys:
                default={} if k=="event_actions" else []
                value=data.get(k,default)
                if not isinstance(value,type(default)):
                    raise ValueError(f"Invalid {k}.")
                restored[k]=value
            restored["leads"]=[make_lead(**l) for l in restored["leads"]]
            for e in restored["custom_events"]:
                date.fromisoformat(e["date"])
                if not isinstance(e["event"],str):
                    raise ValueError("Invalid event.")
            for k in ["activity","referrals","meetings","refresh_log"]:
                if not all(isinstance(x,dict) for x in restored[k]):
                    raise ValueError(f"Invalid {k}.")
            for r in restored["activity"]:
                if "activity_date" not in r:
                    raise ValueError("Invalid activity.")
                for field in ["outreach_attempts","conversations","appointments_booked","appointments_held","sales","commission"]:
                    float(r.get(field,0))
            for r in restored["event_actions"].values():
                for field in ["conversations","introductions","followups","appointments"]:
                    int(r[field])
            st.session_state.update(restored)
            st.success("Workspace restored.")
        except Exception as e:
            st.error(f"Could not restore workspace: {e}")
