"""POST /generate-workflow and POST /adapt-workflow."""
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator
from huggingface_hub.errors import HfHubHTTPError, InferenceTimeoutError

from services.hf_errors import http_exception_for_hf
from services.hf_inference_service import adapt_workflow, generate_workflow

router = APIRouter(tags=["workflow"])


class WorkflowPhase(BaseModel):
    start_day: int
    end_day: int
    description: str


class GenerateWorkflowRequest(BaseModel):
    goal: str = Field(..., min_length=1)
    duration: int = Field(..., ge=1, le=3650)
    topics: list[str] | None = Field(default=None, description="Selected topics to strictly follow")

    @field_validator("duration", mode="before")
    @classmethod
    def coerce_duration(cls, v: Any) -> int:
        return int(v)


class AdaptWorkflowRequest(BaseModel):
    current_plan: list[dict[str, Any]]
    missed_day: int = Field(..., ge=1)
    completed_days: list[int] | None = Field(
        default=None,
        description="Days the user has marked as complete — enables carry-forward logic",
    )

    @field_validator("missed_day", mode="before")
    @classmethod
    def coerce_missed(cls, v: Any) -> int:
        return int(v)


@router.post("/generate-workflow", response_model=list[WorkflowPhase])
def post_generate_workflow(body: GenerateWorkflowRequest) -> list[dict[str, Any]]:
    try:
        tasks = generate_workflow(body.goal.strip(), body.duration, body.topics)
        return tasks
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    except (HfHubHTTPError, InferenceTimeoutError) as e:
        raise http_exception_for_hf(e) from e
    except Exception as e:
        raise HTTPException(
            status_code=502, detail=f"Workflow generation failed: {e!s}"
        ) from e


@router.post("/adapt-workflow", response_model=list[WorkflowPhase])
def post_adapt_workflow(body: AdaptWorkflowRequest) -> list[dict[str, Any]]:
    if not body.current_plan:
        raise HTTPException(status_code=400, detail="current_plan is empty")
    try:
        tasks = adapt_workflow(body.current_plan, body.missed_day, body.completed_days)
        return tasks
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    except (HfHubHTTPError, InferenceTimeoutError) as e:
        raise http_exception_for_hf(e) from e
    except Exception as e:
        raise HTTPException(
            status_code=502, detail=f"Workflow adaptation failed: {e!s}"
        ) from e
