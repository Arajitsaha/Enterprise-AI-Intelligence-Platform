import streamlit as st
from pathlib import Path
import shutil
import uuid
from src.ingestion import ingest_pdf
from src.rag_engine import answer_question
from src.vector_store import list_documents

st.set_page_config(page_title="Enterprise AI Intelligence Platform", page_icon="🧠", layout="wide")
st.title("🧠 Enterprise AI Intelligence Platform")
st.caption("Local PDF knowledge assistant powered by ChromaDB and Ollama")

with st.sidebar:
    st.header("Add documents")
    uploaded = st.file_uploader("Upload a PDF", type=["pdf"])
    if uploaded and st.button("Ingest PDF", type="primary"):
        folder = Path("data/pdfs")
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{uuid.uuid4().hex}_{Path(uploaded.name).name}"
        path.write_bytes(uploaded.getvalue())
        with st.spinner("Extracting text and indexing chunks…"):
            try:
                result = ingest_pdf(str(path))
                st.success(f"Indexed {result['chunks']} chunks from {result['document_name']}")
            except Exception as exc:
                path.unlink(missing_ok=True)
                st.error(str(exc))
    st.subheader("Indexed documents")
    names = list_documents()
    if names:
        for name in names:
            st.write(f"📄 {name}")
    else:
        st.info("No documents indexed yet.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

question = st.chat_input("Ask a question about your PDFs…")
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        with st.spinner("Searching documents and asking the local model…"):
            try:
                result = answer_question(question)
                st.markdown(result["answer"])
                if result.get("sources"):
                    with st.expander("Retrieved sources"):
                        for source in result["sources"]:
                            st.write(f"- {source['document_name']} (chunk {source['chunk_index']})")
                st.session_state.messages.append({"role": "assistant", "content": result["answer"]})
            except Exception as exc:
                st.error(f"Request failed: {exc}")
