from src import llm

def generate_document_text(task_prompt, source_text="", examples=None):
    if not task_prompt.strip(): raise ValueError("Please enter a prompt.")
    examples=examples or []
    examples_text="\n\n".join(f"REFERENCE EXAMPLE {i+1}:\n{x[:7000]}" for i,x in enumerate(examples))
    system=("You are an enterprise document editing/generation assistant. Follow the prompt. "
            "Keep factual accuracy; do not invent dates, credentials, metrics, or facts. "
            "Use source material as facts and examples for style/structure only.")
    user=f"INSTRUCTIONS:\n{task_prompt}\n\nSOURCE DOCUMENT:\n{source_text or '[No source; create from prompt]'}\n\nSTYLE EXAMPLES:\n{examples_text}\n\nReturn the complete document."
    messages=[{"role":"system","content":system},{"role":"user","content":user}]
    return llm.chat(messages, temperature=0.2, max_tokens=1200).strip()
