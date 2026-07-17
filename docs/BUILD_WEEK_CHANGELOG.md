# OpenAI Build Week Development Record

> **Submission category:** Apps for Your Life  
> **Build Week:** July 13–21, 2026  
> **Project:** NotAlone — A Dynamic AI Swarm for Human Situations  
> **Tagline:** Your situation. Your boundaries. A plan built around you.  
> **Purpose:** distinguish the pre-existing project from work completed during OpenAI Build Week.

## Evidence status at kickoff

| Evidence | Status | Note |
|---|---|---|
| Git repository in `d:\Noesis\notalone_agent_swarm` | **CONFIRMED — initialized 2026-07-13** | The directory was not a Git repository at kickoff. A new repository was initialized after baseline hashes were captured; no commits existed before Build Week. |
| Root open-source license | **CONFIRMED** | MIT License added for the public hackathon repository. |
| Pre-Build Week handoff | **CONFIRMED** | `PROGETTO.md`, last documented snapshot July 13, 2026. |
| Pre-Build Week strategic summary | **CONFIRMED** | `docs/RESOCONTO_HACKATHON.md`, created July 13, 2026. |
| Pre-Build Week automated baseline | **CONFIRMED** | Backend suite reported 142 passing tests on July 13, 2026. |

## Existing before July 13, 2026

The following capabilities are the inherited baseline. They must not be represented as newly built during OpenAI Build Week.

### Product and frontend

- Flutter `NotAloneApp` and live console.
- Human, Operator, and Proof modes.
- Cinematic dark UI and central NotAlone interaction.
- Device channels for phone, glasses, drone, robot, vehicle, and wearable.
- Existing emergency UI and device-context views.
- Existing 4D swarm visualization.
- Pre-rendered cinematic and technical demo videos.

### Backend and orchestration

- FastAPI application and existing router set.
- Unified `/notalone/intake` pipeline.
- Deterministic Situation Autopilot.
- Instant Choice Engine.
- Situation-based worker selection and adaptive swarm scaffolding.
- Human Flow and Next Best Step cards.
- Mission Thread and Proof Mode.
- Safety Gate and bounded automation.
- Emergency layer and context lock.
- Five-tier in-process memory.
- Keyword RAG.
- MCP-ready deterministic tool registry.
- Local deterministic A2A message bus.
- Provider-agnostic model gateway and telemetry.
- Vision pipelines for external OpenAI-compatible providers and local fallbacks.
- Simulated consent-first ecosystem connectors.

### Quality and assets

- 142 passing backend tests at kickoff.
- Flutter static analysis, widget test, and web build previously verified.
- Primary hero video:
  `docs/demo_video/notalone_cinematic_product_film_v2_1_stable.mp4`.
- Existing judge walkthrough, safe claims, architecture, and submission documents.

## Built during OpenAI Build Week

Only completed, tested work should be moved into this section. Planned work remains marked **PLANNED**.

### 1. Dynamic Situation Model — IMPLEMENTED (MVP)

The structured runtime converts an unstructured human situation into a typed model containing:

- goals and desired outcomes;
- urgency and time constraints;
- risks and safety boundaries;
- available resources;
- missing information;
- known facts, user claims, and assumptions;
- professional or human escalation requirements.

### 2. Dynamic Swarm Architect — IMPLEMENTED (MVP)

The trace-attributed runtime model, or deterministic fallback, designs the temporary organization required by the situation:

- agent and subagent roles;
- role-specific instructions;
- inputs and expected outputs;
- dependencies and execution order;
- evidence requirements;
- stop and escalation conditions.

The organization must be generated from the situation rather than selected from a fixed scenario roster.

### 3. Runtime Swarm Orchestrator — IMPLEMENTED (independent model calls)

- Executes generated top-level agents with separate, trace-attributed model requests.
- Executes generated subagents independently before their parent agent.
- Resolves architect-defined execution waves and dependencies.
- Runs independent agents and subagents concurrently within each wave.
- Applies bounded retry and per-agent fallback after timeout or failure.
- Records attempts, duration, wave, parent relationship, mode, and status.
- Preserves a replayable execution trace without exposing chain-of-thought.

### 4. Critic and Verification Layer — IMPLEMENTED (MVP)

- Detect contradictions between agents.
- Separate facts, user claims, model assumptions, and suggestions.
- Attach evidence or verification status to material claims.
- Identify unresolved uncertainty.
- Apply medical, legal, financial, physical-safety, and emergency boundaries.
- Require explicit human approval where appropriate.

### 5. Immediate Action Board — IMPLEMENTED

The final user-facing artifact must contain:

- **Do now**
- **Do next**
- **Prepare**
- **Avoid**
- **Escalate to a human**

It must remain concise, prioritized, actionable, and honest about uncertainty.

### 6. New Build Week UI — IMPLEMENTED (person-centered default route)

- Restores the cinematic neon ring as the central action: tap to speak, see live
  partial transcription, and auto-start the plan when speech ends.
