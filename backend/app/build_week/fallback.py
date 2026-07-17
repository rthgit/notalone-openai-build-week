"""Honest deterministic fallback for the Build Week person-centered flow."""

from __future__ import annotations

import re
import uuid

from .models import (
    ActionBoardItem,
    ActionLane,
    AgentFinding,
    CriticReport,
    DynamicAgentSpec,
    DynamicSwarmPlan,
    EvidenceClaim,
    HumanAgencyContract,
    HumanCapacity,
    HumanContext,
    RiskItem,
    SituationModel,
    SupportMode,
    SubagentSpec,
    Urgency,
)


def fallback_situation_model(
    situation: str,
    *,
    available_resources: list[str] | None = None,
) -> SituationModel:
    text = situation.strip()
    lower = text.lower()
    domains: list[str] = []
    risks: list[RiskItem] = []
    goals: list[str] = ["Stabilize the situation and identify the safest immediate step."]
    constraints: list[str] = []
    missing = ["Current location and immediate safety status."]
    escalation: list[str] = []

    if _has(lower, "passaport", "passport", "document", "carta d'identità", "id card"):
        domains.append("identity_documents")
        goals.append("Recover or replace essential identity documents.")
        risks.append(RiskItem(category="identity", description="Identity documents may be unavailable or compromised."))
    if _has(lower, "estero", "abroad", "foreign", "aeroporto", "airport", "viaggio", "travel"):
        domains.append("travel")
        goals.append("Create a safe route home within the available time.")
        constraints.append("Local rules and consular procedures may vary.")
        missing.append("Country, city, nationality, and departure deadline.")
    if _has(lower, "telefono", "phone", "sim", "cellulare"):
        domains.append("communications")
        goals.append("Restore a trusted communication channel.")
        risks.append(RiskItem(category="account_security", description="Lost device may expose accounts and personal data."))
    if _has(lower, "conto", "bank", "money", "carta", "card", "wallet", "denaro"):
        domains.append("financial_access")
        goals.append("Protect funds and recover account access through official channels.")
        risks.append(
            RiskItem(
                category="financial",
                description="Account or payment access may be compromised.",
                requires_professional=True,
            )
        )
        escalation.append("Use only official bank or card-provider support channels.")
    if _has(
        lower,
        "salute",
        "health",
        "medical",
        "medicine",
        "farmaco",
        "dolore",
        "injury",
        "injured",
        "ferito",
    ):
        domains.append("health")
        risks.append(
            RiskItem(
                category="health",
                description="Health information requires qualified professional assessment.",
                severity=Urgency.high,
                requires_professional=True,
            )
        )
        escalation.append("Contact a qualified healthcare professional or local emergency service if symptoms are urgent.")
    if _has(lower, "avvocato", "legal", "police", "polizia", "arrest", "law"):
        domains.append("legal")
        risks.append(
            RiskItem(
                category="legal",
                description="Local legal obligations may apply.",
                requires_professional=True,
            )
        )
        escalation.append("Seek local legal or consular assistance.")
    if _has(lower, "famiglia", "family", "figlio", "child", "parent", "caregiver", "anziano"):
        domains.append("family_care")
        goals.append("Coordinate responsibilities while protecting consent and privacy.")
        constraints.append("Sensitive family decisions require the affected person's participation where possible.")
    if _has(lower, "lavoro", "work", "job", "employer", "collega", "colleague", "deadline"):
        domains.append("work_logistics")
        goals.append("Protect essential work commitments without disclosing unnecessary personal information.")
    if _has(lower, "casa", "home", "housing", "affitto", "rent", "hotel", "shelter"):
        domains.append("housing")
        goals.append("Maintain safe temporary accommodation.")

    urgency = Urgency.high if _has(lower, "urgente", "urgent", "entro due giorni", "48 hours", "stasera", "today") else Urgency.medium
    if _has(lower, "pericolo", "danger", "minaccia", "threat", "ferito", "injured"):
        urgency = Urgency.critical
        risks.append(RiskItem(category="personal_safety", description="Immediate personal safety may be at risk.", severity=Urgency.critical))
        escalation.append("Move to a safer public place and contact local emergency services if immediate danger exists.")

    resources = [r.strip() for r in (available_resources or []) if r.strip()]
    if not resources:
        missing.append("Trusted people, devices, documents, or funds currently available.")

    return SituationModel(
        situation_id=f"sit_{uuid.uuid4().hex[:10]}",
        summary=text[:500],
        goals=_dedupe(goals),
        urgency=urgency,
        risks=risks,
        constraints=_dedupe(constraints),
        available_resources=resources,
        missing_information=_dedupe(missing),
        known_facts=[],
        user_claims=[text],
        assumptions=[],
        domains=_dedupe(domains or ["general_human_support"]),
        professional_escalation=_dedupe(escalation),
    )


