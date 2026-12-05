"""Shared premium theme, login guard, sidebar and layout helpers."""
import html
from datetime import datetime

import streamlit as st

from src.activity import app_tz
from src.auth_ui import current_user, logout, render_auth_screen, stretch

CSS = """
<style>
.stApp{background:radial-gradient(900px 500px at 8% -10%,rgba(139,92,246,.30),transparent 60%),
 radial-gradient(800px 500px at 100% 0%,rgba(34,211,238,.18),transparent 55%),
 radial-gradient(900px 600px at 50% 115%,rgba(59,130,246,.20),transparent 60%),
 linear-gradient(180deg,#070B1A,#0B1230);background-attachment:fixed;}
header[data-testid="stHeader"]{background:transparent;}
.block-container{padding-top:2rem;padding-bottom:3rem;max-width:1300px;}
h1,h2,h3{letter-spacing:-.01em;}
[data-testid="stSidebar"]{background:rgba(10,15,40,.75);backdrop-filter:blur(18px);border-right:1px solid rgba(255,255,255,.08);}
[data-testid="stSidebarNav"]{display:none;}
[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"]{border-radius:12px;padding:.55rem .8rem;margin:.1rem 0;
 border:1px solid transparent;transition:all .25s ease;}
[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"]:hover{transform:translateX(6px);
 background:linear-gradient(90deg,rgba(139,92,246,.28),rgba(34,211,238,.10));border-color:rgba(139,92,246,.45);}
[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"][aria-current="page"]{
 background:linear-gradient(90deg,rgba(139,92,246,.40),rgba(59,130,246,.18));border-color:rgba(139,92,246,.6);}
div[class*="st-key-card"]{background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.10);border-radius:18px;
 padding:1.1rem 1.25rem;backdrop-filter:blur(14px);box-shadow:0 10px 30px rgba(0,0,0,.28);}
.card-title{font-weight:700;font-size:1rem;margin-bottom:.4rem;color:#E5E7EB;}
.page-head{display:flex;gap:14px;align-items:center;margin-bottom:1rem;}
.page-head h1{margin:0;font-size:1.9rem;font-weight:800;background:linear-gradient(90deg,#C4B5FD,#67E8F9);
 -webkit-background-clip:text;-webkit-text-fill-color:transparent;}
.page-head p{margin:.1rem 0 0;color:#94A3B8;}
.page-icon{width:52px;height:52px;border-radius:16px;display:flex;align-items:center;justify-content:center;font-size:1.6rem;
 background:linear-gradient(135deg,#8B5CF6,#3B82F6);box-shadow:0 8px 24px rgba(139,92,246,.4);}
.stat{position:relative;overflow:hidden;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);
 border-radius:18px;padding:1.1rem 1.2rem;backdrop-filter:blur(14px);box-shadow:0 10px 30px rgba(0,0,0,.28);
 transition:transform .25s ease,border-color .25s ease;}
.stat:hover{transform:translateY(-4px);border-color:rgba(139,92,246,.6);}
.stat:before{content:"";position:absolute;inset:0 0 auto 0;height:3px;background:linear-gradient(90deg,var(--a,#8B5CF6),#22D3EE);}
.stat-icon{font-size:1.3rem;}
.stat-label{color:#94A3B8;font-size:.85rem;margin-top:.2rem;}
.stat-value{font-size:2rem;font-weight:800;line-height:1.2;color:#F8FAFC;}
.stat-sub{color:#67E8F9;font-size:.8rem;margin-top:.1rem;}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:8px;}
.dot.on{background:#22C55E;box-shadow:0 0 10px #22C55E;}.dot.off{background:#EF4444;box-shadow:0 0 10px #EF4444;}
.empty{height:220px;display:flex;align-items:center;justify-content:center;text-align:center;color:#94A3B8;
 border:1px dashed rgba(255,255,255,.15);border-radius:14px;padding:1rem;}
.feed-item{display:flex;justify-content:space-between;gap:10px;padding:.55rem 0;border-bottom:1px solid rgba(255,255,255,.07);}
.feed-item:last-child{border-bottom:none;}
.feed-main{font-weight:600;color:#E5E7EB;}.feed-sub{color:#94A3B8;font-size:.8rem;}
.pill{font-size:.72rem;padding:.1rem .5rem;border-radius:99px;background:rgba(139,92,246,.25);color:#DDD6FE;}
.pill.err{background:rgba(239,68,68,.25);color:#FECACA;}
.kv{display:flex;justify-content:space-between;padding:.5rem 0;border-bottom:1px solid rgba(255,255,255,.07);}
.kv span:first-child{color:#94A3B8;}.kv span:last-child{font-weight:700;}
.profile{display:flex;gap:10px;align-items:center;padding:.7rem;border-radius:14px;background:rgba(255,255,255,.06);
 border:1px solid rgba(255,255,255,.1);margin:.6rem 0;}
.avatar{width:40px;height:40px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:800;
 background:linear-gradient(135deg,#8B5CF6,#22D3EE);color:#fff;flex:none;}
.profile .n{font-weight:700;line-height:1.1;}.profile .e{color:#94A3B8;font-size:.75rem;word-break:break-all;}
.brand{font-size:1.25rem;font-weight:800;}.brand small{display:block;color:#94A3B8;font-weight:400;font-size:.75rem;}
.auth-hero{padding:2rem 1rem 0 0;}.auth-hero h1{font-size:2.6rem;font-weight:800;line-height:1.1;}
.auth-hero h1 span{background:linear-gradient(90deg,#A78BFA,#22D3EE);-webkit-background-clip:text;-webkit-text-fill-color:transparent;}
.auth-hero p{color:#94A3B8;font-size:1.05rem;}.auth-hero ul{list-style:none;padding:0;color:#CBD5E1;line-height:2;}
.brand-badge{width:64px;height:64px;border-radius:20px;display:flex;align-items:center;justify-content:center;font-size:2rem;
 background:linear-gradient(135deg,#8B5CF6,#3B82F6,#22D3EE);box-shadow:0 10px 30px rgba(139,92,246,.5);margin-bottom:1rem;}
button[kind="primary"],button[kind="primaryFormSubmit"]{background:linear-gradient(90deg,#8B5CF6,#3B82F6)!important;border:none!important;
 box-shadow:0 6px 20px rgba(139,92,246,.35);transition:transform .2s ease,box-shadow .2s ease;}
button[kind="primary"]:hover,button[kind="primaryFormSubmit"]:hover{transform:translateY(-2px);box-shadow:0 10px 26px rgba(59,130,246,.5);}
.stTextInput input,.stTextArea textarea{background:rgba(255,255,255,.05)!important;border-radius:12px!important;}
.stTextInput input:focus,.stTextArea textarea:focus{box-shadow:0 0 0 2px rgba(139,92,246,.6)!important;}
@media(max-width:768px){.auth-hero h1{font-size:1.9rem;}.block-container{padding-left:1rem;padding-right:1rem;}}
</style>
"""

