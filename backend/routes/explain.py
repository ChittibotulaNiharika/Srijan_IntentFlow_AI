"""POST /explain-phase — rich AI explanation for a specific workflow phase."""
from typing import Any

from fastapi import APIRouter, HTTPException
from huggingface_hub.errors import HfHubHTTPError, InferenceTimeoutError
from pydantic import BaseModel, Field

from services.hf_errors import http_exception_for_hf
from services.hf_inference_service import explain_phase

router = APIRouter(tags=["explain"])


class ExplainPhaseRequest(BaseModel):
    goal: str = Field(..., min_length=1, description="Overall learning goal")
    phase_description: str = Field(..., min_length=1, description="Content of the phase to explain")
    start_day: int = Field(..., ge=1, description="Phase start day")
    end_day: int = Field(..., ge=1, description="Phase end day")
    domain: str = Field(default="general", description="Learning domain")


class ExplainPhaseResponse(BaseModel):
    explanation: str


@router.post("/explain-phase", response_model=ExplainPhaseResponse)
def post_explain_phase(body: ExplainPhaseRequest) -> dict[str, Any]:
    try:
        explanation = explain_phase(
            body.goal.strip(),
            body.phase_description.strip(),
            body.start_day,
            body.end_day,
            body.domain.strip(),
        )
        return {"explanation": explanation}
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    except (HfHubHTTPError, InferenceTimeoutError) as e:
        raise http_exception_for_hf(e) from e
    except Exception as e:
        raise HTTPException(
            status_code=502, detail=f"Phase explanation failed: {e!s}"
        ) from e