def fallback_agency_contract(
    situation: SituationModel,
    context: HumanContext,
) -> HumanAgencyContract:
    priorities = context.personal_priorities or situation.goals[:2]
    name = f"{context.preferred_name}, " if context.preferred_name else ""
    capacity_text = {
        HumanCapacity.very_low: "The person has very little capacity right now.",
        HumanCapacity.limited: "The person needs a bounded, manageable plan.",
        HumanCapacity.steady: "The person can review a structured plan.",
    }[context.current_capacity]
    commitments = [
        "Offer choices instead of taking control.",
        "Ask before sharing information or involving another person.",
        "Keep uncertainty visible and preserve the right to pause or decline.",
    ]
    if context.support_mode == SupportMode.one_step_at_a_time:
        commitments.append("Show one small next step before the full plan.")
    return HumanAgencyContract(
        person_first_summary=f"{name}{capacity_text}",
        what_matters_now=_dedupe(priorities),
        current_capacity=context.current_capacity,
        support_mode=context.support_mode,
        autonomy=context.autonomy,
        respected_boundaries=_dedupe(context.privacy_boundaries),
        support_circle=_dedupe(context.trusted_support),
        commitments=commitments,
        excluded_actions=[
            "Contacting or sharing data with another person without explicit approval",
            "Irreversible, professional, or high-risk action without human review",
            *context.privacy_boundaries,
        ],
    )


def fallback_swarm_plan(situation: SituationModel) -> DynamicSwarmPlan:
    agents: list[DynamicAgentSpec] = [
        _agent(
            "coordination",
            "Situation Coordinator",
            "coordination",
            "Prioritize dependencies, time constraints, and the immediate safe sequence.",
        )
    ]
    domains = set(situation.domains)

    if domains & {"identity_documents", "travel"}:
        agents.append(
            _agent(
                "travel_identity",
                "Travel and Identity Specialist",
                "travel_identity",
                "Map official document replacement, consular, and travel-continuity steps.",
                subagents=[
                    SubagentSpec(
                        subagent_id="sub_consular",
                        name="Consular Requirements Checker",
                        objective="Identify which official authority must verify replacement requirements.",
                        evidence_required=["Country and nationality", "Official consular source"],
                    )
                ],
                boundary="Do not invent local laws, office hours, fees, or document requirements.",
            )
        )
    if domains & {"communications", "financial_access"}:
        agents.append(
            _agent(
                "account_recovery",
                "Account Recovery and Fraud Safety Specialist",
                "account_security",
                "Protect accounts and sequence recovery through verified official channels.",
                subagents=[
                    SubagentSpec(
                        subagent_id="sub_device_security",
                        name="Lost Device Security Checker",
                        objective="List reversible device and account-protection steps without requesting credentials.",
                        evidence_required=["Device platform", "Access to a trusted device"],
                    )
                ],
                boundary="Never request passwords, PINs, recovery codes, or full payment-card details.",
            )
        )
    if "health" in domains:
        agents.append(
            _agent(
                "health_boundary",
                "Health Escalation Coordinator",
                "health_safety",
                "Identify urgency signals and route the user to qualified care without diagnosing.",
                boundary="No diagnosis or treatment prescription; escalate urgent symptoms.",
            )
        )
    if "legal" in domains:
        agents.append(
            _agent(
                "legal_boundary",
                "Legal and Consular Escalation Coordinator",
                "legal_safety",
                "Identify the appropriate official or professional channel without giving legal advice.",
                boundary="No legal conclusions; local professional verification required.",
            )
        )
    if domains & {"family_care", "work_logistics", "housing"}:
        agents.append(
            _agent(
                "human_logistics",
                "Human Logistics and Communication Specialist",
                "human_logistics",
                "Coordinate people, deadlines, accommodation, and privacy-preserving communications.",
                boundary="Do not contact people or disclose personal information without approval.",
            )
        )
    if situation.urgency in {Urgency.high, Urgency.critical} or situation.risks:
        agents.append(
            _agent(
                "safety",
                "Personal Safety and Risk Agent",
                "safety",
                "Challenge the plan for immediate safety, fraud, privacy, and irreversible actions.",
                boundary="Emergency actions remain under user or professional control.",
                priority=10,
            )
        )

    ids = [a.agent_id for a in agents]
    return DynamicSwarmPlan(
        plan_id=f"plan_{uuid.uuid4().hex[:10]}",
        rationale="Fallback organization selected from the person-centered domains visible in the request.",
        agents=agents,
        execution_order=[ids],
        max_parallel=min(4, len(ids)),
        human_approval_points=[
            "Sharing personal documents or identity data",
            "Contacting external organizations",
            "Financial, medical, legal, or emergency decisions",
        ],
    )