HIDE_SIDEBAR = "<style>[data-testid='stSidebar'],[data-testid='stSidebarCollapsedControl'],[data-testid='collapsedControl']{display:none!important;}</style>"


def apply_theme() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def require_login() -> dict:
    """Call at the top of every page. Shows the login screen and stops if not signed in."""
    user = current_user()
    if user:
        return user
    st.markdown(HIDE_SIDEBAR, unsafe_allow_html=True)
    render_auth_screen()
    st.stop()


def render_sidebar(user: dict) -> None:
    with st.sidebar:
        st.markdown('<div class="brand">🧠 Enterprise AI<small>Intelligence Platform</small></div>', unsafe_allow_html=True)
        st.write("")
        st.page_link("app.py", label="Dashboard", icon="🏠")
        st.page_link("pages/1_AI_Document_Assistant.py", label="AI Document Assistant", icon="📚")
        st.page_link("pages/2_AI_Resume_Studio.py", label="AI Resume Studio", icon="📝")
        st.page_link("pages/2_Document_Workspace.py", label="Document Workspace", icon="📄")
        initials = "".join(w[0] for w in user["name"].split()[:2]).upper() or "?"
        st.markdown(f'<div class="profile"><div class="avatar">{html.escape(initials)}</div><div>'
                    f'<div class="n">{html.escape(user["name"])}</div><div class="e">{html.escape(user["email"])}</div>'
                    '</div></div>', unsafe_allow_html=True)
        if st.button("🚪 Logout", **stretch(st.button)):
            logout()
            st.switch_page("app.py")
        st.divider()


def page_header(icon: str, title: str, subtitle: str) -> None:
    st.markdown(f'<div class="page-head"><div class="page-icon">{icon}</div><div><h1>{html.escape(title)}</h1>'
                f'<p>{html.escape(subtitle)}</p></div></div>', unsafe_allow_html=True)


def greeting(name: str) -> str:
    hour = datetime.now(app_tz()).hour
    part = "morning" if hour < 12 else "afternoon" if hour < 17 else "evening"
    return f"Good {part}, {name.split()[0]}"


def stat_tile(icon, label, value, sub="", accent="#8B5CF6", raw_value=False) -> str:
    v = value if raw_value else html.escape(str(value))
    return (f'<div class="stat" style="--a:{accent}"><div class="stat-icon">{icon}</div>'
            f'<div class="stat-label">{html.escape(label)}</div><div class="stat-value">{v}</div>'
            f'<div class="stat-sub">{html.escape(sub)}</div></div>')


def clean_name(name: str) -> str:
    """Strip the upload uuid prefix added when PDFs are saved."""
    import re
    return re.sub(r"^[0-9a-f]{32}_", "", name or "")
