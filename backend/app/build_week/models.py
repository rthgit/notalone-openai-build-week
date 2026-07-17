"""Typed artifacts for the Build Week Dynamic Human Situation Swarm."""

from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class Urgency(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class HumanCapacity(str, Enum):
    very_low = "very_low"
    limited = "limited"
    steady = "steady"


class SupportMode(str, Enum):
    one_step_at_a_time = "one_step_at_a_time"
    guided_plan = "guided_plan"
    full_overview = "full_overview"


class AutonomyLevel(str, Enum):
    guide_only = "guide_only"
    prepare_with_approval = "prepare_with_approval"


class HumanContext(BaseModel):
    preferred_name: str = Field(default="", max_length=80)
    current_capacity: HumanCapacity = HumanCapacity.limited
    support_mode: SupportMode = SupportMode.one_step_at_a_time
    autonomy: AutonomyLevel = AutonomyLevel.guide_only
    communication_preferences: list[str] = Field(default_factory=list, max_length=10)
    accessibility_needs: list[str] = Field(default_factory=list, max_length=10)
    privacy_boundaries: list[str] = Field(default_factory=list, max_length=20)
    trusted_support: list[str] = Field(default_factory=list, max_length=10)
    personal_priorities: list[str] = Field(default_factory=list, max_length=10)


class RiskItem(BaseModel):
    category: str
    description: str
    severity: Urgency = Urgency.medium
    requires_professional: bool = False


class SituationModel(BaseModel):
    situation_id: str
    summary: str
    goals: list[str] = Field(default_factory=list)
    urgency: Urgency = Urgency.medium
    risks: list[RiskItem] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    available_resources: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    known_facts: list[str] = Field(default_factory=list)
    user_claims: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    domains: list[str] = Field(default_factory=list)
    professional_escalation: list[str] = Field(default_factory=list)


class SubagentSpec(BaseModel):
    subagent_id: str
    name: str
    objective: str
    evidence_required: list[str] = Field(default_factory=list)


class DynamicAgentSpec(BaseModel):
    agent_id: str
    name: str
    role: str
    objective: str
    system_instruction: str
    inputs: list[str] = Field(default_factory=list)
    depends_on: list[str] = Field(default_factory=list)
    subagents: list[SubagentSpec] = Field(default_factory=list)
    evidence_required: list[str] = Field(default_factory=list)
    stop_conditions: list[str] = Field(default_factory=list)
    professional_boundary: str = ""
    priority: int = Field(1, ge=1, le=10)


class DynamicSwarmPlan(BaseModel):
    plan_id: str
    rationale: str
    agents: list[DynamicAgentSpec] = Field(default_factory=list)
    execution_order: list[list[str]] = Field(default_factory=list)
    max_parallel: int = Field(3, ge=1, le=8)
    human_approval_points: list[str] = Field(default_factory=list)


class AgentFinding(BaseModel):
    agent_id: str
    status: Literal["completed", "blocked", "failed"] = "completed"
    summary: str
    facts: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    evidence_gaps: list[str] = Field(default_factory=list)
    escalations: list[str] = Field(default_factory=list)


class AgentExecutionEvent(BaseModel):
    execution_id: str
    agent_id: str
    parent_agent_id: str | None = None
    kind: Literal["agent", "subagent"]
    wave: int = Field(ge=0)
    attempts: int = Field(ge=0)
    status: Literal["completed", "blocked", "failed"]
    mode: Literal[
        "openai_gpt_5_6",
        "groq",
        "openai_compatible",
        "deterministic_fallback",
    ]
    duration_ms: float = Field(ge=0)
    error_code: str | None = None


class Contradiction(BaseModel):
    topic: str
    positions: list[str] = Field(default_factory=list)
    resolution: str = ""
    unresolved: bool = False


class EvidenceClaim(BaseModel):
    statement: str
    classification: Literal[
        "fact", "user_claim", "assumption", "recommendation"
    ]
    verification_status: Literal["verified", "unverified", "contradicted"]
    source_agent_ids: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)


