import os

import httpx
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse

app = FastAPI(title="Secure Ollama Proxy")

PROXY_TOKEN = os.getenv("OLLAMA_PROXY_TOKEN")
OLLAMA_URL = "http://127.0.0.1:11434"


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/chat")
async def proxy_chat(
    payload: dict,
    authorization: str | None = Header(default=None),
):
    if not PROXY_TOKEN:
        raise HTTPException(
            status_code=500,
            detail="Proxy token is not configured.",
        )

    expected = f"Bearer {PROXY_TOKEN}"

    if authorization != expected:
        raise HTTPException(
            status_code=401,
            detail="Unauthorized",
        )

    try:
        async with httpx.AsyncClient(timeout=180.0) as client:
            response = await client.post(
                f"{OLLAMA_URL}/api/chat",
                json=payload,
            )

        return JSONResponse(
            status_code=response.status_code,
            content=response.json(),
        )

    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=502,
            detail="Could not connect to local Ollama.",
        ) from exc