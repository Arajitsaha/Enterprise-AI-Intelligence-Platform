import json
import os
import re
import httpx
import streamlit as st

MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")

def _proxy_config():
    url = os.getenv("OLLAMA_PROXY_URL")
    token = (os.getenv("OLLAMA_PROXY_TOKEN") or "").strip() or None
    try:
        url = url or st.secrets.get("OLLAMA_PROXY_URL")
        token = token or st.secrets.get("OLLAMA_PROXY_TOKEN")
    except Exception:
        pass
    return url, token

def _call_model(messages):
    proxy_url, proxy_token = _proxy_config()

    if proxy_url and proxy_token:
        response = httpx.post(
            f"{proxy_url.rstrip('/')}/api/chat",
            headers={"Authorization": f"Bearer {proxy_token}", "ngrok-skip-browser-warning": "true"},
            json={
                "model": MODEL,
                "messages": messages,
                "stream": False,
                "options": {"temperature": 0.2},
            },
            timeout=180.0,
        )
        response.raise_for_status()
        return response.json()["message"]["content"]

    # Local development fallback
    import ollama
    result = ollama.chat(
        model=MODEL,
        messages=messages,
        options={"temperature": 0.2},
    )
    return result["message"]["content"]

def _extract_json(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.I)
    text = re.sub(r"\s*```$", "", text)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("AI response did not contain valid JSON. Please try again.")
    return json.loads(text[start:end + 1])

def tailor_resume(resume_text: str, job_description: str) -> dict:
    if not resume_text.strip():
        raise ValueError("Resume text is empty.")
    if not job_description.strip():
        raise ValueError("Please provide the target job description.")

    system_prompt = """
You are a careful professional resume editor. Return ONLY valid JSON, no markdown.
Use ONLY facts present in the source resume. Never invent employers, dates, degrees,
certifications, metrics, skills, or achievements. You may improve grammar and wording,
reorder sections, and tailor phrasing to the job description without changing facts.
If a field is not supported by the source, omit it or use an empty string.
JSON structure:
{
  "name": "",
  "contact": "",
  "professional_summary": "",
  "skills": ["..."],
  "experience": [
    {"role": "", "company": "", "dates": "", "bullets": ["..."]}
  ],
  "education": [
    {"degree": "", "institution": "", "dates": "", "details": ""}
  ],
  "projects": [
    {"name": "", "details": ["..."]}
  ],
  "certifications": ["..."],
  "additional_sections": [{"heading": "", "items": ["..."]}],
  "job_match_estimate": 0,
  "matched_skills": ["..."],
  "skills_to_develop": ["..."]
}
job_match_estimate must be a rough 0-100 estimate, not a guarantee. Only list matched
skills if the resume supports them. skills_to_develop must not imply the candidate has
those skills; present them as gaps from the job requirements.
"""
    user_prompt = f"""
TARGET JOB DESCRIPTION:
{job_description}

SOURCE RESUME (treat as factual source only):
{resume_text}

Tailor the resume to this job. Keep details truthful and concise. Return JSON only.
"""
    raw = _call_model([
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ])
    return _extract_json(raw)

def generate_cover_letter(resume_text: str, job_description: str) -> str:
    prompt = f"""
Write a concise, professional job-specific cover letter using ONLY facts from the
resume. Do not fabricate experience or claims. If contact or company details are
missing, do not invent them.

JOB DESCRIPTION:
{job_description}

RESUME:
{resume_text}
"""
    return _call_model([
        {"role": "system", "content": "You write truthful professional cover letters."},
        {"role": "user", "content": prompt},
    ])
