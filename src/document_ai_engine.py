import os, httpx, streamlit as st
MODEL=os.getenv("OLLAMA_MODEL","qwen2.5:3b")
def _settings():
    url=os.getenv("OLLAMA_PROXY_URL"); token=(os.getenv("OLLAMA_PROXY_TOKEN") or "").strip() or None
    try:
        url=url or st.secrets.get("OLLAMA_PROXY_URL"); token=token or st.secrets.get("OLLAMA_PROXY_TOKEN")
    except Exception: pass
    return url,token
def generate_document_text(task_prompt, source_text="", examples=None):
    if not task_prompt.strip(): raise ValueError("Please enter a prompt.")
    examples=examples or []
    examples_text="\n\n".join(f"REFERENCE EXAMPLE {i+1}:\n{x[:7000]}" for i,x in enumerate(examples))
    system=("You are an enterprise document editing/generation assistant. Follow the prompt. "
            "Keep factual accuracy; do not invent dates, credentials, metrics, or facts. "
            "Use source material as facts and examples for style/structure only.")
    user=f"INSTRUCTIONS:\n{task_prompt}\n\nSOURCE DOCUMENT:\n{source_text or '[No source; create from prompt]'}\n\nSTYLE EXAMPLES:\n{examples_text}\n\nReturn the complete document."
    messages=[{"role":"system","content":system},{"role":"user","content":user}]
    url,token=_settings()
    if url and token:
        r=httpx.post(f"{url.rstrip('/')}/api/chat",headers={"Authorization":f"Bearer {token}","ngrok-skip-browser-warning": "true"},json={"model":MODEL,"messages":messages,"stream":False,"options":{"temperature":0.2,"num_predict":1200}},timeout=600.0)
        r.raise_for_status(); return r.json()["message"]["content"].strip()
    import ollama
    return ollama.chat(model=MODEL,messages=messages,options={"temperature":0.2,"num_predict":1200})["message"]["content"].strip()
