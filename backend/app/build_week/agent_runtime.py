"""Independent GPT-5.6 agent/subagent execution with dependencies and retries."""

from __future__ import annotations

import json
import os
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass

from .fallback import fallback_findings
from .gpt56_client import GPT56ClientError, GPT56StructuredClient
from .models import (
    AgentExecutionEvent,
    AgentFinding,
    DynamicAgentSpec,
    DynamicSwarmPlan,
    SituationModel,
    SubagentSpec,
)

_RUNTIME_POLICY = """
You are one independently executed member of a temporary, person-centered AI
organization. Work only within the assigned objective and supplied context.
Return facts only when supplied or explicitly supported by evidence. Keep user
claims, assumptions, recommendations, and evidence gaps separate. Do not claim
internet access, tool execution, official verification, professional advice, or
contact with third parties unless the supplied context proves it. Block instead
of guessing. Never request passwords, PINs, recovery codes, or full financial
credentials. Do not reveal hidden chain-of-thought.
""".strip()


@dataclass(frozen=True)
class RuntimeResult:
    findings: list[AgentFinding]
    events: list[AgentExecutionEvent]
    all_gpt: bool
    model_call_count: int
    fallback_count: int


def execute_generated_organization(
    client: GPT56StructuredClient,
    situation: SituationModel,
    plan: DynamicSwarmPlan,
    *,
    locale: str,
    use_gpt: bool,
) -> RuntimeResult:
    if not use_gpt:
        findings = fallback_findings(situation, plan)
        events = [
            _fallback_event(
                finding.agent_id,
                kind="agent",
                wave=0,
                status=finding.status,
                error_code="openai_not_configured",
            )
            for finding in findings
        ]
        return RuntimeResult(
            findings=findings,
            events=events,
            all_gpt=False,
            model_call_count=0,
            fallback_count=len(events),
        )

    waves = _normalized_waves(plan)
    agent_map = {agent.agent_id: agent for agent in plan.agents}
    completed: dict[str, AgentFinding] = {}
    findings: list[AgentFinding] = []
    events: list[AgentExecutionEvent] = []
    model_calls = 0

    for wave_index, wave_ids in enumerate(waves):
        dependency_snapshot = dict(completed)
        max_workers = max(
            1, min(plan.max_parallel, len(wave_ids), _provider_parallel_limit(client))
        )
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = {
                pool.submit(
                    _execute_agent_with_subagents,
                    client,
                    situation,
                    agent_map[agent_id],
                    dependency_snapshot,
                    locale,
                    wave_index,
                ): agent_id
                for agent_id in wave_ids
                if agent_id in agent_map
            }
            wave_results: dict[
                str, tuple[list[AgentFinding], list[AgentExecutionEvent], int]
            ] = {}
            for future in as_completed(futures):
                agent_id = futures[future]
                try:
                    wave_results[agent_id] = future.result()
                except Exception:
                    finding = _blocked_finding(
                        agent_id,
                        "Agent runtime failed before producing a safe finding.",
                    )
                    wave_results[agent_id] = (
                        [finding],
                        [
                            _fallback_event(
                                agent_id,
                                kind="agent",
                                wave=wave_index,
                                status="failed",
                                error_code="runtime_failure",
                            )
                        ],
                        0,
                    )

        for agent_id in wave_ids:
            if agent_id not in wave_results:
                continue
            unit_findings, unit_events, unit_calls = wave_results[agent_id]
            findings.extend(unit_findings)
            events.extend(unit_events)
            model_calls += unit_calls
            parent_finding = next(
                (finding for finding in unit_findings if finding.agent_id == agent_id),
                unit_findings[-1],
            )
            completed[agent_id] = parent_finding

    fallback_count = sum(event.mode == "deterministic_fallback" for event in events)
    return RuntimeResult(
        findings=findings,
        events=events,
        all_gpt=bool(events) and fallback_count == 0,
        model_call_count=model_calls,
        fallback_count=fallback_count,
    )


def _execute_agent_with_subagents(
    client: GPT56StructuredClient,
    situation: SituationModel,
    agent: DynamicAgentSpec,
    dependency_findings: dict[str, AgentFinding],
    locale: str,
    wave: int,
) -> tuple[list[AgentFinding], list[AgentExecutionEvent], int]:
    findings: list[AgentFinding] = []
    events: list[AgentExecutionEvent] = []
    calls = 0

    if agent.subagents:
        with ThreadPoolExecutor(
            max_workers=min(3, len(agent.subagents), _provider_parallel_limit(client))
        ) as pool:
            futures = {
                pool.submit(
                    _execute_subagent,
                    client,
                    situation,
                    agent,
                    subagent,
                    locale,
                    wave,
                ): subagent.subagent_id
                for subagent in agent.subagents
            }
            sub_results: dict[
                str, tuple[AgentFinding, AgentExecutionEvent, int]
            ] = {}
            for future in as_completed(futures):
                subagent_id = futures[future]
                try:
                    sub_results[subagent_id] = future.result()
                except Exception:
                    sub_results[subagent_id] = (
                        _blocked_finding(
                            subagent_id,
                            "Subagent failed before producing a safe finding.",
                        ),
                        _fallback_event(
                            subagent_id,
                            parent_agent_id=agent.agent_id,
                            kind="subagent",
                            wave=wave,
                            status="failed",
                            error_code="subagent_runtime_failure",
                        ),
                        0,
                    )
            for subagent in agent.subagents:
                finding, event, call_count = sub_results[subagent.subagent_id]
                findings.append(finding)
                events.append(event)
                calls += call_count

    parent_finding, parent_event, parent_calls = _execute_unit(
        client,
        agent_id=agent.agent_id,
        kind="agent",
        parent_agent_id=None,
        wave=wave,
        objective=agent.objective,
        instruction=agent.system_instruction,
        evidence_required=agent.evidence_required,
        professional_boundary=agent.professional_boundary,
        situation=situation,
        context={
            "dependency_findings": [
                finding.model_dump()
                for dependency_id, finding in dependency_findings.items()
                if dependency_id in agent.depends_on
            ],
            "subagent_findings": [finding.model_dump() for finding in findings],
        },
        locale=locale,
    )
    findings.append(parent_finding)
    events.append(parent_event)
    calls += parent_calls
    return findings, events, calls


