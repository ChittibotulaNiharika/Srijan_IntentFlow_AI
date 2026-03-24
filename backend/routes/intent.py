"""POST /extract-intent — parse natural language goal into structured fields."""
from typing import Any

from fastapi import APIRouter, HTTPException
from huggingface_hub.errors import HfHubHTTPError, InferenceTimeoutError
from pydantic import BaseModel, Field

from services.hf_errors import http_exception_for_hf
from services.hf_inference_service import extract_intent

router = APIRouter(tags=["intent"])


class ExtractIntentRequest(BaseModel):
    goal: str = Field(..., min_length=1, description="User's natural language goal")


class ExtractIntentResponse(BaseModel):
    goal: str
    duration: int
    domain: str


@router.post("/extract-intent", response_model=ExtractIntentResponse)
def post_extract_intent(body: ExtractIntentRequest) -> dict[str, Any]:
    try:
        return extract_intent(body.goal.strip())
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    except (HfHubHTTPError, InferenceTimeoutError) as e:
        raise http_exception_for_hf(e) from e
    except Exception as e:
        raise HTTPException(
            status_code=502, detail=f"Intent extraction failed: {e!s}"
        ) from e
