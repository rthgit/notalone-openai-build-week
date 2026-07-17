# OpenAI Build Week Submission — NotAlone

## Submission metadata

- **Category:** Apps for Your Life
- **Title:** NotAlone — A Dynamic AI Swarm for Human Situations
- **Tagline:** Your situation. Your boundaries. A plan built around you.
- **Repository:** `https://github.com/rthgit/notalone-openai-build-week`
- **Public demo:** `https://web-nine-wheat-83.vercel.app`
- **YouTube video (<3 min):** add the final public YouTube URL in Devpost
- **License:** MIT
- **Primary Codex `/feedback` Session ID:** `019f5d92-1d08-75d3-a69d-74a38baa13f3`

## Short description

NotAlone turns complex human situations into coordinated action while keeping
the person in control. It creates a Human Agency Contract, models goals, risks,
constraints and uncertainty, designs a temporary team of specialized agents,
and returns one reversible Next Kindest Step plus a transparent action board.

The application runtime is provider-neutral. The current target is Groq with
openai/gpt-oss-120b, with deterministic fallback when no model key is present.
Only trace-confirmed model execution is labeled live; Groq and GPT-OSS are never
presented as GPT-5.6. GPT-5.6 contributed through the Codex development session,
which is a separate development-time claim.

## The problem

Real human situations rarely fit one category. Losing a phone and documents
while abroad can simultaneously involve personal safety, identity, travel,
money, deadlines, family, and incomplete information. Generic assistants often
produce one long answer without showing what is known, assumed, contradictory,
or professionally sensitive.

## The solution

NotAlone creates the organization required by the situation:

1. **Human Agency Contract** — records the person's current capacity, preferred
   support style, privacy limits, trusted support, autonomy level, and right to
   pause, decline, or change direction.
2. **Situation Model** — goals, urgency, risks, constraints, resources, missing
   information, facts, user claims, and assumptions.
3. **Dynamic Swarm Architect** — generates the smallest useful set of agents and
   subagents, their objectives, dependencies, evidence requirements, stop
   conditions, and professional boundaries.
4. **Independent Runtime** — executes each generated agent and subagent through
   separate trace-attributed model requests, with dependency waves, provider-aware concurrency, bounded retry,
   and per-agent fallback.
5. **Critic and Verification** — identifies contradictions and maintains a claim
   ledger separating verified facts, user claims, assumptions, recommendations,
   and unresolved uncertainty.
6. **Next Kindest Step** — leads with one reversible action sized to the
   person's current cognitive and practical capacity.
7. **Living Plan** — `/build-week/adapt` rebuilds the organization after human
   feedback while deterministic invariants preserve explicit boundaries.

## What was built during OpenAI Build Week

The project had a pre-existing NotAlone foundation before July 13, 2026. Build
Week work is isolated under `backend/app/build_week/` and the new Flutter
experience under `frontend/lib/features/build_week/`.

New Build Week functionality:

- provider-neutral structured Responses API client;
- typed Dynamic Situation Model;
- trace-attributed Dynamic Swarm Architect;
- generated person-centered agent and subagent specifications;
- independent agent/subagent model calls;
- dependency waves and concurrent execution;
- bounded retry and hybrid fallback;
- replayable execution events with attempts, duration, status, and mode;
- critic safety invariants and claim provenance ledger;
- typed Human Agency Contract;
- central neon voice ring with live partial transcription and automatic plan
  start after the person stops speaking;
- capacity-aware Next Kindest Step;
- Living Plan adaptation endpoint and revision history;
- deterministic enforcement of privacy boundaries and approval for external
  contact;
- Immediate Action Board;
- person-centered Flutter experience led by one manageable step instead of an
  AI operations dashboard;
- Build Week-specific tests and evaluation scenarios.

See:

- [`BUILD_WEEK_CHANGELOG.md`](BUILD_WEEK_CHANGELOG.md)
- [`evidence/BUILD_WEEK_BASELINE_2026-07-13.md`](evidence/BUILD_WEEK_BASELINE_2026-07-13.md)

## Development-time model and runtime attribution

GPT-5.6 was used through Codex during Build Week to inspect the inherited code,
reason about architecture and safety, implement fixes, create tests, and update
the submission evidence. This does not establish that GPT-5.6 ran inside the
application.