def _execute_subagent(
    client: GPT56StructuredClient,
    situation: SituationModel,
    parent: DynamicAgentSpec,
    subagent: SubagentSpec,
    locale: str,
    wave: int,
) -> tuple[AgentFinding, AgentExecutionEvent, int]:
    return _execute_unit(
        client,
        agent_id=subagent.subagent_id,
        kind="subagent",
        parent_agent_id=parent.agent_id,
        wave=wave,
        objective=subagent.objective,
        instruction=parent.system_instruction,
        evidence_required=subagent.evidence_required,
        professional_boundary=parent.professional_boundary,
        situation=situation,
        context={},
        locale=locale,
    )


def _execute_unit(
    client: GPT56StructuredClient,
    *,
    agent_id: str,
    kind: str,
    parent_agent_id: str | None,
    wave: int,
    objective: str,
    instruction: str,
    evidence_required: list[str],
    professional_boundary: str,
    situation: SituationModel,
    context: dict,
    locale: str,
) -> tuple[AgentFinding, AgentExecutionEvent, int]:
    retries = max(0, min(2, int(os.getenv("OPENAI_BUILD_WEEK_AGENT_RETRIES", "1"))))
    started = time.perf_counter()
    error_code: str | None = None

    for attempt in range(1, retries + 2):
        try:
            result = client.generate(
                AgentFinding,
                system_prompt=_RUNTIME_POLICY,
                user_prompt=(
                    f"Output language: {locale}\n"
                    f"Return agent_id exactly: {agent_id}\n"
                    f"Objective: {objective}\n"
                    f"Role instruction: {instruction}\n"
                    f"Evidence required: {json.dumps(evidence_required, ensure_ascii=False)}\n"
                    f"Professional boundary: {professional_boundary}\n"
                    f"Situation:\n{situation.model_dump_json(indent=2)}\n"
                    f"Prior context:\n{json.dumps(context, ensure_ascii=False, indent=2)}"
                ),
            )
            if result.agent_id != agent_id:
                raise ValueError("agent_id_mismatch")
            duration_ms = (time.perf_counter() - started) * 1000
            return (
                result,
                AgentExecutionEvent(
                    execution_id=f"exec_{uuid.uuid4().hex[:10]}",
                    agent_id=agent_id,
                    parent_agent_id=parent_agent_id,
                    kind=kind,
                    wave=wave,
                    attempts=attempt,
                    status=result.status,
                    mode=client.config.execution_mode,
                    duration_ms=round(duration_ms, 2),
                ),
                attempt,
            )
        except Exception as exc:
            error_code = _error_code(exc)

    duration_ms = (time.perf_counter() - started) * 1000
    finding = _blocked_finding(
        agent_id,
        "This role could not complete after bounded retries; human verification is required.",
    )
    return (
        finding,
        AgentExecutionEvent(
            execution_id=f"exec_{uuid.uuid4().hex[:10]}",
            agent_id=agent_id,
            parent_agent_id=parent_agent_id,
            kind=kind,
            wave=wave,
            attempts=retries + 1,
            status="blocked",
            mode="deterministic_fallback",
            duration_ms=round(duration_ms, 2),
            error_code=error_code or "unknown_error",
        ),
        retries + 1,
    )


def _normalized_waves(plan: DynamicSwarmPlan) -> list[list[str]]:
    valid_ids = {agent.agent_id for agent in plan.agents}
    seen: set[str] = set()
    waves: list[list[str]] = []
    for wave in plan.execution_order:
        normalized = [
            agent_id
            for agent_id in wave
            if agent_id in valid_ids and agent_id not in seen
        ]
        if normalized:
            waves.append(normalized)
            seen.update(normalized)
    missing = [agent.agent_id for agent in plan.agents if agent.agent_id not in seen]
    if missing:
        waves.append(missing)
    return waves or [list(valid_ids)]


def _blocked_finding(agent_id: str, summary: str) -> AgentFinding:
    return AgentFinding(
        agent_id=agent_id,
        status="blocked",
        summary=summary,
        evidence_gaps=["Independent model execution did not complete."],
        escalations=["Review this role with a qualified human before relying on it."],
    )


def _fallback_event(
    agent_id: str,
    *,
    kind: str,
    wave: int,
    status: str,
    error_code: str,
    parent_agent_id: str | None = None,
) -> AgentExecutionEvent:
    return AgentExecutionEvent(
        execution_id=f"exec_{uuid.uuid4().hex[:10]}",
        agent_id=agent_id,
        parent_agent_id=parent_agent_id,
        kind=kind,
        wave=wave,
        attempts=0,
        status=status,
        mode="deterministic_fallback",
        duration_ms=0,
        error_code=error_code,
    )


def _provider_parallel_limit(client: GPT56StructuredClient) -> int:
    default = 1 if client.config.provider == "groq" else 4
    try:
        configured = int(os.getenv("OPENAI_BUILD_WEEK_MAX_PARALLEL", str(default)))
    except ValueError:
        configured = default
    return max(1, min(8, configured))


def _error_code(exc: Exception) -> str:
    if isinstance(exc, GPT56ClientError):
        return exc.code
    return type(exc).__name__.lower()
