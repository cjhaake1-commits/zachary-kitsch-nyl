from __future__ import annotations

import copy
import html
import streamlit as st

from core.common import *
from core.search import daily_lead_list, split_leads
from views import customize, events, leads, practice, resources, markets

st.set_page_config(page_title="Zachary Kitsch | New York Life Command Center",page_icon="🧭",layout="wide",initial_sidebar_state="auto")

if "profile" not in st.session_state:
    st.session_state.profile=copy.deepcopy(DEFAULT)
    encoded=st.query_params.get("settings","")
    if encoded:
        try:
            st.session_state.profile=decode_profile(encoded)
        except Exception:
            st.warning("This customization link could not be read. Default settings are being used.")

p=profile()
theme=THEMES[p["theme"]]
accent=p["accent"]

def slug(name):
    return re.sub(r"[^a-z0-9]+","-",name.lower()).strip("-")

st.markdown(f"""
<style>
.stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {{
 background:{theme['bg']}; color:{theme['text']};
}}
[data-testid="stSidebar"] {{background:{theme['panel']};border-right:1px solid {theme['border']};}}
.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp p,.stApp label,
.stApp [data-testid="stMarkdownContainer"], .stApp [data-testid="stCaptionContainer"],
.stApp [data-testid="stMetricValue"], .stApp [data-testid="stMetricLabel"],
.stApp [data-testid="stSidebarNav"] span {{color:{theme['text']};}}
.stApp a {{color:{accent};}}
.block-container {{max-width:1440px;padding-top:4rem;padding-bottom:3rem;}}
[data-testid="stMetric"], [data-testid="stVerticalBlockBorderWrapper"] {{
 background:{theme['panel']};border-color:{theme['border']};border-radius:12px;
}}
[data-testid="stMetric"] {{border:1px solid {theme['border']};padding:14px;}}
.brand {{border-bottom:2px solid {accent};padding:0 0 12px;margin-bottom:8px;}}
.brand-kicker {{font-size:.75rem;letter-spacing:.12em;font-weight:700;color:{accent};}}
.brand-name {{font-size:1.65rem;font-weight:750;color:{theme['text']};line-height:1.2;}}
.brand-sub {{font-size:.9rem;color:{theme['muted']};}}
.side-brand {{font-size:1.2rem;font-weight:750;color:{theme['text']};margin-bottom:8px;}}
[data-testid="stBaseButton-primary"] {{background:{accent};border-color:{accent};}}
[data-testid="stBaseButton-primary"] p {{color:{'#111111' if sum(int(accent[i:i+2],16) for i in (1,3,5))>420 else '#ffffff'};}}
[data-testid="stSidebarNav"] a[aria-current="page"] {{border-left:3px solid {accent};}}
.stApp input,.stApp textarea,.stApp [data-baseweb="select"] > div {{
 background-color:{theme['panel']};color:{theme['text']};
}}
.stApp [data-baseweb="select"] * {{color:{theme['text']};}}
@media(max-width:760px) {{
 .block-container {{padding:3.5rem .8rem 3rem;}}
 h1 {{font-size:1.8rem !important;}}
 [data-testid="stHorizontalBlock"] {{flex-wrap:wrap;gap:.6rem;}}
 [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{min-width:min(100%,140px);flex:1 1 140px;}}
 .stButton button,.stDownloadButton button {{min-height:44px;}}
 .brand-name {{font-size:1.3rem;}}
}}
[data-testid="stSidebarContent"] {{display:flex;flex-direction:column;}}
[data-testid="stSidebarUserContent"] {{order:-1;}}
</style>
""",unsafe_allow_html=True)

renderers={
 "Command Center":practice.home,
 "Daily War Room":practice.war_room,
 "Growth Plan":practice.growth,
 "Relationship Quarterback":practice.quarterback,
 "Lead Generation":leads.render,
 "Prospecting & Pipeline":practice.pipeline,
 "Lead Lists & Export":practice.lead_lists,
 "Event Prospecting":events.prospecting,
 "Event Schedule":events.schedule,
 "Opportunity Radar":resources.radar,
 "Group / Affinity Benefits":lambda:resources.playbook("Group / Affinity Benefits"),
 "Community Prospecting":lambda:resources.playbook("Community Prospecting"),
 "Outreach Drafts":leads.outreach,
 "Marketing Command Center":resources.marketing,
 "Referral & LinkedIn Network":resources.network,
 "Mailing & Targeting":resources.mailing,
 "Prospect Intelligence":resources.intelligence,
 "Meeting Intelligence":resources.meetings,
 "Business & Networking Desk":resources.business_desk,
 "Market Monitor":resources.market_monitor,
 "Practice Strategy":lambda:resources.playbook("Practice Strategy"),
 "Sales Coach & Practice":resources.coach,
 "401(k) Rollover Playbook":lambda:resources.playbook("401(k) Rollover Playbook"),
 "First-Sale Program":lambda:resources.playbook("First-Sale Program"),
 "Sales Autopilot":resources.autopilot,
 "Study Desk":resources.study,
 "Customize My App":customize.render,
 "501(c)(3) Nonprofits":markets.nonprofits,
 "Networking Hub":markets.networking,
 "401(k) Rollover Center":markets.rollovers,
 "Email Scripts":markets.scripts,
}

