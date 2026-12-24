from __future__ import annotations

import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .allocation import max_min_allocation
from .data import data_status, load_community_registry
from .requirements import estimate_domestic_requirement
from .retrieval import search_documents
from .rag import grounded_retrieval_answer
from pathlib import Path

app = FastAPI(title="WATERJUSTICE API", version="0.3")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in os.getenv("CORS_ORIGINS", "http://localhost").split(",") if origin.strip()],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class RequirementRequest(BaseModel):
    population: float = Field(gt=0)
    lpcd: float = Field(gt=0)


class AllocationRequest(BaseModel):
    names: list[str]
    requirements: list[float]
    supply_lpd: float = Field(ge=0)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    status = data_status()
    return {"status": "ready" if status["stations_exists"] and status["daily_exists"] else "degraded", "data": status}


@app.get("/api/v1/communities")
def communities():
    try:
        return load_community_registry().to_dict(orient="records")
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Community registry unavailable.") from exc


@app.post("/api/v1/requirements")
def requirement(request: RequirementRequest):
    return {"estimated_requirement_lpd": estimate_domestic_requirement(request.population, request.lpcd),
            "status": "estimated"}


@app.post("/api/v1/allocations")
def allocation(request: AllocationRequest):
    try:
        return max_min_allocation(request.names, request.requirements, request.supply_lpd)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/v1/evidence/search")
def evidence(query: str):
    if not query.strip():
        raise HTTPException(status_code=422, detail="Query is required.")
    folder = Path(__file__).resolve().parents[1] / "data" / "documents"
    return grounded_retrieval_answer(folder, query)