- Requests microphone permission only after the person's tap; typing and all
  preference chips remain optional fallbacks.
- Captures present capacity, desired support style, resources, and privacy boundaries.
- Leads with one capacity-aware **Next Kindest Step**, not an operations dashboard.
- Allows “This feels manageable”, “This is too much”, and “I need a different way”.
- Keeps Situation Model, generated team, execution trace, and critic available as
  expandable proof.
- Shows effort, personal fit, consent, and blocked-step alternatives.

### 7. New evaluations and tests — IMPLEMENTED

- Complex travel/document/account-loss scenario.
- Mixed family/work/logistics scenario.
- Medical or legal boundary scenario requiring escalation.
- Conflicting-agent recommendation scenario.
- Missing-evidence and timeout scenario.
- Determinism and schema-validation tests around structured model outputs.
- Human-boundary preservation across plan revisions.
- Very-low-capacity first-step evaluation.
- Mandatory human approval for external contact.

### 8. Human Agency Contract and Living Plan — IMPLEMENTED

- Typed `HumanContext`: capacity, support mode, autonomy, accessibility,
  communication preferences, privacy boundaries, trusted support, priorities.
- Human Agency Contract generated or deterministically constructed before the team architecture.
- Deterministic invariants make explicit human boundaries stronger than model
  recommendations.
- Capacity-aware Next Kindest Step with pause rights and an alternative route.
- `POST /build-week/adapt` rebuilds the plan after feedback.
- Revision metadata records acknowledged feedback and preserved boundaries.
- “Too much” forces a first step possible in under two minutes.

### 9. Human-centered generated-image film — IMPLEMENTED

- Ten photorealistic, continuity-matched cinematic scenes generated for the
  Build Week story; no UI screenshots used as primary imagery.
- Same protagonist, wardrobe, station environment, and cyan-violet ring motif.
- Titles composited locally for sharp typography rather than generated inside
  the images.
- 76.7-second 1080p/30 H.264 master with cross-dissolves, controlled camera
  motion, English neural voiceover, AAC stereo audio, and web fast-start.
- Final master:
  `docs/demo_video/notalone_openai_build_week_human_film_vo.mp4`.
- Sources, final frames, renderer, and machine-readable manifest are archived
  for reproducibility.

## Intended Build Week architecture

```text
Unstructured Human Situation
        ↓
Trace-attributed Situation Model or deterministic fallback
        ↓
Human Agency Contract
  (capacity · consent · boundaries · preferences)
        ↓
Trace-attributed Swarm Architect or deterministic fallback
        ↓
Generated Agents and Subagents
        ↓
Runtime Swarm Orchestrator
        ↓
Critic and Verification Layer
        ↓
Immediate Action Board
        ↓
Next Kindest Step
        ↕
Human Feedback → Living Plan Revision
```

## Person-centered product scope

The Build Week experience is designed around the person, not hardware control.

### Primary inputs

- free-form text;
- voice;
- photos and personal documents;
- optional wearable context explicitly shared by the user.

### Primary situation domains

- travel and lost documents;
- family and caregiving coordination;
- work and personal logistics;
- account access and financial-administration problems;
- health-related organization with professional escalation;
- urgent personal situations with explicit human control.

### Excluded from the Build Week primary experience

- drone navigation;
- robot operation;
- vehicle guidance or control;
- autonomous appliance actuation.

Existing drone, robot, and vehicle modules remain in the repository as part of the pre-Build Week baseline. They must not appear in the Build Week main UI, demo narrative, generated example organization, or submission claims.

## Original GPT-5.6 design intent and current runtime truth

The original design intended GPT-5.6 to perform these stages; the current application executes them with the trace-attributed provider model or deterministic fallback:

1. interpret ambiguous human situations;
2. extract goals, risks, constraints, resources, and missing information;
3. dynamically define the required agent organization;
4. generate specialized agent and subagent roles;
5. reconcile competing recommendations;
6. distinguish evidence, assumptions, and unresolved uncertainty;
7. produce a prioritized and actionable response.

Any model contribution must be visible in core orchestration artifacts and confirmed by the execution trace, not inferred from final prose.

## How we collaborate with Codex

Codex is used during Build Week to:

- inspect and understand the inherited architecture;
- design the new typed situation and organization schemas;
- implement the dynamic swarm planner and orchestration flow;
- create tests for generation, conflicts, timeouts, and failure handling;
- integrate the provider-neutral structured Responses client;
- diagnose runtime and UI issues;
- improve setup and judge-testing instructions.

Human-led decisions include:

- boundaries between assistance and professional advice;
- escalation behavior;
- evidence and uncertainty representation;
- the final user experience;
- actions requiring explicit human approval.

## Evidence log

Add one row for every meaningful Build Week change. Never backfill invented commit IDs or session IDs.

