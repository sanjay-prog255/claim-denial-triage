from fastapi import FastAPI, HTTPException

from app.agent.graph import triage_claim
from app.schemas import TriageRequest, TriageResult


app = FastAPI(
    title="Claim Denial Triage Agent",
    description=(
        "AI-assisted healthcare claim denial triage "
        "using payer policies and deterministic business rules."
    ),
    version="1.0.0"
)


@app.get("/")
def root():

    return {
        "service": "Claim Denial Triage Agent",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
def health_check():

    return {
        "status": "healthy"
    }


@app.post("/triage", response_model=TriageResult)
def triage(request: TriageRequest):

    line_id = request.line_id.strip()

    if not line_id:

        raise HTTPException(
            status_code=422,
            detail="Line ID cannot be empty"
        )

    try:

        return triage_claim(line_id)

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Unable to complete claim triage."
        ) from None


    