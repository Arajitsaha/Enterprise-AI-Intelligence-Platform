# Enterprise AI Intelligence Platform — Final Integrated Source

Includes the original RAG source, Resume Studio module, and Document Workspace module with a centralized Streamlit dashboard.

## Modules
- Dashboard (`app.py`)
- AI Document Assistant / PDF RAG (`pages/1_AI_Document_Assistant.py`)
- AI Resume Studio (`pages/2_AI_Resume_Studio.py`)
- Document Workspace (`pages/2_Document_Workspace.py`)
- FastAPI service (`api/main.py`)

## Local setup (Windows PowerShell)
```powershell
cd "D:\AI Project\Enterprise-AI-Intelligence-Platform"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
ollama pull qwen2.5:3b
ollama serve
```
Open another terminal, activate the venv, then:
```powershell
python -m streamlit run app.py
```
Open the URL printed by Streamlit, usually http://localhost:8501.

## Run FastAPI
```powershell
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```
API docs: http://127.0.0.1:8000/docs

## Tests
```powershell
python -m pytest
```

## GitHub push
Review the changes first:
```powershell
git status
git add .
git commit -m "Integrate AI dashboard, document workspace, and resume studio"
git push origin main
```

## Streamlit Community Cloud deployment
1. Push this project to a GitHub repository.
2. In Streamlit Community Cloud, create an app and select the repository, branch `main`, entrypoint `app.py`.
3. Configure any app secrets/environment values your Ollama proxy needs (for example `OLLAMA_PROXY_URL` and `OLLAMA_PROXY_TOKEN`) in the app's Secrets panel.
4. Deploy.

**Important deployment note:** Streamlit Cloud does not host your desktop Ollama process. For cloud AI inference, Ollama must be reachable through a secure proxy/tunnel or replaced with a hosted inference provider. Do not expose Ollama directly to the public internet. ChromaDB local storage and uploaded documents on ephemeral cloud instances may not persist across restarts unless configured with persistent storage.

## Docker
Build:
```powershell
docker build -t enterprise-ai-platform .
```
Run:
```powershell
docker run --rm -p 8501:8501 enterprise-ai-platform
```
Docker by itself does not provide Ollama model inference; configure a reachable secure inference endpoint.

## Security and production readiness
Before public use, add authentication, authorization, rate limiting, upload size/type validation, durable vector storage, secret management, audit logging, and review file handling. Never commit `.env`, tokens, or credentials.

## Notes
- PDF extraction supports selectable text. Scanned/image-only PDFs need OCR.
- DOCX/PPTX export reconstructs text and not original page/slide layouts, media, animations, or styling.

## Authentication, dashboard & per-user data (new)
- Real accounts in SQLite (`data/app.db`): scrypt password hashing, SMTP email verification (6-digit code, 15 min expiry, 5 attempts), forgot/reset password, login lockout after 5 failures, session-based page protection on every page.
- Each user sees only their own activity, indexed PDFs and dashboard charts (Plotly).
- **Setup:** copy `.env.example` to `.env`, fill the `SMTP_*` values and `APP_SECRET_KEY`, then `pip install -r requirements.txt` and `python -m streamlit run app.py`.
- No SMTP yet? Set `AUTH_DEV_SHOW_CODES=true` to show codes on screen (local testing only).
- Previously indexed PDFs have no owner and won't appear for any user: delete `vector_db/` and re-upload.
- The FastAPI service (`api/main.py`) is still unauthenticated: do not expose it publicly.

### Persistent accounts on Streamlit Cloud
Streamlit Cloud's disk is temporary, so SQLite data is lost on restart. Create a free Postgres database (e.g. neon.tech),
copy its connection string and add `DATABASE_URL = "postgresql://...?sslmode=require"` to the app's Secrets.
Tables are created automatically. Indexed PDFs (ChromaDB) are still stored on the temporary disk and must be re-uploaded after a restart.
