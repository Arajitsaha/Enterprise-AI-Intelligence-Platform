import hmac
import logging
import os

import httpx
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import Response

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("ollama_proxy")

app = FastAPI(title="Enterprise AI Intelligence Platform - Ollama Proxy", version="2.2.0")

OLLAMA_URL = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
PROXY_TOKEN = os.getenv("OLLAMA_PROXY_TOKEN", "").strip()
TIMEOUT = 1800.0


def verify_token(authorization: str | None):
    if not PROXY_TOKEN:
        logger.error("Authentication failed: proxy token is not configured.")
        raise HTTPException(status_code=503, detail="OLLAMA_PROXY_TOKEN is not configured.")
    expected = f"Bearer {PROXY_TOKEN}"
    if not authorization or not hmac.compare_digest(authorization.strip(), expected):
        logger.error("Authentication failed: invalid or missing token.")
        raise HTTPException(status_code=401, detail="Invalid or missing authentication token.")
    logger.info("Proxy authentication SUCCESS")


async def forward_request(method: str, endpoint: str, payload: dict | None = None):
    logger.info("Forwarding request: %s %s", method, endpoint)
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.request(method=method, url=f"{OLLAMA_URL}{endpoint}", json=payload)
            logger.info("Ollama response status: %s", response.status_code)
            return Response(content=response.content, status_code=response.status_code,
                            media_type=response.headers.get("content-type", "application/json"))
    except httpx.TimeoutException:
        logger.exception("Ollama request timed out")
        raise HTTPException(status_code=504, detail="Ollama request timed out.")
    except httpx.RequestError:
        logger.exception("Unable to connect to local Ollama.")
        raise HTTPException(status_code=502, detail="Unable to connect to local Ollama.")


@app.get("/")
def root():
    return {"application": "Enterprise AI Intelligence Platform", "service": "Ollama Proxy",
            "status": "running", "version": "2.2.0"}


@app.get("/health")
def health():
    return {"status": "ok", "proxy_token_configured": bool(PROXY_TOKEN)}


@app.get("/api/tags")
async def get_models(authorization: str | None = Header(default=None)):
    verify_token(authorization)
    return await forward_request("GET", "/api/tags")


@app.post("/api/chat")
async def chat(payload: dict, authorization: str | None = Header(default=None)):
    verify_token(authorization)
    return await forward_request("POST", "/api/chat", payload)


@app.post("/api/generate")
async def generate(payload: dict, authorization: str | None = Header(default=None)):
    verify_token(authorization)
    return await forward_request("POST", "/api/generate", payload)


@app.get("/api/version")
async def version(authorization: str | None = Header(default=None)):
    verify_token(authorization)
    return await forward_request("GET", "/api/version")