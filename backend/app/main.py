import os
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

REPLICATE_API_TOKEN = os.getenv("REPLICATE_API_TOKEN")
REPLICATE_MODEL = os.getenv("REPLICATE_MODEL", "minimax/video-01")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

app = FastAPI(title="AI Video Generator API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=1000)
    aspect_ratio: Literal["16:9", "9:16", "1:1"] = "16:9"


class GenerateResponse(BaseModel):
    id: str


class JobResponse(BaseModel):
    id: str
    status: str
    video_url: str | None = None
    error: str | None = None


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=40)


class ChatResponse(BaseModel):
    reply: str


def replicate_headers() -> dict[str, str]:
    if not REPLICATE_API_TOKEN:
        raise HTTPException(
            status_code=503,
            detail="REPLICATE_API_TOKEN is not configured on the server.",
        )
    return {
        "Authorization": f"Bearer {REPLICATE_API_TOKEN}",
        "Content-Type": "application/json",
    }


def openai_headers() -> dict[str, str]:
    if not OPENAI_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="OPENAI_API_KEY is not configured on the server.",
        )
    return {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    if request.messages[-1].role != "user":
        raise HTTPException(status_code=422, detail="The last chat message must be from the user.")

    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers=openai_headers(),
            json={
                "model": OPENAI_MODEL,
                "messages": [message.model_dump() for message in request.messages],
                "max_tokens": 800,
            },
        )

    if response.status_code >= 400:
        raise HTTPException(
            status_code=502,
            detail=f"Chat provider error: {response.text[:500]}",
        )

    try:
        reply = response.json()["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError, ValueError) as error:
        raise HTTPException(
            status_code=502,
            detail="Chat provider returned an invalid response.",
        ) from error

    if not isinstance(reply, str) or not reply.strip():
        raise HTTPException(
            status_code=502,
            detail="Chat provider returned an empty response.",
        )
    return ChatResponse(reply=reply)


@app.post("/api/generate", response_model=GenerateResponse)
async def generate(request: GenerateRequest) -> GenerateResponse:
    model_url = f"https://api.replicate.com/v1/models/{REPLICATE_MODEL}/predictions"
    payload = {
        "input": {
            "prompt": request.prompt,
            "prompt_optimizer": True,
            "aspect_ratio": request.aspect_ratio,
        }
    }

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            model_url,
            headers=replicate_headers(),
            json=payload,
        )

    if response.status_code >= 400:
        raise HTTPException(
            status_code=502,
            detail=f"Video provider error: {response.text[:500]}",
        )

    return GenerateResponse(id=response.json()["id"])


@app.get("/api/jobs/{job_id}", response_model=JobResponse)
async def get_job(job_id: str) -> JobResponse:
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(
            f"https://api.replicate.com/v1/predictions/{job_id}",
            headers=replicate_headers(),
        )

    if response.status_code == 404:
        raise HTTPException(status_code=404, detail="Video job not found")
    if response.status_code >= 400:
        raise HTTPException(
            status_code=502,
            detail=f"Video provider error: {response.text[:500]}",
        )

    data = response.json()
    output = data.get("output")
    video_url = output if isinstance(output, str) else None
    if isinstance(output, list):
        video_url = next((item for item in output if isinstance(item, str)), None)

    return JobResponse(
        id=data["id"],
        status=data.get("status", "unknown"),
        video_url=video_url,
        error=data.get("error"),
    )
