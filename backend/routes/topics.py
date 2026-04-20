"""POST /extract-topics — decompose a goal into specific learning topics."""
from typing import Any

from fastapi import APIRouter, HTTPException
from huggingface_hub.errors import HfHubHTTPError, InferenceTimeoutError
from pydantic import BaseModel, Field

from services.hf_errors import http_exception_for_hf
from services.hf_inference_service import extract_topics

router = APIRouter(tags=["topics"])


class ExtractTopicsRequest(BaseModel):
    goal: str = Field(..., min_length=1, description="User's natural-language goal")
    domain: str = Field(default="general", description="Domain inferred from intent extraction")
    duration: int = Field(default=30, ge=1, le=3650, description="Plan duration in days")


class ExtractTopicsResponse(BaseModel):
    topics: list[str]


@router.post("/extract-topics", response_model=ExtractTopicsResponse)
def post_extract_topics(body: ExtractTopicsRequest) -> dict[str, Any]:
    try:
        topics = extract_topics(body.goal.strip(), body.domain.strip(), body.duration)
        return {"topics": topics}
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    except (HfHubHTTPError, InferenceTimeoutError) as e:
        raise http_exception_for_hf(e) from e
    except Exception as e:
        raise HTTPException(
            status_code=502, detail=f"Topic extraction failed: {e!s}"
        ) from e
