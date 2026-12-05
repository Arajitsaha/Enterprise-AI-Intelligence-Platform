# Enterprise AI Intelligence Platform

A local PDF RAG application using Python, Sentence Transformers, ChromaDB, Ollama (Qwen), FastAPI, and Streamlit.

## Prerequisites
- Python 3.11+ (Python 3.12 recommended)
- Ollama installed and running
- Model pulled locally: `ollama pull qwen2.5:3b`

## Setup (Windows PowerShell)
```powershell
git clone https://github.com/YOUR-USERNAME/Enterprise-AI-Intelligence-Platform.git
cd Enterprise-AI-Intelligence-Platform
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
ollama pull qwen2.5:3b
```

## Run Streamlit UI
```powershell
streamlit run app.py
```
Then open the local URL Streamlit prints (usually http://localhost:8501).

## Run API
```powershell
uvicorn api.main:app --host 127.0.0.1 --port 8000
```
Swagger docs: http://127.0.0.1:8000/docs

## Tests
```powershell
pytest
```

## Notes
- The embedding model `sentence-transformers/all-MiniLM-L6-v2` downloads from Hugging Face the first time it is used.
- Scanned/image-only PDFs need OCR; this starter version extracts selectable PDF text.
- The vector database is local and ignored by Git.
- This is a starter application, not production-hardened. Add authentication, authorization, upload size limits, secrets management, monitoring, and security review before exposing it to a network.