pages={}
nav={}
for group,names in GROUPS.items():
    visible=[]
    for name in names:
        if name in p["modules"]:
            page=st.Page(renderers[name],title=name,icon=ICONS[name],url_path="home" if name=="Command Center" else slug(name),default=name=="Command Center")
            pages[name]=page
            visible.append(page)
    if visible:
        nav[group]=visible

navigation=st.navigation(nav,position="sidebar")

with st.sidebar:
    st.markdown(f'<div class="side-brand">{html.escape(p["display_name"])}<br><span style="font-size:.8rem;font-weight:400">{html.escape(p["title"])} · New York Life</span></div>',unsafe_allow_html=True)
    if st.button("🎨 Customize My App",key="sidebar_customize",type="primary",width="stretch"):
        st.switch_page(pages["Customize My App"])
    if "Lead Generation" in pages:
        if st.button("🔎 Lead Generation",key="sidebar_leads",width="stretch"):
            st.switch_page(pages["Lead Generation"])
    st.caption(f"📍 {p['home_city']} · {p['radius']} miles")
    if p["bookmarks"]:
        st.markdown("**Quick links**")
        for b in p["bookmarks"]:
            st.markdown(md_link(b["label"],b["url"]))
    st.divider()
    st.caption("Your workspace is private to this browser session. Save a backup in Customize My App before closing.")

left,right=st.columns([3,1],vertical_alignment="center")
with left:
    st.markdown(f'<div class="brand"><div class="brand-kicker">ZACHARY KITSCH · NEW YORK LIFE</div><div class="brand-name">{html.escape(p["display_name"])}</div><div class="brand-sub">{html.escape(p["title"])} · {html.escape(p["subtitle"])}</div></div>',unsafe_allow_html=True)
with right:
    if st.button("🎨 Customize My App",key="top_customize",type="primary",width="stretch"):
        st.switch_page(pages["Customize My App"])

target=st.session_state.pop("navigate_to",None)
if target in pages:
    st.switch_page(pages[target])

if st.query_params.get("customize")=="1" and not st.session_state.get("opened_customize"):
    st.session_state.opened_customize=True
    del st.query_params["customize"]
    st.switch_page(pages["Customize My App"])

if "leads" not in st.session_state:
    st.session_state.leads=daily_lead_list(p)

today_iso=today().isoformat()
login_groups,_=split_leads(st.session_state.leads,p["licensed_states"])
n_email=len(login_groups["Verified email"])
n_phone=len(login_groups["Phone only"])

if st.session_state.get("login_notified_date")!=today_iso:
    st.session_state.login_notified_date=today_iso
    st.session_state.lead_banner_dismissed=False
    if n_email or n_phone:
        st.toast(
            f"New lead list ready for {today():%b %d, %Y}: {n_email} verified-email & {n_phone} phone-only leads!",
            icon="✨",
        )

if (n_email or n_phone) and not st.session_state.get("lead_banner_dismissed",False):
    with st.container(border=True):
        b1,b2,b3=st.columns([4,1.6,0.9],vertical_alignment="center")
        verts_preview=", ".join(p.get("lead_verticals",[])[:4])
        if len(p.get("lead_verticals",[]))>4:
            verts_preview+=f" +{len(p['lead_verticals'])-4} more"
        b1.markdown(
            f"✨ **New Lead List Ready for {today():%B %d, %Y}** — "
            f"**{n_email} verified-email** · **{n_phone} phone-only** leads "
            f"({verts_preview} · {p['home_city']} / Volusia & Flagler)"
        )
        if "Lead Generation" in pages and b2.button("Open Today's Lead List →",key="open_daily_leads",type="primary",width="stretch"):
            st.switch_page(pages["Lead Generation"])
        if b3.button("Dismiss",key="dismiss_lead_banner",width="stretch"):
            st.session_state.lead_banner_dismissed=True
            st.rerun()

navigation.run()

st.divider()
st.caption("Independent workspace for professional research. Not an official New York Life publication. Follow applicable licensing, privacy, and New York Life / FINRA requirements.")
