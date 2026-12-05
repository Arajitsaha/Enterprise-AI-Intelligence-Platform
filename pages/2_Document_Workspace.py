import streamlit as st
from src.document_parser import extract_document_text
from src.document_ai_engine import generate_document_text
from src.document_exporter import export_pdf,export_docx,export_pptx
from src.rag_engine import answer_question
from src.vector_store import list_documents
from src.ui import apply_theme, require_login, render_sidebar, page_header, clean_name
from src.activity import track, log_event, doc_type_of, MODULE_WORKSPACE

st.set_page_config(page_title="Document Workspace",page_icon="📚",layout="wide")
apply_theme()
user = require_login()
render_sidebar(user)
UID = str(user["id"])
page_header("📄", "Document Workspace", "Ask questions from indexed files, edit existing documents, create new documents, and use reference examples.")
mode=st.radio("Workspace mode",["Ask Indexed Documents (RAG)","Edit Existing Document","Create New Document"],horizontal=True)

if mode=="Ask Indexed Documents (RAG)":
    docs=[clean_name(d) for d in list_documents(UID)]
    st.subheader("Indexed documents")
    st.write(docs if docs else "No indexed documents. Ingest PDFs from the main app sidebar.")
    question=st.text_area("Ask a question about indexed documents")
    if st.button("Ask AI",type="primary"):
        if not question.strip(): st.warning("Enter a question.")
        else:
            try:
                with st.spinner("Retrieving context and generating answer..."):
                    with track(user["id"],MODULE_WORKSPACE,"workspace_rag"): result=answer_question(question,user_id=UID)
                st.markdown(result["answer"])
                if result.get("sources"):
                    with st.expander("Sources"):
                        for x in result["sources"]: st.write(f"- {clean_name(x.get('document_name'))} (chunk {x.get('chunk_index')})")
            except Exception as e: st.error(f"RAG failed: {e}")
else:
    upload=None; source=""
    if mode=="Edit Existing Document":
        upload=st.file_uploader("Upload source document",type=["pdf","docx","pptx","txt","md"],key="workspace_source")
        if upload:
            try:
                source=extract_document_text(upload.name,upload.getvalue())
                st.success(f"Read {upload.name}: {len(source)} characters")
                with st.expander("Source text preview"): st.text(source[:10000])
            except Exception as e: st.error(f"Could not parse document: {e}")
    prompt=st.text_area("Your instruction prompt",height=170,placeholder="Example: Rewrite this as a professional report; preserve facts and use clear headings.")
    samples=st.file_uploader("Few-shot style/reference examples (optional)",type=["pdf","docx","pptx","txt","md"],accept_multiple_files=True,key="workspace_examples")
    fmt=st.selectbox("Export format",["PDF","Word (DOCX)","PowerPoint (PPTX)","Plain text"])
    if st.button("✨ Generate document",type="primary",use_container_width=True):
        if mode=="Edit Existing Document" and not upload: st.error("Upload a document first.")
        elif not prompt.strip(): st.error("Enter a prompt.")
        else:
            try:
                with st.spinner("AI is working on the document..."):
                    examples=[extract_document_text(f.name,f.getvalue()) for f in (samples or [])]
                    for fl in ([upload] if upload else [])+list(samples or []):
                        log_event(user["id"],MODULE_WORKSPACE,"document_read",kind="document",doc_type=doc_type_of(fl.name))
                    with track(user["id"],MODULE_WORKSPACE,"workspace_generate",detail=mode):
                        output=generate_document_text(prompt,source,examples)
                st.session_state["workspace_generated_text"]=output
                st.session_state["workspace_generated_format"]=fmt
                st.success("Generated. Review before downloading.")
            except Exception as e: st.error(f"Generation failed: {e}")
    result=st.session_state.get("workspace_generated_text")
    if result:
        st.subheader("Review and edit generated content")
        edited=st.text_area("Content",value=result,height=400,key="workspace_editable_output")
        try:
            if fmt=="PDF":
                data=export_pdf(edited); st.download_button("Download PDF",data,file_name="ai_document.pdf",mime="application/pdf")
            elif fmt=="Word (DOCX)":
                data=export_docx(edited); st.download_button("Download DOCX",data,file_name="ai_document.docx",mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
            elif fmt=="PowerPoint (PPTX)":
                data=export_pptx(edited); st.download_button("Download PPTX",data,file_name="ai_document.pptx",mime="application/vnd.openxmlformats-officedocument.presentationml.presentation")
            else: st.download_button("Download TXT",data=edited,file_name="ai_document.txt",mime="text/plain")
        except Exception as e: st.error(f"Export failed: {e}")
