import streamlit as st
from src.resume_parser import extract_resume_text
from src.resume_agent import tailor_resume, generate_cover_letter
from src.resume_templates import RESUME_TEMPLATES
from src.resume_pdf import create_resume_pdf
from src.ui import apply_theme, require_login, render_sidebar, page_header
from src.activity import track, log_event, MODULE_RESUME

st.set_page_config(page_title="AI Resume Studio", page_icon="📄", layout="wide")
apply_theme()
user = require_login()
render_sidebar(user)
page_header("📝", "AI Resume Studio", "Tailor your resume to a job description, choose a design, preview, and export PDF.")

with st.sidebar:
    st.header("Resume design")
    template_name = st.selectbox("Choose a template", list(RESUME_TEMPLATES.keys()))
    template = RESUME_TEMPLATES[template_name]
    st.write(template["description"])
    st.caption("ATS note: Executive Minimal, Classic Professional, and Compact One-Page are the most conservative layouts.")

left, right = st.columns(2)
with left:
    uploaded_pdf = st.file_uploader("Upload existing resume (PDF)", type=["pdf"])
with right:
    job_description = st.text_area(
        "Target job description",
        height=260,
        placeholder="Paste responsibilities, required skills, qualifications, and experience...",
    )

if uploaded_pdf:
    st.success(f"Resume uploaded: {uploaded_pdf.name}")

generate = st.button("✨ Analyze & Generate Tailored Resume", type="primary", use_container_width=True)

if generate:
    if not uploaded_pdf:
        st.error("Please upload a PDF resume first.")
    elif not job_description.strip():
        st.error("Please paste the target job description.")
    else:
        try:
            with st.spinner("Extracting resume and tailoring it with AI..."):
                resume_text = extract_resume_text(uploaded_pdf.getvalue())
                log_event(user["id"], MODULE_RESUME, "resume_parsed", kind="document", doc_type="PDF")
                with track(user["id"], MODULE_RESUME, "resume_generated"):
                    tailored = tailor_resume(resume_text, job_description)
                    pdf_bytes = create_resume_pdf(tailored, template)
                    cover_letter = generate_cover_letter(resume_text, job_description)

            st.session_state["resume_tailored_data"] = tailored
            st.session_state["resume_pdf_bytes"] = pdf_bytes
            st.session_state["resume_cover_letter"] = cover_letter
            st.session_state["resume_template_name"] = template_name
            st.success("Your tailored resume is ready.")
        except Exception as exc:
            st.error(f"Could not generate resume: {exc}")

tailored = st.session_state.get("resume_tailored_data")
if tailored:
    st.divider()
    st.subheader("Resume analysis")
    score = int(tailored.get("job_match_estimate", 0) or 0)
    score = max(0, min(100, score))
    st.metric("Estimated job match", f"{score}%")
    st.caption("This is an AI estimate, not an employer or ATS score.")

    matched, gaps = st.columns(2)
    with matched:
        st.markdown("**Resume-supported matched skills**")
        st.write(tailored.get("matched_skills") or ["No supported matched skills identified."])
    with gaps:
        st.markdown("**Potential skills to develop**")
        st.write(tailored.get("skills_to_develop") or ["No gaps identified by the model."])

    with st.expander("Preview tailored resume content", expanded=True):
        st.json(tailored)

    pdf_bytes = st.session_state.get("resume_pdf_bytes")
    if pdf_bytes:
        st.download_button(
            "⬇️ Download tailored resume PDF",
            data=pdf_bytes,
            file_name=f"tailored_resume_{st.session_state.get('resume_template_name','template').lower().replace(' ', '_')}.pdf",
            mime="application/pdf",
            use_container_width=True,
        )

    with st.expander("Job-specific cover letter"):
        st.text_area("Cover letter", value=st.session_state.get("resume_cover_letter", ""), height=260)
        st.download_button(
            "Download cover letter (.txt)",
            data=st.session_state.get("resume_cover_letter", ""),
            file_name="job_specific_cover_letter.txt",
            mime="text/plain",
        )