| Date (UTC) | Commit | Codex session / feedback ID | Files or feature | Verification | Status |
|---|---|---|---|---|---|
| 2026-07-13 | `8b70d0c` (initial snapshot) | `019f5d92-1d08-75d3-a69d-74a38baa13f3` | Baseline hashes, Build Week development record, Git initialized | Existing backend baseline: 142 tests passed | Baseline captured before implementation via SHA-256 manifest |
| 2026-07-13 | `8b70d0c` | `019f5d92-1d08-75d3-a69d-74a38baa13f3` | Build Week namespace, GPT-5.6 structured client, Situation Model, Dynamic Swarm Architect, critic, Immediate Action Board | Backend milestone: 147 tests passed | Implemented |
| 2026-07-13 | `8b70d0c` | `019f5d92-1d08-75d3-a69d-74a38baa13f3` | Person-centered Flutter default experience; drone, robot and vehicle absent from primary UI | `flutter analyze lib test`: clean; widget test passed | Implemented |
| 2026-07-13 | `8b70d0c` | `019f5d92-1d08-75d3-a69d-74a38baa13f3` | Independent agent/subagent requests, dependency waves, concurrency, retry, hybrid fallback, execution trace, claim ledger | Build Week evaluations: 13 passed | Implemented |
| 2026-07-13 | `8b70d0c` | `019f5d92-1d08-75d3-a69d-74a38baa13f3` | Full regression after independent runtime and safety invariants | Backend: 155 passed; Flutter analyze clean; widget test passed; web build passed | Verified |
| 2026-07-13 | `536717b` | `019f5d92-1d08-75d3-a69d-74a38baa13f3` | Human Agency Contract, deterministic boundary invariants, Next Kindest Step, Living Plan adaptation API, human-first Flutter flow | Backend: 161 passed; Build Week evaluations: 18 passed; Flutter analyze clean; widget test passed; web build passed; visual responsive smoke check | Verified |
| 2026-07-14 | final development snapshot | `019f5d92-1d08-75d3-a69d-74a38baa13f3` | Runtime reliability and claim audit: transient HTTP retry, bounded backoff, Groq concurrency limit, incomplete-response handling, request counts, safe diagnostics, trace-derived UI labels, Vercel/no-secret validation | Backend: 166 passed; focused Build Week: 24 passed; Vercel import and fallback endpoints passed; Flutter analyze clean; 1 widget test passed; web build passed | Verified locally; live model API not called |

## Required evidence before submission

- [x] Identify or initialize the correct Git repository.
- [x] Add an open-source project license.
- [x] Record the primary Codex `/feedback` Session ID: `019f5d92-1d08-75d3-a69d-74a38baa13f3`.
- [ ] Create a pre-extension baseline commit or immutable archive.
- [ ] Commit each Build Week feature in reviewable increments.
- [ ] Save trace-confirmed model request/response evidence with secrets and personal data removed.
- [ ] Save test and evaluation outputs.
- [ ] Add dated screenshots of the new UI.
- [ ] Produce a public YouTube demo under three minutes with voiceover.
- [ ] Ensure the README explains what was inherited and what was built during Build Week.
- [ ] Provide free judge access and English setup/testing instructions.

## Submission integrity rules

1. Do not claim inherited functionality as Build Week work.
2. Do not claim dynamic agents if roles are selected only from a fixed scenario mapping.
3. Do not claim verification unless evidence status is visible and tested.
4. Do not expose API keys, private user data, or full model chain-of-thought.
5. Do not present assistance as medical, legal, financial, or emergency professional advice.
6. Keep high-risk actions human-gated.

## Pre-submission hardening audit ? 2026-07-14

### Attribution decision

GPT-5.6 was used through this Codex engineering session for development. The
application runtime remains a separate claim. Its current target configuration
is Groq with openai/gpt-oss-120b, and the safe no-key path is deterministic
fallback. Only trace-confirmed model execution may be called live. Groq and
GPT-OSS must never be described as GPT-5.6.

### Reliability changes

- strict JSON Schema conversion retained and tested;
- reasoning items ignored during output extraction;
- incomplete Responses API results rejected explicitly;
- transient 429/5xx and transport failures receive bounded retry/backoff;
- Groq defaults to one concurrent model request to reduce rate-limit bursts;
- outbound HTTP attempts are counted, including retries;
- diagnostic codes omit API keys and private prompts;
- UI labels come from provider, architect_model, and execution_mode;
- deterministic safety and human-agency invariants were not weakened.

### Verification evidence

- python -m pytest tests -q: **166 passed**, one Starlette/httpx deprecation warning;
- focused Build Week/client suite: **24 passed**, same warning;
- Vercel api.index import: passed;
- health, dynamic-swarm, and adapt with an explicitly empty key: HTTP 200,
  deterministic fallback, privacy boundary preserved;
- dart format --output=none --set-exit-if-changed: clean after formatting;
- flutter analyze: no issues;
- flutter test: **1 passed**;
- flutter build web with a hosted API URL define: passed.

No paid/live model call, authentication, deployment, commit, push, or external
resource creation was performed.