class CriticReport(BaseModel):
    passed: bool = False
    contradictions: list[Contradiction] = Field(default_factory=list)
    verified_facts: list[str] = Field(default_factory=list)
    user_claims: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    unresolved_uncertainty: list[str] = Field(default_factory=list)
    professional_escalation: list[str] = Field(default_factory=list)
    safety_notes: list[str] = Field(default_factory=list)
    claim_ledger: list[EvidenceClaim] = Field(default_factory=list)


class ActionLane(str, Enum):
    do_now = "do_now"
    do_next = "do_next"
    prepare = "prepare"
    avoid = "avoid"
    escalate = "escalate"


class ActionBoardItem(BaseModel):
    item_id: str
    lane: ActionLane
    title: str
    instruction: str
    rationale: str = ""
    requires_human_approval: bool = False
    requires_professional: bool = False
    source_agent_ids: list[str] = Field(default_factory=list)
    estimated_effort: Literal[
        "under_2_min", "under_10_min", "more_than_10_min"
    ] = "under_10_min"
    why_it_fits_person: str = ""
    consent_prompt: str = ""
    alternative_if_blocked: str = ""


class ImmediateActionBoard(BaseModel):
    items: list[ActionBoardItem] = Field(default_factory=list)


class HumanAgencyContract(BaseModel):
    person_first_summary: str
    what_matters_now: list[str] = Field(default_factory=list)
    current_capacity: HumanCapacity
    support_mode: SupportMode
    autonomy: AutonomyLevel
    respected_boundaries: list[str] = Field(default_factory=list)
    support_circle: list[str] = Field(default_factory=list)
    commitments: list[str] = Field(default_factory=list)
    excluded_actions: list[str] = Field(default_factory=list)


class NextKindestStep(BaseModel):
    action_id: str
    title: str
    instruction: str
    why_this_fits: str
    estimated_effort: Literal["under_2_min", "under_10_min", "more_than_10_min"]
    requires_human_approval: bool = False
    can_pause: bool = True
    alternative_if_blocked: str = ""


class PlanRevision(BaseModel):
    revision: int = Field(1, ge=1)
    trigger: Literal["initial", "human_feedback"] = "initial"
    acknowledged_feedback: list[str] = Field(default_factory=list)
    respected_boundaries: list[str] = Field(default_factory=list)
    changed_items: list[str] = Field(default_factory=list)
    generated_at: str


class HumanFeedback(BaseModel):
    response: Literal[
        "continue", "completed", "blocked", "too_much", "decline", "change"
    ]
    message: str = Field(default="", max_length=2000)
    blocked_action_ids: list[str] = Field(default_factory=list, max_length=20)
    new_boundaries: list[str] = Field(default_factory=list, max_length=20)
    current_capacity: HumanCapacity | None = None
    available_resources: list[str] = Field(default_factory=list, max_length=20)


class BuildWeekTrace(BaseModel):
    feature: str = "dynamic_human_situation_swarm"
    architect_model: str
    provider: Literal["openai", "groq", "openai_compatible"]
    execution_mode: Literal[
        "openai_gpt_5_6",
        "groq",
        "openai_compatible",
        "hybrid_fallback",
        "deterministic_fallback",
    ]
    stages: list[dict[str, Any]] = Field(default_factory=list)
    model_call_count: int = Field(0, ge=0)
    fallback_count: int = Field(0, ge=0)
    inherited_baseline_used: list[str] = Field(default_factory=list)
    generated_at: str


class DynamicHumanSituationResult(BaseModel):
    human_context: HumanContext
    agency_contract: HumanAgencyContract
    situation_model: SituationModel
    swarm_plan: DynamicSwarmPlan
    findings: list[AgentFinding]
    execution_events: list[AgentExecutionEvent] = Field(default_factory=list)
    critic: CriticReport
    action_board: list[ActionBoardItem]
    next_kindest_step: NextKindestStep
    revision: PlanRevision
    trace: BuildWeekTrace
