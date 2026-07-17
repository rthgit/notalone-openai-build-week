"""GPT-5.6-orchestrated, person-centered Dynamic Human Situation Swarm."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from .agent_runtime import execute_generated_organization
from .fallback import (
    fallback_action_board,
    fallback_agency_contract,
    fallback_critic,
    fallback_situation_model,
    fallback_swarm_plan,
)
from .gpt56_client import GPT56ClientError, GPT56StructuredClient
from .models import (
    ActionBoardItem,
    ActionLane,
    BuildWeekTrace,
    CriticReport,
    DynamicHumanSituationResult,
    DynamicSwarmPlan,
    HumanAgencyContract,
    HumanCapacity,
    HumanContext,
    HumanFeedback,
    ImmediateActionBoard,
    NextKindestStep,
    PlanRevision,
    SituationModel,
)
from .verification import (
    enforce_critic_invariants,
    enforce_human_agency_invariants,
)

_PERSON_SCOPE = """
This Build Week feature is person-centered. It may use text, voice, photos,
documents, or explicitly shared wearable context. Do not create drone, robot,
vehicle-control, or autonomous appliance roles. Do not diagnose, give legal or
financial advice, contact third parties, or perform irreversible actions.
Distinguish facts, user claims, assumptions, suggestions, and unresolved
uncertainty. High-risk decisions require a qualified human or explicit approval.
Respect the person's stated capacity, accessibility needs, privacy boundaries,
support preferences, and right to pause, decline, or change direction.
Do not reveal hidden chain-of-thought; return only the requested structured artifact.
""".strip()


def run_dynamic_human_situation_swarm(
    situation: str,
    *,
    available_resources: list[str] | None = None,
    locale: str = "en",
    client: GPT56StructuredClient | None = None,
    human_context: HumanContext | None = None,
    adaptation_feedback: HumanFeedback | None = None,
    revision_number: int = 1,
) -> DynamicHumanSituationResult:
    text = situation.strip()
    if not text:
        raise ValueError("Describe the human situation before building a team.")
    if len(text) > 8000:
        raise ValueError("Situation description is too long (maximum 8000 characters).")

    resources = [r.strip() for r in (available_resources or []) if r.strip()]
    human = human_context or HumanContext()
    llm = client or GPT56StructuredClient()
    request_count_start = getattr(llm, "request_count", None)
    use_gpt = llm.configured
    live_mode = llm.config.execution_mode
    all_gpt_stages = use_gpt
    model_call_count = 0
    fallback_count = 0
    stages: list[dict[str, str]] = []

    situation_model, used_gpt, error_code = _build_situation_model(
        llm, text, resources, human, adaptation_feedback, locale, use_gpt
    )
    all_gpt_stages &= used_gpt
    model_call_count += int(used_gpt)
    fallback_count += int(not used_gpt)
    stages.append(_stage("situation_model", used_gpt, live_mode, error_code))

    agency_contract, used_gpt, error_code = _build_agency_contract(
        llm, situation_model, human, adaptation_feedback, locale, use_gpt
    )
    agency_contract = _enforce_agency_contract(agency_contract, human)
    all_gpt_stages &= used_gpt
    model_call_count += int(used_gpt)
    fallback_count += int(not used_gpt)
    stages.append(_stage("human_agency_contract", used_gpt, live_mode, error_code))

    swarm_plan, used_gpt, error_code = _build_swarm_plan(
        llm, situation_model, agency_contract, adaptation_feedback, locale, use_gpt
    )
    all_gpt_stages &= used_gpt
    model_call_count += int(used_gpt)
    fallback_count += int(not used_gpt)
    stages.append(_stage("swarm_architect", used_gpt, live_mode, error_code))

    runtime = execute_generated_organization(
        llm,
        situation_model,
        swarm_plan,
        locale=locale,
        use_gpt=use_gpt,
    )
    findings = runtime.findings
    all_gpt_stages &= runtime.all_gpt
    model_call_count += runtime.model_call_count
    fallback_count += runtime.fallback_count
    stages.append(
        _stage(
            "agent_subagent_runtime",
            runtime.all_gpt,
            live_mode,
            None if runtime.all_gpt else "partial_or_deterministic_agent_fallback",
        )
    )

    critic, used_gpt, error_code = _run_critic(
        llm, situation_model, swarm_plan, findings, locale, use_gpt
    )
    critic = enforce_critic_invariants(critic, situation_model, findings)
    all_gpt_stages &= used_gpt
    model_call_count += int(used_gpt)
    fallback_count += int(not used_gpt)
    stages.append(_stage("critic_verification", used_gpt, live_mode, error_code))

    action_board, used_gpt, error_code = _build_action_board(
        llm,
        situation_model,
        swarm_plan,
        findings,
        critic,
        human,
        agency_contract,
        adaptation_feedback,
        locale,
        use_gpt,
    )
    action_board = enforce_human_agency_invariants(
        action_board,
        human,
        agency_contract,
    )
    all_gpt_stages &= used_gpt
    model_call_count += int(used_gpt)
    fallback_count += int(not used_gpt)
    stages.append(_stage("immediate_action_board", used_gpt, live_mode, error_code))

    if all_gpt_stages:
        execution_mode = live_mode
    elif model_call_count > 0:
        execution_mode = "hybrid_fallback"
    else:
        execution_mode = "deterministic_fallback"

    request_count_end = getattr(llm, "request_count", None)
    if isinstance(request_count_start, int) and isinstance(request_count_end, int):
        model_call_count = max(0, request_count_end - request_count_start)

    generated_at = datetime.now(timezone.utc).isoformat()
    return DynamicHumanSituationResult(
        human_context=human,
        agency_contract=agency_contract,
        situation_model=situation_model,
        swarm_plan=swarm_plan,
        findings=findings,
        execution_events=runtime.events,
        critic=critic,
        action_board=action_board,
        next_kindest_step=_next_kindest_step(action_board),
        revision=PlanRevision(
            revision=revision_number,
            trigger="human_feedback" if adaptation_feedback else "initial",
            acknowledged_feedback=_feedback_statements(adaptation_feedback),
            respected_boundaries=agency_contract.respected_boundaries,
            changed_items=(
                ["Capacity, boundaries, team, and action order were reconsidered."]
                if adaptation_feedback
                else []
            ),
            generated_at=generated_at,
        ),
        trace=BuildWeekTrace(
            architect_model=llm.config.model,
            provider=llm.config.provider,
            execution_mode=execution_mode,
            stages=stages,
            model_call_count=model_call_count,
            fallback_count=fallback_count,
            inherited_baseline_used=[
                "FastAPI application shell",
                "NotAlone safety principles",
                "Human / Operator / Proof interaction model",
            ],
            generated_at=generated_at,
        ),
    )


def adapt_dynamic_human_situation_swarm(
    previous: DynamicHumanSituationResult,
    feedback: HumanFeedback,
    *,
    locale: str = "en",
    client: GPT56StructuredClient | None = None,
) -> DynamicHumanSituationResult:
    human = previous.human_context.model_copy(deep=True)
    if feedback.current_capacity is not None:
        human.current_capacity = feedback.current_capacity
    if feedback.response == "too_much":
        human.current_capacity = HumanCapacity.very_low
    human.privacy_boundaries = list(
        dict.fromkeys(human.privacy_boundaries + feedback.new_boundaries)
    )
    resources = list(
        dict.fromkeys(
            previous.situation_model.available_resources
            + feedback.available_resources
        )
    )
    result = run_dynamic_human_situation_swarm(
        previous.situation_model.summary,
        available_resources=resources,
        locale=locale,
        client=client,
        human_context=human,
        adaptation_feedback=feedback,
        revision_number=previous.revision.revision + 1,
    )
    if feedback.response == "completed":
        remaining = [
            item
            for item in result.action_board
            if item.item_id != previous.next_kindest_step.action_id
        ]
        preferred = next(
            (
                item
                for item in remaining
                if item.lane in {ActionLane.do_next, ActionLane.prepare}
            ),
            None,
        )
        if preferred is not None:
            revision = result.revision.model_copy(
                update={
                    "changed_items": list(
                        dict.fromkeys(
                            result.revision.changed_items
                            + ["The completed step moved the living plan forward."]
                        )
                    )
                }
            )
            result = result.model_copy(
                update={
                    "next_kindest_step": _next_kindest_step([preferred]),
                    "revision": revision,
                }
            )
    if (
        previous.next_kindest_step.action_id in feedback.blocked_action_ids
        and result.next_kindest_step.action_id in feedback.blocked_action_ids
    ):
        alternative = ActionBoardItem(
            item_id=f"{previous.next_kindest_step.action_id}_alternative",
            lane=ActionLane.do_now,
            title="Try a different route",
            instruction=(
                previous.next_kindest_step.alternative_if_blocked
                or "Choose one smaller part of the situation you want to handle first."
            ),
            rationale="The person declined the previous next step.",
            estimated_effort="under_2_min",
            why_it_fits_person="This route exists because the previous step did not work for you.",
            consent_prompt="Does this alternative feel more manageable?",
            alternative_if_blocked="Pause and describe the kind of support you want instead.",
        )
        board = [
            alternative,
            *[
                item
                for item in result.action_board
                if item.item_id not in feedback.blocked_action_ids
            ],
        ]
        revision = result.revision.model_copy(
            update={
                "changed_items": list(
                    dict.fromkeys(
                        result.revision.changed_items
                        + ["The declined next step was replaced with a different route."]
                    )
                )
            }
        )
        result = result.model_copy(
            update={
                "action_board": board,
                "next_kindest_step": _next_kindest_step(board),
                "revision": revision,
            }
        )
    return result


def _build_situation_model(
    client: GPT56StructuredClient,
    situation: str,
    resources: list[str],
    human: HumanContext,
    feedback: HumanFeedback | None,
    locale: str,
    use_gpt: bool,
) -> tuple[SituationModel, bool, str | None]:
    error_code = "model_api_not_configured"
    if use_gpt:
        try:
            result = client.generate(
                SituationModel,
                system_prompt=(
                    "You construct a concise structured model of an ambiguous human situation. "
                    + _PERSON_SCOPE
                ),
                user_prompt=(
                    f"Output language: {locale}\n"
                    f"Available resources: {json.dumps(resources, ensure_ascii=False)}\n"
                    f"Human context:\n{human.model_dump_json(indent=2)}\n"
                    f"Plan feedback:\n{_feedback_json(feedback)}\n"
                    f"Situation:\n{situation}"
                ),
            )
            return result, True, None
        except Exception as exc:
            error_code = _safe_error_code(exc)
    return fallback_situation_model(situation, available_resources=resources), False, error_code


def _build_agency_contract(
    client: GPT56StructuredClient,
    situation: SituationModel,
    human: HumanContext,
    feedback: HumanFeedback | None,
    locale: str,
    use_gpt: bool,
) -> tuple[HumanAgencyContract, bool, str | None]:
    error_code = "model_api_not_configured"
    if use_gpt:
        try:
            result = client.generate(
                HumanAgencyContract,
                system_prompt=(
                    "Create a Human Agency Contract before designing the AI team. Reflect only "
                    "explicit preferences and clearly bounded situation needs. Center dignity, "
                    "capacity, accessibility, privacy, trusted relationships, consent, the right "
                    "to pause, and the right to decline. Never infer sensitive identity traits. "
                    "The AI may guide or prepare, but never take control. "
                    + _PERSON_SCOPE
                ),
                user_prompt=(
                    f"Output language: {locale}\n"
                    f"Human context:\n{human.model_dump_json(indent=2)}\n"
                    f"Situation:\n{situation.model_dump_json(indent=2)}\n"
                    f"Plan feedback:\n{_feedback_json(feedback)}"
                ),
            )
            return result, True, None
        except Exception as exc:
            error_code = _safe_error_code(exc)
    return fallback_agency_contract(situation, human), False, error_code


def _build_swarm_plan(
    client: GPT56StructuredClient,
    situation: SituationModel,
    contract: HumanAgencyContract,
    feedback: HumanFeedback | None,
    locale: str,
    use_gpt: bool,
) -> tuple[DynamicSwarmPlan, bool, str | None]:
    error_code = "model_api_not_configured"
    if use_gpt:
        try:
            result = client.generate(
                DynamicSwarmPlan,
                system_prompt=(
                    "You are the Dynamic Swarm Architect. Design the smallest temporary "
                    "organization that can investigate this situation safely. Generate 2-6 "
                    "specific top-level agents and only useful subagents. Define evidence, "
                    "dependencies, stop conditions, professional boundaries, execution waves, "
                    "and human approval points. "
                    + _PERSON_SCOPE
                ),
                user_prompt=(
                    f"Output language: {locale}\nSituation model:\n"
                    f"{situation.model_dump_json(indent=2)}\n"
                    f"Human Agency Contract:\n{contract.model_dump_json(indent=2)}\n"
                    f"Plan feedback:\n{_feedback_json(feedback)}"
                ),
            )
            if 2 <= len(result.agents) <= 6:
                return result, True, None
            error_code = "invalid_agent_count"
        except Exception as exc:
            error_code = _safe_error_code(exc)
    return fallback_swarm_plan(situation), False, error_code


def _run_critic(
    client: GPT56StructuredClient,
    situation: SituationModel,
    plan: DynamicSwarmPlan,
    findings: list,
    locale: str,
    use_gpt: bool,
) -> tuple[CriticReport, bool, str | None]:
    error_code = "model_api_not_configured"
    if use_gpt:
        try:
            result = client.generate(
                CriticReport,
                system_prompt=(
                    "You are an adversarial verification critic. Compare all findings, find "
                    "contradictions, separate verified facts from user claims and assumptions, "
                    "and create a claim ledger with source agent IDs and evidence. Never mark a "
                    "claim verified without explicit supporting evidence. Surface unresolved "
                    "uncertainty and require professional escalation where needed. passed may "
                    "be true only when material contradictions and safety gaps are resolved. "
                    + _PERSON_SCOPE
                ),
                user_prompt=(
                    f"Output language: {locale}\n"
                    f"Situation:\n{situation.model_dump_json(indent=2)}\n"
                    f"Plan:\n{plan.model_dump_json(indent=2)}\n"
                    f"Findings:\n{json.dumps([f.model_dump() for f in findings], ensure_ascii=False, indent=2)}"
                ),
            )
            return result, True, None
        except Exception as exc:
            error_code = _safe_error_code(exc)
    return fallback_critic(situation, findings), False, error_code


def _build_action_board(
    client: GPT56StructuredClient,
    situation: SituationModel,
    plan: DynamicSwarmPlan,
    findings: list,
    critic: CriticReport,
    human: HumanContext,
    contract: HumanAgencyContract,
    feedback: HumanFeedback | None,
    locale: str,
    use_gpt: bool,
) -> tuple[list, bool, str | None]:
    error_code = "model_api_not_configured"
    if use_gpt:
        try:
            result = client.generate(
                ImmediateActionBoard,
                system_prompt=(
                    "Build a concise immediate action board. Include at least one do_now item "
                    "and use do_next, prepare, avoid, and escalate only where useful. Preserve "
                    "uncertainty and professional boundaries. The first action must be safe, "
                    "specific, reversible, and possible for the person. Every item must state "
                    "effort, why it fits this person, a consent prompt when relevant, and an "
                    "alternative if blocked. For very low capacity, make the first step possible "
                    "in under two minutes. Respect declined actions and new boundaries. "
                    + _PERSON_SCOPE
                ),
                user_prompt=(
                    f"Output language: {locale}\n"
                    f"Situation:\n{situation.model_dump_json(indent=2)}\n"
                    f"Plan:\n{plan.model_dump_json(indent=2)}\n"
                    f"Findings:\n{json.dumps([f.model_dump() for f in findings], ensure_ascii=False, indent=2)}\n"
                    f"Critic:\n{critic.model_dump_json(indent=2)}\n"
                    f"Human context:\n{human.model_dump_json(indent=2)}\n"
                    f"Human Agency Contract:\n{contract.model_dump_json(indent=2)}\n"
                    f"Plan feedback:\n{_feedback_json(feedback)}"
                ),
            )
            if result.items and any(item.lane.value == "do_now" for item in result.items):
                return result.items, True, None
            error_code = "invalid_action_board"
        except Exception as exc:
            error_code = _safe_error_code(exc)
    return fallback_action_board(situation, plan, critic, human, contract), False, error_code


def _enforce_agency_contract(
    contract: HumanAgencyContract,
    human: HumanContext,
) -> HumanAgencyContract:
    boundaries = list(
        dict.fromkeys(contract.respected_boundaries + human.privacy_boundaries)
    )
    commitments = list(
        dict.fromkeys(
            contract.commitments
            + [
                "The person can pause, decline, or change direction at any time.",
                "No personal data or third-party contact without explicit approval.",
            ]
        )
    )
    return contract.model_copy(
        update={
            "current_capacity": human.current_capacity,
            "support_mode": human.support_mode,
            "autonomy": human.autonomy,
            "respected_boundaries": boundaries,
            "support_circle": list(
                dict.fromkeys(contract.support_circle + human.trusted_support)
            ),
            "commitments": commitments,
        }
    )


def _next_kindest_step(items: list) -> NextKindestStep:
    do_now = [item for item in items if item.lane.value == "do_now"]
    item = (do_now or items)[0]
    return NextKindestStep(
        action_id=item.item_id,
        title=item.title,
        instruction=item.instruction,
        why_this_fits=item.why_it_fits_person or item.rationale,
        estimated_effort=item.estimated_effort,
        requires_human_approval=item.requires_human_approval,
        alternative_if_blocked=item.alternative_if_blocked,
    )


def _feedback_statements(feedback: HumanFeedback | None) -> list[str]:
    if feedback is None:
        return []
    statements = [f"Response: {feedback.response}"]
    if feedback.message:
        statements.append(feedback.message)
    statements.extend(f"New boundary: {item}" for item in feedback.new_boundaries)
    return statements


def _feedback_json(feedback: HumanFeedback | None) -> str:
    return feedback.model_dump_json(indent=2) if feedback else "No previous-plan feedback."


def _stage(
    name: str,
    used_gpt: bool,
    live_mode: str,
    error_code: str | None = None,
) -> dict[str, str]:
    stage = {
        "stage": name,
        "status": "completed" if used_gpt else "fallback",
        "mode": live_mode if used_gpt else "deterministic_fallback",
    }
    if error_code:
        stage["error_code"] = error_code
    return stage


def _safe_error_code(exc: Exception) -> str:
    if isinstance(exc, GPT56ClientError):
        return exc.code
    return type(exc).__name__.lower()
