import os
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

REPLICATE_API_TOKEN = os.getenv("REPLICATE_API_TOKEN")
REPLICATE_MODEL = os.getenv("REPLICATE_MODEL", "minimax/video-01")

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


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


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
