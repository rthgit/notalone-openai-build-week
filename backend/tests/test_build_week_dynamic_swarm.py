"""Build Week tests for the person-centered Dynamic Human Situation Swarm."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.build_week.gpt56_client import GPT56Config
from app.build_week.models import (
    ActionBoardItem,
    ActionLane,
    AgentFinding,
    CriticReport,
    DynamicAgentSpec,
    DynamicSwarmPlan,
    HumanAgencyContract,
    HumanCapacity,
    ImmediateActionBoard,
    SituationModel,
    SupportMode,
    SubagentSpec,
    Urgency,
)
from app.build_week.orchestrator import run_dynamic_human_situation_swarm
from app.main import app

client = TestClient(app)

COMPLEX_SITUATION = (
    "I am stranded abroad. I lost my documents and phone, need to return home "
    "within two days, and cannot access my bank account."
)


def test_build_week_health_is_person_centered(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    response = client.get("/build-week/health")
    assert response.status_code == 200
    data = response.json()
    assert data["category"] == "Apps for Your Life"
    assert data["person_centered"] is True
    assert data["hardware_control_in_scope"] is False
    assert data["fallback_available"] is True
    assert data["human_agency_contract"] is True
    assert data["living_plan"] is True


def test_dynamic_swarm_fallback_builds_human_action_board(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    response = client.post(
        "/build-week/dynamic-swarm",
        json={
            "situation": COMPLEX_SITUATION,
            "available_resources": ["laptop", "trusted family contact"],
            "locale": "en",
        },
    )
    assert response.status_code == 200
    data = response.json()

    assert data["trace"]["execution_mode"] == "deterministic_fallback"
    assert all(stage["status"] == "fallback" for stage in data["trace"]["stages"])
    assert all(stage.get("error_code") for stage in data["trace"]["stages"])
    assert {"travel", "identity_documents", "communications", "financial_access"}.issubset(
        set(data["situation_model"]["domains"])
    )
    assert len(data["swarm_plan"]["agents"]) >= 3
    roles = {agent["role"] for agent in data["swarm_plan"]["agents"]}
    assert not roles.intersection({"drone", "robot", "vehicle", "drone_navigation"})
    lanes = {item["lane"] for item in data["action_board"]}
    assert {"do_now", "do_next", "prepare", "avoid", "escalate"}.issubset(lanes)
    assert data["agency_contract"]["commitments"]
    assert data["next_kindest_step"]["can_pause"] is True
    assert data["revision"]["revision"] == 1


def test_living_plan_adapts_when_person_is_overwhelmed(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    initial = client.post(
        "/build-week/dynamic-swarm",
        json={
            "situation": COMPLEX_SITUATION,
            "human_context": {
                "current_capacity": "steady",
                "support_mode": "full_overview",
                "privacy_boundaries": ["Do not contact my employer"],
            },
        },
    )
    assert initial.status_code == 200

    adapted = client.post(
        "/build-week/adapt",
        json={
            "previous_result": initial.json(),
            "feedback": {
                "response": "too_much",
                "message": "I cannot handle the full plan right now.",
                "new_boundaries": ["Do not involve family"],
            },
        },
    )
    assert adapted.status_code == 200
    data = adapted.json()
    assert data["revision"]["revision"] == 2
    assert data["revision"]["trigger"] == "human_feedback"
    assert data["human_context"]["current_capacity"] == "very_low"
    assert "Do not contact my employer" in data["agency_contract"]["respected_boundaries"]
    assert "Do not involve family" in data["agency_contract"]["respected_boundaries"]
    assert data["next_kindest_step"]["estimated_effort"] == "under_2_min"
    assert data["next_kindest_step"]["can_pause"] is True


def test_living_plan_replaces_a_declined_next_step(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    initial = client.post(
        "/build-week/dynamic-swarm",
        json={"situation": COMPLEX_SITUATION},
    ).json()
    blocked_id = initial["next_kindest_step"]["action_id"]

    response = client.post(
        "/build-week/adapt",
        json={
            "previous_result": initial,
            "feedback": {
                "response": "blocked",
                "message": "I need a different route.",
                "blocked_action_ids": [blocked_id],
            },
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["next_kindest_step"]["action_id"] != blocked_id
    assert data["next_kindest_step"]["title"] == "Try a different route"
    assert any(
        "declined next step" in item.lower()
        for item in data["revision"]["changed_items"]
    )


def test_completed_step_moves_living_plan_forward(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    initial = client.post(
        "/build-week/dynamic-swarm",
        json={"situation": COMPLEX_SITUATION},
    ).json()

    response = client.post(
        "/build-week/adapt",
        json={
            "previous_result": initial,
            "feedback": {
                "response": "completed",
                "message": "I completed the first step.",
            },
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert (
        data["next_kindest_step"]["action_id"]
        != initial["next_kindest_step"]["action_id"]
    )
    assert any(
        "moved the living plan forward" in item.lower()
        for item in data["revision"]["changed_items"]
    )


def test_dynamic_swarm_rejects_empty_situation():
    response = client.post("/build-week/dynamic-swarm", json={"situation": ""})
    assert response.status_code == 422


def test_critical_personal_safety_requires_escalation():
    result = run_dynamic_human_situation_swarm(
        "I am abroad, injured and in immediate danger.",
        client=_DisabledClient(),
    )
    assert result.situation_model.urgency == Urgency.critical
    assert result.critic.professional_escalation
    assert any(
        item.lane == ActionLane.escalate and item.requires_professional
        for item in result.action_board
    )
    assert result.critic.claim_ledger
    assert result.critic.claim_ledger[0].verification_status == "unverified"


def test_gpt_5_6_path_records_all_dynamic_stages():
    fake = _SuccessfulClient()
    result = run_dynamic_human_situation_swarm(
        COMPLEX_SITUATION,
        client=fake,
    )
    assert result.trace.execution_mode == "openai_gpt_5_6"
    assert result.trace.architect_model == "gpt-5.6"
    assert all(stage["mode"] == "openai_gpt_5_6" for stage in result.trace.stages)
    assert result.swarm_plan.agents[0].role == "human_logistics"
    assert result.action_board[0].lane == ActionLane.do_now
    assert len(result.execution_events) == 3
    assert {event.kind for event in result.execution_events} == {"agent", "subagent"}
    assert result.trace.model_call_count == 8
    assert result.trace.fallback_count == 0
    assert set(fake.executed_agent_ids) == {"logistics", "official_source", "safety"}
    assert next(
        event.wave for event in result.execution_events if event.agent_id == "safety"
    ) == 1


def test_single_agent_failure_retries_then_uses_hybrid_fallback():
    fake = _PartiallyFailingClient()
    result = run_dynamic_human_situation_swarm(
        COMPLEX_SITUATION,
        client=fake,
    )
    failed = next(
        event for event in result.execution_events if event.agent_id == "safety"
    )
    assert failed.mode == "deterministic_fallback"
    assert failed.status == "blocked"
    assert failed.attempts == 2
    assert result.trace.execution_mode == "hybrid_fallback"
    assert result.trace.fallback_count == 1


class _DisabledClient:
    config = GPT56Config(api_key="", model="gpt-5.6")
    configured = False


class _SuccessfulClient:
    config = GPT56Config(api_key="test-key", model="gpt-5.6")
    configured = True

    def __init__(self):
        self.executed_agent_ids: list[str] = []

    def generate(self, response_model, *, system_prompt: str, user_prompt: str):
        if response_model is SituationModel:
            return SituationModel(
                situation_id="sit_test",
                summary=COMPLEX_SITUATION,
                goals=["Return home safely"],
                urgency=Urgency.high,
                domains=["travel", "identity_documents", "financial_access"],
                user_claims=[COMPLEX_SITUATION],
                missing_information=["Current country"],
            )
        if response_model is HumanAgencyContract:
            return HumanAgencyContract(
                person_first_summary="The person needs a manageable, consent-led plan.",
                what_matters_now=["Return home safely"],
                current_capacity=HumanCapacity.limited,
                support_mode=SupportMode.one_step_at_a_time,
                autonomy="guide_only",
                commitments=[
                    "Offer one step at a time.",
                    "Ask before sharing information.",
                ],
            )
        if response_model is DynamicSwarmPlan:
            return DynamicSwarmPlan(
                plan_id="plan_test",
                rationale="The situation requires coordinated personal logistics.",
                agents=[
                    DynamicAgentSpec(
                        agent_id="logistics",
                        name="Human Logistics Agent",
                        role="human_logistics",
                        objective="Coordinate safe recovery steps.",
                        system_instruction="Do not guess official requirements.",
                        subagents=[
                            SubagentSpec(
                                subagent_id="official_source",
                                name="Official Source Checker",
                                objective="Identify which claims require an official source.",
                            )
                        ],
                    ),
                    DynamicAgentSpec(
                        agent_id="safety",
                        name="Safety Critic",
                        role="personal_safety",
                        objective="Challenge unsafe or irreversible recommendations.",
                        system_instruction="Keep decisions human-controlled.",
                        depends_on=["logistics"],
                    ),
                ],
                execution_order=[["logistics"], ["safety"]],
            )
        if response_model is AgentFinding:
            agent_id = next(
                line.split(":", 1)[1].strip()
                for line in user_prompt.splitlines()
                if line.startswith("Return agent_id exactly:")
            )
            self.executed_agent_ids.append(agent_id)
            return AgentFinding(
                agent_id=agent_id,
                summary=f"{agent_id} completed an independent bounded analysis.",
                evidence_gaps=["Current country"] if agent_id == "logistics" else [],
            )
        if response_model is CriticReport:
            return CriticReport(
                passed=False,
                user_claims=[COMPLEX_SITUATION],
                unresolved_uncertainty=["Current country"],
                professional_escalation=["Contact the relevant consulate through an official channel."],
            )
        if response_model is ImmediateActionBoard:
            return ImmediateActionBoard(
                items=[
                    ActionBoardItem(
                        item_id="now_test",
                        lane=ActionLane.do_now,
                        title="Establish a safe contact point",
                        instruction="Use a trusted device to contact a trusted person.",
                        source_agent_ids=["logistics", "safety"],
                    )
                ]
            )
        raise AssertionError(f"Unexpected response model: {response_model}")


class _PartiallyFailingClient(_SuccessfulClient):
    def generate(self, response_model, *, system_prompt: str, user_prompt: str):
        if (
            response_model is AgentFinding
            and "Return agent_id exactly: safety" in user_prompt
        ):
            self.executed_agent_ids.append("safety")
            raise TimeoutError("simulated agent timeout")
        return super().generate(
            response_model,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
        )
