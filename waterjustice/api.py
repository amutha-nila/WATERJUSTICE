from __future__ import annotations

import os
import math
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .allocation import max_min_allocation
from .data import data_status, load_community_registry
from .requirements import estimate_domestic_requirement
from .retrieval import search_documents
from .rag import llm_grounded_answer
from pathlib import Path
from .nwdp_telemetry import freshness, ingest, observations
from .imd import status as imd_status, observations as imd_observations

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
    if not math.isfinite(request.population) or not math.isfinite(request.lpcd):
        raise HTTPException(status_code=422, detail="Population and LPCD must be finite.")
    return {"estimated_requirement_lpd": estimate_domestic_requirement(request.population, request.lpcd),
            "status": "estimated"}


@app.post("/api/v1/allocations")
def allocation(request: AllocationRequest):
    if not request.names:
        raise HTTPException(status_code=422, detail="At least one community is required.")
    if any(not isinstance(name, str) or not name.strip() for name in request.names):
        raise HTTPException(status_code=422, detail="Community names must be non-empty strings.")
    if len(request.names) != len(request.requirements):
        raise HTTPException(status_code=422, detail="Names and requirements must have equal length.")
    if any(not math.isfinite(requirement) or requirement < 0 for requirement in request.requirements):
        raise HTTPException(status_code=422, detail="Requirements must be finite and non-negative.")
    if not math.isfinite(request.supply_lpd):
        raise HTTPException(status_code=422, detail="Supply must be finite.")
    try:
        return max_min_allocation(request.names, request.requirements, request.supply_lpd)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/v1/evidence/search")
def evidence(query: str):
    if not query.strip():
        raise HTTPException(status_code=422, detail="Query is required.")
    folder = Path(__file__).resolve().parents[1] / "data" / "documents"
    return llm_grounded_answer(folder, query)


@app.get("/api/v1/nwdp/telemetry/freshness")
def nwdp_freshness():
    return freshness()


@app.get("/api/v1/nwdp/telemetry/observations")
def nwdp_observations(station: str | None = None, limit: int = 100):
    if limit < 1 or limit > 1000:
        raise HTTPException(status_code=422, detail="limit must be from 1 to 1000.")
    return observations(station=station, limit=limit)


@app.post("/api/v1/nwdp/telemetry/ingest")
def nwdp_ingest():
    try:
        return ingest()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"NWDP ingestion failed: {exc}") from exc


@app.get("/api/v1/imd/status")
def imd_source_status():
    return imd_status()


@app.get("/api/v1/imd/observations")
def imd_source_observations(limit: int = 100):
    if limit < 1 or limit > 1000:
        raise HTTPException(status_code=422, detail="limit must be from 1 to 1000.")
    return imd_observations(limit=limit)
