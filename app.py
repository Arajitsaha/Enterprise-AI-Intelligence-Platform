import html

import streamlit as st

from src import activity, charts
from src.auth_ui import stretch
from src.health import agent_status
from src.ui import (apply_theme, require_login, render_sidebar, greeting, stat_tile, clean_name)
from src.vector_store import list_documents

st.set_page_config(page_title="Enterprise AI Intelligence Platform", page_icon="🧠", layout="wide",
                   initial_sidebar_state="expanded")
apply_theme()
user = require_login()
render_sidebar(user)
uid = user["id"]


def chart_card(key, title, fig, empty_msg="No activity yet — use a module and it will appear here."):
    with st.container(key=f"card_{key}"):
        st.markdown(f'<div class="card-title">{title}</div>', unsafe_allow_html=True)
        if fig is None:
            st.markdown(f'<div class="empty">{empty_msg}</div>', unsafe_allow_html=True)
        else:
            st.plotly_chart(fig, config={"displayModeBar": False}, **stretch(st.plotly_chart))


# ---- Greeting
st.markdown(f'<div class="page-head"><div class="page-icon">👋</div><div><h1>{html.escape(greeting(user["name"]))}</h1>'
            '<p>Here\'s what\'s happening across your AI workspace.</p></div></div>', unsafe_allow_html=True)

# ---- KPI tiles (all numbers come from this user's real activity)
s = activity.summary(uid)
online, detail = agent_status()
t1, t2, t3, t4 = st.columns(4)
t1.markdown(stat_tile("📄", "Documents Processed", f"{s['documents']:,}", "↗ Analytics"), unsafe_allow_html=True)
t2.markdown(stat_tile("💬", "AI Queries", f"{s['queries']:,}", "↗ Usage insights", "#22D3EE"), unsafe_allow_html=True)
t3.markdown(stat_tile("📝", "Resumes Created", f"{s['resumes']:,}", "Resume Studio", "#3B82F6"), unsafe_allow_html=True)
dot = f'<span class="dot {"on" if online else "off"}"></span>{"Online" if online else "Offline"}'
t4.markdown(stat_tile("🤖", "AI Agent Status", dot, detail, "#22C55E" if online else "#EF4444", raw_value=True),
            unsafe_allow_html=True)
st.write("")

# ---- Charts
c1, c2 = st.columns(2)
with c1:
    chart_card("pie", "AI usage by module", charts.usage_pie(activity.usage_by_module(uid)))
with c2:
    chart_card("donut", "Document types", charts.doctype_donut(activity.document_types(uid)))
c3, c4 = st.columns(2)
with c3:
    chart_card("bar", "Daily AI activity (last 14 days)", charts.daily_bar(activity.daily_activity(uid, 14)))
with c4:
    chart_card("line", "Weekly AI query trend (last 8 weeks)", charts.weekly_line(activity.weekly_query_trend(uid, 8)))

# ---- Recent activity + agent stats
f1, f2 = st.columns([1.3, 1])
with f1:
    with st.container(key="card_feed"):
        st.markdown('<div class="card-title">Recent activity</div>', unsafe_allow_html=True)
        events = activity.recent_activity(uid, 8)
        if not events:
            st.markdown('<div class="empty">Nothing yet. Your actions will show up here.</div>', unsafe_allow_html=True)
        for e in events:
            pill = '<span class="pill err">failed</span>' if e["status"] != "ok" else f'<span class="pill">{html.escape(e["module"])}</span>'
            st.markdown(f'<div class="feed-item"><div><div class="feed-main">{html.escape(e["label"])}</div>'
                        f'<div class="feed-sub">{pill}</div></div><div class="feed-sub">{activity.time_ago(e["ts"])}</div></div>',
                        unsafe_allow_html=True)
with f2:
    with st.container(key="card_agent"):
        st.markdown('<div class="card-title">AI agent usage</div>', unsafe_allow_html=True)
        top = (activity.usage_by_module(uid) or [("—", 0)])[0][0]
        rate = f"{s['success_rate']:.0f}%" if s["success_rate"] is not None else "—"
        avg = f"{s['avg_seconds']:.1f}s" if s["avg_seconds"] else "—"
        last = activity.time_ago(s["last_used"]) if s["last_used"] else "—"
        for k, v in [("Total queries", f"{s['queries']:,}"), ("Success rate", rate), ("Avg response time", avg),
                     ("Most used module", top), ("Last used", last)]:
            st.markdown(f'<div class="kv"><span>{k}</span><span>{html.escape(v)}</span></div>', unsafe_allow_html=True)

# ---- Workspace launchers + knowledge base
st.write("")
st.subheader("🚀 AI Workspace")
try:
    names = list_documents(str(uid)) or []
except Exception:
    names = []
a, b = st.columns(2)
with a:
    with st.container(key="card_m1"):
        st.markdown("### 📚 AI Document Assistant")
        st.write("Upload PDFs, index them, and ask grounded questions with Retrieval-Augmented Generation.")
        st.page_link("pages/1_AI_Document_Assistant.py", label="Open Document Assistant →", icon="📚", **stretch(st.page_link))
    st.write("")
    with st.container(key="card_m2"):
        st.markdown("### 📝 AI Resume Studio")
        st.write("Tailor resumes to job descriptions, review matching skills, and generate cover letters.")
        st.page_link("pages/2_AI_Resume_Studio.py", label="Open Resume Studio →", icon="📝", **stretch(st.page_link))
with b:
    with st.container(key="card_m3"):
        st.markdown("### 📄 AI Document Workspace")
        st.write("Create or edit documents using prompts and reference examples; export to PDF, Word, PowerPoint, or text.")
        st.page_link("pages/2_Document_Workspace.py", label="Open Document Workspace →", icon="📄", **stretch(st.page_link))
    st.write("")
    with st.container(key="card_m4"):
        st.markdown("### 💰 AI Financial Intelligence")
        st.write("Analyze balance sheets, estimate project costs and profit, assess inflation and currency risk, and simulate deal negotiations.")
        st.page_link(
            "pages/4_AI_Financial_Intelligence.py",
            label="Open Financial Intelligence →",
            icon="💰",
            **stretch(st.page_link)
        )

    st.write("")
    with st.container(key="card_m5"):
        st.markdown("### 🗂️ Knowledge Base")
        if names:
            for n in names:
                st.write(f"• {clean_name(n)}")
        else:
            st.info("No indexed PDFs yet. Add documents in the AI Document Assistant.")
st.caption("Enterprise AI Intelligence Platform | Python • Streamlit • ChromaDB • Ollama")
