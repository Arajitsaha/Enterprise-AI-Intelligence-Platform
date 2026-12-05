
import os
import hmac
import httpx

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import Response

app = FastAPI(
    title="Enterprise AI Intelligence Platform - Ollama Proxy",
    version="2.0.0"
)

OLLAMA_URL = os.getenv(
    "OLLAMA_HOST",
    "http://127.0.0.1:11434"
)

PROXY_TOKEN = os.getenv("OLLAMA_PROXY_TOKEN", "")

TIMEOUT = 1800.0


def verify_token(authorization: str | None):
    if not PROXY_TOKEN:
        raise HTTPException(
            status_code=503,
            detail="OLLAMA_PROXY_TOKEN is not configured."
        )

    expected = f"Bearer {PROXY_TOKEN}"

    if not authorization or not hmac.compare_digest(
        authorization, expected
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing authentication token."
        )


async def forward_request(
    method: str,
    endpoint: str,
    payload: dict | None = None
):
    try:
        async with httpx.AsyncClient(
            timeout=TIMEOUT
        ) as client:

            response = await client.request(
                method=method,
                url=f"{OLLAMA_URL}{endpoint}",
                json=payload
            )

            return Response(
                content=response.content,
                status_code=response.status_code,
                media_type=response.headers.get(
                    "content-type",
                    "application/json"
                )
            )

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="Ollama request timed out."
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=502,
            detail="Unable to connect to local Ollama."
        )


@app.get("/")
def root():
    return {
        "application": "Enterprise AI Intelligence Platform",
        "service": "Ollama Proxy",
        "status": "running"
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/tags")
async def get_models(
    authorization: str | None = Header(default=None)
):
    verify_token(authorization)

    return await forward_request(
        "GET",
        "/api/tags"
    )


@app.post("/api/chat")
async def chat(
    payload: dict,
    authorization: str | None = Header(default=None)
):
    verify_token(authorization)

    return await forward_request(
        "POST",
        "/api/chat",
        payload
    )


@app.post("/api/generate")
async def generate(
    payload: dict,
    authorization: str | None = Header(default=None)
):
    verify_token(authorization)

    return await forward_request(
        "POST",
        "/api/generate",
        payload
    )


@app.get("/api/version")
async def version(
    authorization: str | None = Header(default=None)
):
    verify_token(authorization)

    return await forward_request(
        "GET",
        "/api/version"
    )