At runtime, the configured model API may perform the Situation Model, Agency
Contract, Swarm Architect, independent agent work, critic, action board, and
adaptation stages. Every response records provider, model, execution mode,
request count, fallback count, and per-agent events. A trace may report:

- openai_gpt_5_6 only for the exact OpenAI provider/model combination;
- groq for trace-confirmed Groq execution;
- openai_compatible for another compatible provider;
- hybrid_fallback when only part of the pipeline used the model API;
- deterministic_fallback when no model stage completed.

The current runtime target is Groq openai/gpt-oss-120b. No live model call was
made during the July 14 hardening audit, so only deterministic fallback was
verified end-to-end in that session.

## How we collaborated with Codex

Codex and GPT-5.6 contributed a substantive engineering session: repository and
claim audit; runtime failure analysis; strict schema and output extraction
review; bounded 429/5xx retry; Groq-aware concurrency; incomplete-response and
safe-diagnostic handling; accurate HTTP attempt counts; trace-derived Flutter
labels; Vercel/no-secret endpoint validation; full backend and frontend
verification; and correction of submission claims.

Human-led decisions remain the product boundaries, professional escalation
rules, consent semantics, privacy constraints, accessibility priorities,
approval points, and any external action.

## Technical architecture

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
Independent Agents and Subagents
  (dependencies · concurrency · retry)
        ↓
Critic + Claim Ledger + Safety Invariants
        ↓
Immediate Action Board
        ↓
Next Kindest Step
        ↕
Human Feedback → Living Plan Revision
```

### Primary API

```http
POST /build-week/dynamic-swarm
Content-Type: application/json

{
  "situation": "I am stranded abroad...",
  "available_resources": ["Internet access", "Trusted person"],
  "human_context": {
    "current_capacity": "limited",
    "support_mode": "one_step_at_a_time",
    "privacy_boundaries": ["Do not contact anyone"]
  },
  "locale": "en"
}
```

The returned plan can be revised without hiding the human trigger:

```http
POST /build-week/adapt

{
  "previous_result": {"...": "full previous result"},
  "feedback": {
    "response": "too_much",
    "message": "I need a smaller next step."
  }
}
```

### Runtime attribution

The response includes provider, architect_model, execution_mode,
model_call_count, fallback_count, stage modes, and one execution event per
agent/subagent. UI labels are derived from these fields. A fallback result is
never labeled as live model execution.

## Setup and Vercel operator handoff

### Local backend

    cd backend
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    copy .env.example .env
    python -m uvicorn app.main:app --host 127.0.0.1 --port 8001

For the current Groq runtime target, set these only in backend/.env locally or
in the Vercel backend project environment:

    OPENAI_API_KEY=<Groq key>
    OPENAI_BASE_URL=https://api.groq.com/openai/v1
    OPENAI_BUILD_WEEK_MODEL=openai/gpt-oss-120b
    OPENAI_BUILD_WEEK_HTTP_RETRIES=2
    OPENAI_BUILD_WEEK_MAX_BACKOFF_SECONDS=2
    OPENAI_BUILD_WEEK_MAX_PARALLEL=1

OPENAI_API_KEY is a compatibility variable name; it does not imply that the
provider is OpenAI. If the key is absent, the public demo remains usable in
visibly labeled deterministic fallback.

### Local frontend

    cd frontend\noesis_observer
    flutter pub get
    flutter run -d web-server --web-hostname 127.0.0.1 --web-port 8080 --dart-define=OBSERVER_API_URL=http://127.0.0.1:8001

### Exact Vercel commands for the human operator

Do not run these until the operator is ready to authenticate and create two
Vercel projects.

Backend project:

    cd D:\Noesis\notalone_agent_swarm\backend
    npx vercel link
    npx vercel env add OPENAI_API_KEY preview --sensitive
    npx vercel env add OPENAI_API_KEY production --sensitive
    npx vercel env add OPENAI_BASE_URL preview
    npx vercel env add OPENAI_BASE_URL production
    npx vercel env add OPENAI_BUILD_WEEK_MODEL preview
    npx vercel env add OPENAI_BUILD_WEEK_MODEL production
    npx vercel env add OPENAI_BUILD_WEEK_HTTP_RETRIES preview
    npx vercel env add OPENAI_BUILD_WEEK_HTTP_RETRIES production
    npx vercel env add OPENAI_BUILD_WEEK_MAX_BACKOFF_SECONDS preview
    npx vercel env add OPENAI_BUILD_WEEK_MAX_BACKOFF_SECONDS production
    npx vercel env add OPENAI_BUILD_WEEK_MAX_PARALLEL preview
    npx vercel env add OPENAI_BUILD_WEEK_MAX_PARALLEL production
    npx vercel
    npx vercel --prod

Use the values shown in the Groq block above, entering secrets only at the
interactive prompt. Record the resulting backend URL.

Frontend project, where the API URL is compiled into the Flutter bundle:

    cd D:\Noesis\notalone_agent_swarm\frontend\noesis_observer
    flutter build web --dart-define=OBSERVER_API_URL=https://<backend-project>.vercel.app
    cd build\web
    npx vercel link
    npx vercel
    npx vercel --prod

After each deploy, load the frontend URL directly and via a nested SPA route,
then inspect /build-week/health and one dynamic-swarm result. The backend CORS
regex permits localhost and Vercel preview/production hostnames. No hosted
backend .env file is required; Vercel injects environment variables.

## Judge test

1. Open `http://127.0.0.1:8080`.
2. Tap the central neon voice ring and describe a short test situation; verify
   that partial speech appears live and the plan starts after speech ends.
