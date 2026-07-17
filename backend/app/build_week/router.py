"""Build Week API — GPT-5.6 Dynamic Human Situation Swarm."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .gpt56_client import GPT56Config
from .models import DynamicHumanSituationResult, HumanContext, HumanFeedback
from .orchestrator import (
    adapt_dynamic_human_situation_swarm,
    run_dynamic_human_situation_swarm,
)

router = APIRouter(prefix="/build-week", tags=["OpenAI Build Week"])


class DynamicSwarmRequest(BaseModel):
    situation: str = Field(min_length=1, max_length=8000)
    available_resources: list[str] = Field(default_factory=list, max_length=20)
    locale: str = Field(default="en", min_length=2, max_length=12)
    human_context: HumanContext = Field(default_factory=HumanContext)


class AdaptHumanPlanRequest(BaseModel):
    previous_result: DynamicHumanSituationResult
    feedback: HumanFeedback
    locale: str = Field(default="en", min_length=2, max_length=12)


@router.get("/health")
def build_week_health() -> dict[str, Any]:
    config = GPT56Config.from_env()
    return {
        "status": "ok",
        "feature": "dynamic_human_situation_swarm",
        "category": "Apps for Your Life",
        "person_centered": True,
        "hardware_control_in_scope": False,
        "model_api_configured": config.configured,
        "provider": config.provider,
        "gpt_5_6_configured": (
            config.configured
            and config.provider == "openai"
            and config.model.lower() == "gpt-5.6"
        ),
        "model": config.model,
        "fallback_available": True,
        "endpoint": "POST /build-week/dynamic-swarm",
        "adaptation_endpoint": "POST /build-week/adapt",
        "human_agency_contract": True,
        "living_plan": True,
    }


@router.post("/dynamic-swarm", response_model=DynamicHumanSituationResult)
def dynamic_human_swarm(body: DynamicSwarmRequest) -> DynamicHumanSituationResult:
    try:
        return run_dynamic_human_situation_swarm(
            body.situation,
            available_resources=body.available_resources,
            locale=body.locale,
            human_context=body.human_context,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/adapt", response_model=DynamicHumanSituationResult)
def adapt_human_plan(body: AdaptHumanPlanRequest) -> DynamicHumanSituationResult:
    try:
        return adapt_dynamic_human_situation_swarm(
            body.previous_result,
            body.feedback,
            locale=body.locale,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
