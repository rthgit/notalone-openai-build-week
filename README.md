# NotAlone — A Dynamic AI Swarm for Human Situations

> Your situation. Your boundaries. A plan built around you.

NotAlone turns a complex human situation into one manageable, reversible next
step. Before planning, it creates a Human Agency Contract from the person's
capacity, support preferences, privacy boundaries, and consent. It then builds
the smallest useful team of agents for that exact need, challenges uncertain
claims, and adapts the plan when the person says, “This is too much.”

## Live demo

- App: https://web-nine-wheat-83.vercel.app
- API health: https://backend-mu-rose-49.vercel.app/build-week/health
- Track: **Apps for Your Life**
- License: **MIT**

## What is included

- Human Agency Contract and privacy invariants
- Dynamic Situation Model and situation-specific agents/subagents
- Independent execution events with honest provider/fallback attribution
- Critic, uncertainty ledger, and Next Kindest Step
- Living Plan adaptation that preserves explicit boundaries
- Flutter voice-first experience with the NotAlone neon ring
- Deterministic fallback when no model API key is configured
- FastAPI and Flutter tests plus Vercel configuration

## Runtime honesty

GPT-5.6 through Codex contributed to development during Build Week. That is
separate from the application runtime. The hosted runtime target is Groq with
`openai/gpt-oss-120b`; only trace-confirmed execution is labeled live. The app
remains usable in visibly labeled deterministic fallback.

No automatic emergency call, third-party contact, location sharing, or other
external action occurs without explicit human approval.

## Run locally

### Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Without an API key the backend intentionally uses deterministic fallback. For
the hosted Groq target, copy `.env.example` to `.env` and configure it locally;
never commit secrets.

### Frontend

```powershell
cd frontend
flutter pub get
flutter run -d web-server --web-hostname 127.0.0.1 --web-port 8080 `
  --dart-define=OBSERVER_API_URL=http://127.0.0.1:8001
```

## Verify

```powershell
cd backend
python -m pytest tests -q

cd ..\frontend
flutter analyze
flutter test
flutter build web `
  --dart-define=OBSERVER_API_URL=https://backend-mu-rose-49.vercel.app
```

## Judge flow

1. Open the public demo or load the demo situation.
2. Confirm **Do not contact anyone** in the Human Agency Contract.
3. Select **Build around me**.
4. Review the single Next Kindest Step.
5. Select **This is too much**.
6. Confirm that the next step becomes smaller and the privacy boundary remains.
7. Expand **How the AI team worked** to inspect execution attribution.

## Roadmap — Permissioned Life Plugins

Future plugins can prepare a trusted-contact handoff, emergency information,
safety-aware map destinations, parked-car memory, journey breadcrumbs,
translation, documents, reminders, and qualified-help handoffs. Every plugin is
off by default, visible when active, time-bounded, exportable, and deletable.
No silent tracking or autonomous external action is part of the roadmap.

Additional implementation and submission evidence is available under `docs/`.
