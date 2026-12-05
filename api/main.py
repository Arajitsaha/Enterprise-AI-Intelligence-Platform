from pathlib import Path
import shutil
import uuid
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel
from src.ingestion import ingest_pdf
from src.rag_engine import answer_question
from src.vector_store import list_documents

app = FastAPI(title="Enterprise AI Intelligence Platform", version="0.1.0")
UPLOAD_DIR = Path("data/pdfs")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

class AskRequest(BaseModel):
    question: str
    top_k: int = 4

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/documents")
def documents():
    return {"documents": list_documents()}

@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")
    safe_name = Path(file.filename).name
    destination = UPLOAD_DIR / f"{uuid.uuid4().hex}_{safe_name}"
    try:
        with destination.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        result = ingest_pdf(str(destination))
        return result
    except Exception as exc:
        destination.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc

@app.post("/ask")
def ask(request: AskRequest):
    try:
        return answer_question(request.question, top_k=request.top_k)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
