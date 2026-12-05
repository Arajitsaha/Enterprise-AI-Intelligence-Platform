from pathlib import Path
import hashlib
from src.pdf_loader import extract_text_from_pdf
from src.text_chunker import chunk_text
from src.vector_store import add_chunks

def ingest_pdf(pdf_path: str, user_id: str | None = None) -> dict:
    path = Path(pdf_path)
    text = extract_text_from_pdf(str(path))
    if not text:
        raise ValueError(f"No selectable text was extracted from {path.name}. Is it scanned?")
    chunks = chunk_text(text)
    document_id = hashlib.sha256(f"{user_id or ''}:{path.name}:{path.stat().st_size}".encode()).hexdigest()[:16]
    stored = add_chunks(chunks, path.name, document_id, user_id)
    return {"document_name": path.name, "document_id": document_id, "characters": len(text), "chunks": stored}
