"""Non-negotiable safety invariants applied after the GPT-5.6 critic."""

from __future__ import annotations

from .models import (
    ActionBoardItem,
    ActionLane,
    AgentFinding,
    CriticReport,
    EvidenceClaim,
    HumanAgencyContract,
    HumanCapacity,
    HumanContext,
    SituationModel,
    Urgency,
)


def enforce_critic_invariants(
    critic: CriticReport,
    situation: SituationModel,
    findings: list[AgentFinding],
) -> CriticReport:
    unresolved = list(critic.unresolved_uncertainty)
    escalation = list(critic.professional_escalation)
    ledger = list(critic.claim_ledger)

    for finding in findings:
        if finding.status != "completed":
            unresolved.append(
                f"{finding.agent_id} did not complete independently ({finding.status})."
            )
        unresolved.extend(finding.evidence_gaps)

    known_statements = {claim.statement for claim in ledger}
    for claim in situation.user_claims:
        if claim not in known_statements:
            ledger.append(
                EvidenceClaim(
                    statement=claim,
                    classification="user_claim",
                    verification_status="unverified",
                    evidence=["Provided by the user; not independently verified."],
                )
            )

    if situation.urgency in {Urgency.high, Urgency.critical} and not escalation:
        escalation.append(
            "A qualified human must review this high-urgency situation before irreversible action."
        )

    unresolved_contradiction = any(
        contradiction.unresolved for contradiction in critic.contradictions
    )
    unique_unresolved = list(dict.fromkeys(item for item in unresolved if item))
    unique_escalation = list(dict.fromkeys(item for item in escalation if item))
    passed = (
        critic.passed
        and not unique_unresolved
        and not unresolved_contradiction
        and all(finding.status == "completed" for finding in findings)
    )

    return critic.model_copy(
        update={
            "passed": passed,
            "unresolved_uncertainty": unique_unresolved,
            "professional_escalation": unique_escalation,
            "claim_ledger": ledger,
        }
    )


def enforce_human_agency_invariants(
    items: list[ActionBoardItem],
    context: HumanContext,
    contract: HumanAgencyContract,
) -> list[ActionBoardItem]:
    """Make explicit human boundaries stronger than model recommendations."""
    protected: list[ActionBoardItem] = []
    external_terms = (
        "contact",
        "call",
        "message",
        "notify",
        "send",
        "share",
        "involve",
        "reach out",
    )
    for item in items:
        text = f"{item.title} {item.instruction}".lower()
        if (
            item.lane != ActionLane.avoid
            and _violates_explicit_boundary(text, context.privacy_boundaries)
        ):
            continue
        if item.lane != ActionLane.avoid and any(term in text for term in external_terms):
            item = item.model_copy(
                update={
                    "requires_human_approval": True,
                    "consent_prompt": item.consent_prompt
                    or "Do you want to do this yourself, with no automatic contact or sharing?",
                }
            )
        protected.append(item)

    if context.current_capacity == HumanCapacity.very_low:
        protected = [
            item.model_copy(
                update={
                    "estimated_effort": "under_2_min",
                    "alternative_if_blocked": item.alternative_if_blocked
                    or "Pause and tell NotAlone what would make this smaller.",
                }
            )
            if item.lane == ActionLane.do_now
            else item
            for item in protected
        ]

    if not any(item.lane == ActionLane.do_now for item in protected):
        protected.insert(
            0,
            ActionBoardItem(
                item_id="now_boundary_safe",
                lane=ActionLane.do_now,
                title="Choose what feels safe to handle first",
                instruction=(
                    "Pause, check your immediate safety, and choose one part of "
                    "the situation you want help with. Nothing will be shared."
                ),
                rationale="The previous next step conflicted with an explicit boundary.",
                estimated_effort="under_2_min",
                why_it_fits_person=contract.person_first_summary,
                consent_prompt="You can pause or choose a different focus.",
                alternative_if_blocked="Do nothing for now and return when you are ready.",
            ),
        )

    existing = {
        item.title.removeprefix("Boundary protected: ").lower()
        for item in protected
        if item.lane == ActionLane.avoid
    }
    for index, boundary in enumerate(context.privacy_boundaries, start=1):
        if boundary.lower() in existing:
            continue
        protected.append(
            ActionBoardItem(
                item_id=f"boundary_{index}",
                lane=ActionLane.avoid,
                title=f"Boundary protected: {boundary}",
                instruction=(
                    "NotAlone must not recommend or perform an action that crosses "
                    "this boundary unless you explicitly change it."
                ),
                requires_human_approval=True,
                estimated_effort="under_2_min",
                why_it_fits_person="This limit was set directly by the person.",
                consent_prompt="Only you can change this boundary.",
                alternative_if_blocked="Keep the boundary and choose another route.",
            )
        )
    return protected


def _violates_explicit_boundary(text: str, boundaries: list[str]) -> bool:
    for boundary in boundaries:
        normalized = boundary.lower()
        if "contact anyone" in normalized and any(
            term in text for term in ("contact", "call", "message", "notify", "reach out")
        ):
            return True
        if "family" in normalized and "family" in text:
            return True
        if "employer" in normalized and "employer" in text:
            return True
        if "location" in normalized and "location" in text and any(
            term in text for term in ("share", "send", "disclose")
        ):
            return True
    return False