def fallback_findings(
    situation: SituationModel,
    plan: DynamicSwarmPlan,
) -> list[AgentFinding]:
    findings: list[AgentFinding] = []
    for agent in plan.agents:
        findings.append(
            AgentFinding(
                agent_id=agent.agent_id,
                status="blocked" if situation.missing_information else "completed",
                summary=f"{agent.name} prepared a bounded preliminary assessment.",
                facts=situation.known_facts,
                assumptions=situation.assumptions,
                recommendations=[
                    "Verify missing details before taking irreversible or external action."
                ],
                evidence_gaps=situation.missing_information,
                escalations=situation.professional_escalation,
            )
        )
    return findings


def fallback_critic(
    situation: SituationModel,
    findings: list[AgentFinding],
) -> CriticReport:
    gaps = _dedupe(
        situation.missing_information
        + [gap for finding in findings for gap in finding.evidence_gaps]
    )
    safety = [
        "Use official contact channels and do not disclose passwords, PINs, or recovery codes.",
        "Confirm local requirements before travel, legal, financial, or health decisions.",
    ]
    claim_ledger = [
        EvidenceClaim(
            statement=claim,
            classification="user_claim",
            verification_status="unverified",
            evidence=["Provided directly by the user; not independently verified."],
        )
        for claim in situation.user_claims
    ]
    claim_ledger.extend(
        EvidenceClaim(
            statement=assumption,
            classification="assumption",
            verification_status="unverified",
        )
        for assumption in situation.assumptions
    )
    return CriticReport(
        passed=not gaps and situation.urgency not in {Urgency.high, Urgency.critical},
        verified_facts=situation.known_facts,
        user_claims=situation.user_claims,
        assumptions=situation.assumptions,
        unresolved_uncertainty=gaps,
        professional_escalation=situation.professional_escalation,
        safety_notes=safety,
        claim_ledger=claim_ledger,
    )