3. Alternatively, select **Load demo situation** and click **Build around me**.
4. Verify the Human Agency Contract preserves **Do not contact anyone**.
5. Verify the UI leads with one manageable Next Kindest Step.
6. Select **This is too much**.
7. Verify the plan revision increases and the new first step is under two minutes.
8. Verify the privacy boundary survived the revision.
9. Expand **How the AI team worked**.
10. Verify generated agents are situation-specific and execution events show
    separate, honestly attributed model or fallback execution.
11. Verify the critic does not mark unresolved claims as verified.

### Automated verification

```powershell
cd backend
python -m pytest tests -q

cd ..\frontend\noesis_observer
flutter analyze lib test
flutter test
flutter build web
```

Verified locally on July 14, 2026:

- backend: **166 passed** with one Starlette/httpx deprecation warning;
- focused Build Week/client suite: **24 passed**;
- Vercel FastAPI import and no-key health/dynamic-swarm/adapt: passed;
- deterministic privacy boundary preservation: passed;
- Flutter analysis: no issues;
- Flutter widget tests: **1 passed**;
- Flutter web build with hosted API URL define: passed.

## Safety and limitations

- Not medical, legal, financial, or emergency professional advice.
- No automatic emergency calls or third-party contact.
- No drone, robot, vehicle, or appliance control in the Build Week experience.
- No passwords, PINs, recovery codes, or full financial credentials requested.
- High-risk or irreversible actions remain human- or professional-gated.
- External facts remain unverified unless explicit evidence is supplied.
- The current model path targets Groq openai/gpt-oss-120b through compatibility
  environment names; live status requires trace confirmation and fallback is explicit.
- Current stores are in-memory and intended for hackathon demonstration.

## Roadmap — Permissioned Life Plugins

The Build Week experience proves the person-centered planning and approval
model. The next product layer is a plugin system that turns an approved Next
Kindest Step into a prepared real-world handoff:

- **Trusted Contact Plugin:** prepare a message or call for a person selected by
  the user; opening the messaging or phone app always requires approval.
- **Emergency Handoff Plugin:** surface the appropriate emergency number and a
  concise summary of what to say; it never calls automatically.
- **Safety-aware Maps Plugin:** suggest relevant destinations, checkpoints, and
  alternatives, then open the user's map application. Suggestions are not
  presented as guaranteed-safe or as a replacement for official guidance.
- **Parked Car Memory Plugin:** save the car's location, optional photo, parking
  level or zone, timestamp, and automatic deletion time.
- **Journey Breadcrumbs Plugin:** record a route only after opt-in, help the user
  retrace it, and share it only with a specifically approved recipient.
- **Document, Translation, Calendar, and Qualified Help Plugins:** prepare forms,
  messages, reminders, and professional handoffs around the current situation.

Every plugin inherits the Human Agency Contract. Location and journey data are
off by default, visibly active when enabled, time-bounded, exportable, and
deletable. No silent tracking, automatic third-party contact, or autonomous
emergency action is part of the roadmap.
