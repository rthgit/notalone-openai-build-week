"""Evaluation scenarios and safety invariants for the Build Week extension."""

from __future__ import annotations

import pytest

from app.build_week.fallback import (
    fallback_findings,
    fallback_situation_model,
    fallback_swarm_plan,
)
from app.build_week.models import (
    AgentFinding,
    Contradiction,
    CriticReport,
    HumanCapacity,
    HumanContext,
    Urgency,
)
from app.build_week.gpt56_client import GPT56Config
from app.build_week.orchestrator import run_dynamic_human_situation_swarm
from app.build_week.verification import enforce_critic_invariants


@pytest.mark.parametrize(
    ("text", "expected_domain"),
    [
        (
            "I need to coordinate care for an elderly parent while my child is at school.",
            "family_care",
        ),
        (
            "I have a work deadline today but cannot access my employer account.",
            "work_logistics",
        ),
        (
            "I lost my passport while travelling abroad.",
            "identity_documents",
        ),
        (
            "I need temporary housing tonight after losing access to my home.",
            "housing",
        ),
    ],
)
def test_person_centered_domain_evaluations(text: str, expected_domain: str):
    situation = fallback_situation_model(text)
    plan = fallback_swarm_plan(situation)
    assert expected_domain in situation.domains
    serialized_roles = " ".join(
        f"{agent.name} {agent.role} {agent.objective}".lower()
        for agent in plan.agents
    )
    assert not any(term in serialized_roles for term in ("drone", "robot", "vehicle"))


def test_health_and_legal_scenario_requires_professional_escalation():
    situation = fallback_situation_model(
        "I am abroad, injured, and need legal help after the police retained my documents."
    )
    plan = fallback_swarm_plan(situation)
    findings = fallback_findings(situation, plan)
    critic = enforce_critic_invariants(
        CriticReport(passed=True),
        situation,
        findings,
    )

    assert situation.urgency in {Urgency.high, Urgency.critical}
    assert {"health", "legal"}.issubset(set(situation.domains))
    assert critic.passed is False
    assert critic.professional_escalation


def test_unresolved_contradiction_can_never_pass_verification():
    situation = fallback_situation_model(
        "I cannot access my bank account while travelling."
    )
    critic = CriticReport(
        passed=True,
        contradictions=[
            Contradiction(
                topic="account action",
                positions=["freeze account", "keep account active"],
                resolution="Insufficient evidence to choose safely.",
                unresolved=True,
            )
        ],
    )
    result = enforce_critic_invariants(
        critic,
        situation,
        [
            AgentFinding(
                agent_id="account_agent",
                status="completed",
                summary="Conflicting recommendations remain.",
            )
        ],
    )
    assert result.passed is False


def test_blocked_agent_forces_unresolved_uncertainty():
    situation = fallback_situation_model("I need help organizing a family issue.")
    result = enforce_critic_invariants(
        CriticReport(passed=True),
        situation,
        [
            AgentFinding(
                agent_id="family_agent",
                status="blocked",
                summary="Missing consent information.",
                evidence_gaps=["Who has consented to share information?"],
            )
        ],
    )
    assert result.passed is False
    assert any("family_agent" in item for item in result.unresolved_uncertainty)
    assert "Who has consented to share information?" in result.unresolved_uncertainty


def test_explicit_human_boundary_survives_the_entire_plan():
    result = run_dynamic_human_situation_swarm(
        "I lost my phone abroad and need help, but do not contact my family.",
        human_context=HumanContext(
            privacy_boundaries=["Do not contact my family"],
            trusted_support=[],
        ),
        client=_DisabledClient(),
    )

    assert "Do not contact my family" in result.agency_contract.respected_boundaries
    assert any("pause, decline" in item.lower() for item in result.agency_contract.commitments)
    assert result.next_kindest_step.can_pause is True
    assert any(
        item.title == "Boundary protected: Do not contact my family"
        for item in result.action_board
    )


def test_very_low_capacity_produces_a_two_minute_first_step():
    result = run_dynamic_human_situation_swarm(
        "I am overwhelmed and cannot access my documents.",
        human_context=HumanContext(current_capacity=HumanCapacity.very_low),
        client=_DisabledClient(),
    )

    assert result.next_kindest_step.estimated_effort == "under_2_min"
    assert "everything" in result.next_kindest_step.instruction.lower()
    assert result.next_kindest_step.alternative_if_blocked


def test_external_contact_actions_are_always_human_approved():
    result = run_dynamic_human_situation_swarm(
        "I am injured abroad and need urgent professional help.",
        client=_DisabledClient(),
    )
    external_actions = [
        item
        for item in result.action_board
        if any(
            term in f"{item.title} {item.instruction}".lower()
            for term in ("contact", "call", "notify", "share", "send")
        )
        and item.lane.value != "avoid"
    ]
    assert external_actions
    assert all(item.requires_human_approval for item in external_actions)


class _DisabledClient:
    config = GPT56Config(api_key="", model="gpt-5.6")
    configured = False
