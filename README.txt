Integration guide:
1. Copy pages/2_Document_Workspace.py to your existing pages folder.
2. Copy src/document_parser.py, src/document_ai_engine.py, src/document_exporter.py to existing src folder.
3. Add python-docx, python-pptx, pypdf to requirements.txt if missing. reportlab/httpx already in your requirements.
4. Keep app.py and existing RAG/resume files intact for now.
5. Run python -m streamlit run app.py.

The page includes RAG Q&A (uses your existing answer_question/list_documents), prompt-based document editing/creation, optional few-shot reference files, and PDF/DOCX/PPTX/TXT export.
Exports rebuild textual content; exact original layout, images, tables, and PPT animations are not retained. Inspect output.
