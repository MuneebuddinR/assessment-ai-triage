from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.graph import run_pipeline
from app.schemas import AssessResponse, IntakeRequest

app = FastAPI(title="Assessment AI API", version="0.1.0")

# allow browser from vite
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/assess", response_model=AssessResponse)
def assess(body: IntakeRequest):
    # run the graph (orchestrator + agents 1-3)
    try:
        out = run_pipeline(body)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e

    profile = out.get("patient_profile") or {}
    evidence = out.get("evidence_packet") or {}
    rec = out.get("recommendation") or {}
    if not profile or not rec:
        raise HTTPException(status_code=500, detail="Incomplete pipeline output")

    # pass through any warnings from the graph
    meta = dict(out.get("orchestration_meta") or {})
    if out.get("errors"):
        meta["pipeline_errors"] = out["errors"]

    return AssessResponse(
        patient_profile=profile,
        evidence_packet=evidence,
        recommendation=rec,
        orchestration_meta=meta,
    )
