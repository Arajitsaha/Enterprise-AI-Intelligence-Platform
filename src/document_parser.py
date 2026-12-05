from io import BytesIO
from pathlib import Path

def extract_document_text(file_name: str, file_bytes: bytes) -> str:
    ext=Path(file_name).suffix.lower()
    if ext==".pdf":
        from pypdf import PdfReader
        return "\n\n".join((p.extract_text() or "").strip() for p in PdfReader(BytesIO(file_bytes)).pages).strip()
    if ext==".docx":
        from docx import Document
        d=Document(BytesIO(file_bytes))
        parts=[p.text.strip() for p in d.paragraphs if p.text.strip()]
        for t in d.tables:
            for r in t.rows: parts.append(" | ".join(c.text.strip() for c in r.cells))
        return "\n".join(parts).strip()
    if ext==".pptx":
        from pptx import Presentation
        prs=Presentation(BytesIO(file_bytes)); parts=[]
        for n,s in enumerate(prs.slides,1):
            lines=[sh.text.strip() for sh in s.shapes if getattr(sh,"has_text_frame",False) and sh.text.strip()]
            parts.append(f"SLIDE {n}\n"+"\n".join(lines))
        return "\n\n".join(parts).strip()
    if ext in {".txt",".md"}: return file_bytes.decode("utf-8",errors="replace").strip()
    raise ValueError("Supported formats: PDF, DOCX, PPTX, TXT, MD.")
