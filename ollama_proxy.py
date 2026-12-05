
import os
import hmac
import logging
import httpx

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import Response

# --------------------------------------------------
# LOGGING CONFIGURATION
# --------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)

logger = logging.getLogger("ollama_proxy")
logger.setLevel(logging.INFO)

# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="Enterprise AI Intelligence Platform - Ollama Proxy",
    version="2.1.0"
)

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

OLLAMA_URL = os.getenv(
    "OLLAMA_HOST",
    "http://127.0.0.1:11434"
).rstrip("/")

PROXY_TOKEN = os.getenv(
    "OLLAMA_PROXY_TOKEN",
    ""
)

TIMEOUT = 1800.0


# --------------------------------------------------
# AUTHENTICATION DIAGNOSTICS
# --------------------------------------------------

def verify_token(authorization: str | None):

    logger.info("========== PROXY AUTH DIAGNOSTICS ==========")

    logger.info(
        "Proxy token configured: %s",
        bool(PROXY_TOKEN)
    )

    logger.info(
        "Proxy token length: %d",
        len(PROXY_TOKEN)
    )

    logger.info(
        "Authorization header received: %s",
        bool(authorization)
    )

    logger.info(
        "Authorization uses Bearer format: %s",
        bool(
            authorization
            and authorization.startswith("Bearer ")
        )
    )

    if not PROXY_TOKEN:

        logger.error(
            "Authentication failed: proxy token is not configured."
        )

        raise HTTPException(
            status_code=503,
            detail="OLLAMA_PROXY_TOKEN is not configured."
        )

    expected = f"Bearer {PROXY_TOKEN}"

    if not authorization or not hmac.compare_digest(
        authorization,
        expected
    ):

        logger.error(
            "Authentication failed: invalid or missing token."
        )

        raise HTTPException(
            status_code=401,
            detail="Invalid or missing authentication token."
        )

    logger.info("Proxy authentication SUCCESS")


# --------------------------------------------------
# OLLAMA REQUEST FORWARDING
# --------------------------------------------------

async def forward_request(
    method: str,
    endpoint: str,
    payload: dict | None = None
):

    target_url = f"{OLLAMA_URL}{endpoint}"

    logger.info(
        "Forwarding request: %s %s",
        method,
        endpoint
    )

    try:

        async with httpx.AsyncClient(
            timeout=TIMEOUT
        ) as client:

            response = await client.request(
                method=method,
                url=target_url,
                json=payload
            )

            logger.info(
                "Ollama response status: %s",
                response.status_code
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

        logger.exception("Ollama request timed out")

        raise HTTPException(
            status_code=504,
            detail="Ollama request timed out."
        )

    except httpx.RequestError:

        logger.exception(
            "Unable to connect to local Ollama."
        )

        raise HTTPException(
            status_code=502,
            detail="Unable to connect to local Ollama."
        )


# --------------------------------------------------
# ROOT ENDPOINT
# --------------------------------------------------

@app.get("/")
def root():

    logger.info("Root endpoint accessed")

    return {
        "application": "Enterprise AI Intelligence Platform",
        "service": "Ollama Proxy",
        "status": "running",
        "version": "2.1.0"
    }


# --------------------------------------------------
# PUBLIC HEALTH ENDPOINT
# --------------------------------------------------

@app.get("/health")
def health():

    logger.info("Health endpoint accessed")

    return {
        "status": "ok",
        "proxy_token_configured": bool(PROXY_TOKEN)
    }


# --------------------------------------------------
# MODEL LIST ENDPOINT
# --------------------------------------------------

@app.get("/api/tags")
async def get_models(
    authorization: str | None = Header(default=None)
):

    logger.info("Received model-list request")

    verify_token(authorization)

    return await forward_request(
        "GET",
        "/api/tags"
    )


# --------------------------------------------------
# CHAT ENDPOINT
# --------------------------------------------------

@app.post("/api/chat")
async def chat(
    payload: dict,
    authorization: str | None = Header(default=None)
):

    logger.info("Received chat request")

    verify_token(authorization)

    return await forward_request(
        "POST",
        "/api/chat",
        payload
    )


# --------------------------------------------------
# GENERATE ENDPOINT
# --------------------------------------------------

@app.post("/api/generate")
async def generate(
    payload: dict,
    authorization: str | None = Header(default=None)
):

    logger.info("Received generate request")

    verify_token(authorization)

    return await forward_request(
        "POST",
        "/api/generate",
        payload
    )


# --------------------------------------------------
# VERSION ENDPOINT
# --------------------------------------------------

@app.get("/api/version")
async def version(
    authorization: str | None = Header(default=None)
):

    logger.info("Received Ollama version request")

    verify_token(authorization)

    return await forward_request(
        "GET",
        "/api/version"
    )
