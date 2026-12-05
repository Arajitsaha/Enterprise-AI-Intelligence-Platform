# AI Resume Studio module

## Python files (5)
- `pages/2_AI_Resume_Studio.py`: Streamlit UI page (auto appears as a page when project uses Streamlit multipage `pages/`).
- `src/resume_parser.py`: extract text from uploaded PDF.
- `src/resume_agent.py`: Ollama/proxy AI tailoring and cover letter generation.
- `src/resume_templates.py`: 8 design choices and metadata.
- `src/resume_pdf.py`: render resume JSON into PDF.

## Install dependencies
In your project's activated virtual environment:
`pip install pdfplumber reportlab`

Ensure your existing `OLLAMA_PROXY_URL`, `OLLAMA_PROXY_TOKEN` Streamlit Cloud secrets are configured. For local use, Ollama must be running and the model configured by `OLLAMA_MODEL` (default `qwen2.5:3b`) must be installed.

## Add files
Copy the `src` files into the existing project `src` directory, and copy the page into the existing `pages` directory. If there is no `pages` directory, create it at the project root.

The page uses a Streamlit multipage folder. It does not replace your existing `app.py`.

## Caveats
- Text-based PDFs supported; scanned PDFs need OCR (not included).
- The match score is a rough AI estimate, not a true ATS score.
- AI is prompted not to invent resume facts; review every generated resume before sending.
