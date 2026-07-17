# OpenAI Build Week baseline — 2026-07-13

This manifest records selected pre-existing NotAlone files before implementation of the new **Dynamic Human Situation Swarm** extension.

> Limitation: `d:\Noesis\notalone_agent_swarm` was not a Git repository when this baseline was captured. These SHA-256 hashes provide a local integrity snapshot but do not replace dated Git commit history.

## Automated baseline

- Backend verification: `python -m pytest tests -q --tb=no`
- Result: **142 passed**
- Warning: one existing Starlette/httpx deprecation warning

## Selected file hashes

| File | SHA-256 | Last write (UTC) |
|---|---|---|
| `PROGETTO.md` | `BE4715AC69E3079D1F8339C561139BC49AF2F4D2669228DE857F5B9036BFF5AB` | `2026-07-13T16:09:04.1712256Z` |
| `README.md` | `06DF2E85E5208B52AE583719ED9380D4CFBCFE3F7BE0DD3F24727CA6230BCC41` | `2026-07-13T16:09:04.1767485Z` |
| `backend/app/notalone_intake.py` | `45BBBA9C919A88D25EF61DF568F4ECE3C2E24B9128C994518DB7C2B65A2DCF34` | `2026-07-13T14:34:21.9980240Z` |
| `backend/app/agent_swarm/need_router.py` | `791710DCBD912444893057B3703929844F7E8E47280BAF2A87CFEB001AAEBCE5` | `2026-07-13T14:34:22.2195780Z` |
| `backend/app/agent_swarm/swarm_coordinator.py` | `3FA01BEFE5625313CA3ED145100913A907A215496323DFB938B8013A9D62E08D` | `2026-07-13T14:34:22.2261122Z` |
| `frontend/noesis_observer/lib/features/swarm/notalone_live_console_screen.dart` | `BBA2391B954C75A1766C8510859482F405225F5D8C9D2997611A78EEF99E210F` | `2026-07-13T14:34:22.4462055Z` |

## Scope represented by this baseline

- Existing deterministic situation classification and intake.
- Existing situation-driven worker selection.
- Existing swarm coordinator and telemetry.
- Existing Flutter Human / Operator / Proof console.
- Existing safety, mission, emergency, memory, RAG, MCP, and A2A scaffolding.

## Explicitly not present in this baseline

- GPT-5.6 Dynamic Situation Model.
- GPT-5.6-generated agent and subagent organization.
- Runtime execution of generated agent DAGs.
- New critic and verification artifacts separating facts, claims, assumptions, and unresolved uncertainty.
- New Immediate Action Board (`Do now`, `Do next`, `Prepare`, `Avoid`, `Escalate`).
- Build Week-specific UI and evaluations.