def fallback_action_board(
    situation: SituationModel,
    plan: DynamicSwarmPlan,
    critic: CriticReport,
    context: HumanContext | None = None,
    contract: HumanAgencyContract | None = None,
) -> list[ActionBoardItem]:
    human = context or HumanContext()
    agreement = contract or fallback_agency_contract(situation, human)
    source_ids = [a.agent_id for a in plan.agents]
    if human.current_capacity == HumanCapacity.very_low:
        first_title = "Take one small stabilizing step"
        first_instruction = (
            "Pause for a moment, move somewhere safe if needed, and choose one "
            "trusted communication option. You do not need to solve everything now."
        )
        first_effort = "under_2_min"
    else:
        first_title = "Stabilize access and personal safety"
        first_instruction = (
            "Move to a safe place and secure one trusted communication channel "
            "before handling the rest."
        )
        first_effort = "under_10_min"
    board = [
        ActionBoardItem(
            item_id="now_1",
            lane=ActionLane.do_now,
            title=first_title,
            instruction=first_instruction,
            rationale="A stable contact point reduces risk and makes later recovery steps possible.",
            source_agent_ids=source_ids,
            estimated_effort=first_effort,
            why_it_fits_person=agreement.person_first_summary,
            consent_prompt="Would this feel manageable right now?",
            alternative_if_blocked="Pause and tell NotAlone what makes this step hard.",
        ),
        ActionBoardItem(
            item_id="next_1",
            lane=ActionLane.do_next,
            title="Verify the missing essentials",
            instruction="Confirm your location, deadline, available identification, trusted contacts, and access to a safe device.",
            rationale="The current plan contains unresolved information gaps.",
            source_agent_ids=source_ids,
            estimated_effort="under_10_min",
            why_it_fits_person="It reduces uncertainty before asking for a larger decision.",
            consent_prompt="Choose only the details you feel safe sharing.",
            alternative_if_blocked="Skip any sensitive detail and name only the missing category.",
        ),
        ActionBoardItem(
            item_id="prepare_1",
            lane=ActionLane.prepare,
            title="Prepare a minimal recovery record",
            instruction="Write down official reference numbers, deadlines, and actions already completed without storing secrets.",
            source_agent_ids=source_ids,
            estimated_effort="under_10_min",
            why_it_fits_person="A minimal record lowers memory load without collecting secrets.",
            alternative_if_blocked="Ask a trusted person to write it down only with your approval.",
        ),
        ActionBoardItem(
            item_id="avoid_1",
            lane=ActionLane.avoid,
            title="Avoid unverified contacts and irreversible actions",
            instruction="Do not share credentials, PINs, recovery codes, or full identity-document images with unverified parties.",
            requires_human_approval=True,
            source_agent_ids=source_ids,
            estimated_effort="under_2_min",
            why_it_fits_person="It protects privacy and preserves control.",
            consent_prompt="No external sharing will happen without your approval.",
            alternative_if_blocked="Use an official in-person channel or a verified safe device.",
        ),
    ]
    if critic.professional_escalation or any(r.requires_professional for r in situation.risks):
        board.append(
            ActionBoardItem(
                item_id="escalate_1",
                lane=ActionLane.escalate,
                title="Use an official or qualified human channel",
                instruction=(critic.professional_escalation or ["Contact the appropriate qualified professional."])[0],
                requires_human_approval=True,
                requires_professional=True,
                source_agent_ids=source_ids,
                estimated_effort="under_10_min",
                why_it_fits_person="A qualified person is needed for this boundary.",
                consent_prompt="You choose whether and when to use this channel.",
                alternative_if_blocked="Ask a trusted person to help identify an official channel.",
            )
        )
    return board


def _agent(
    agent_id: str,
    name: str,
    role: str,
    objective: str,
    *,
    subagents: list[SubagentSpec] | None = None,
    boundary: str = "",
    priority: int = 5,
) -> DynamicAgentSpec:
    return DynamicAgentSpec(
        agent_id=agent_id,
        name=name,
        role=role,
        objective=objective,
        system_instruction=(
            "Work only from provided context. Separate facts, user claims, assumptions, "
            "and recommendations. Do not invent official requirements or professional advice."
        ),
        inputs=["situation_model"],
        subagents=subagents or [],
        evidence_required=["Relevant official source or explicit user confirmation"],
        stop_conditions=["Material facts are missing", "Action requires professional judgment"],
        professional_boundary=boundary,
        priority=priority,
    )


def _has(text: str, *terms: str) -> bool:
    return any(re.search(rf"\b{re.escape(term)}", text) for term in terms)


def _dedupe(items: list[str]) -> list[str]:
    return list(dict.fromkeys(item for item in items if item))
