# Part II — Software Architecture and Design

## 1 Quality Attribute Scenarios

The scenarios state who or what creates the stimulus, which part of AWXCEND receives it, the operating environment, the expected response, and a measurable criterion. They translate the requirements into checks that can be tested or demonstrated at the defence.

| ID | Attribute (ISO/IEC 25010) | Source | Stimulus | Artifact | Environment | Response | Response measure | Req |
|---|---|---|---|---|---|---|---|---|
| QAS-01 | Performance efficiency — time behaviour | Player | Searches "adobo" | Food search (ViewModel → async client → Edge Function) | Normal 4G | Results shown; UI stays responsive (search runs as a task) | Results ≤ 3 s in the median; hard stop at 10 s with a message | FR-08, NFR-01 |
| QAS-02 | Reliability — fault tolerance | Network | Connection drops while a workout is saved | Offline store + sync | Gym basement, airplane mode | Workout saved on the device and uploaded later exactly once | 0 lost, 0 duplicated records over 20 offline saves | FR-07 |
| QAS-03 | Security — integrity | Malicious player | Calls `log-workout` 100 times in a minute with reps = 10 000 | Edge Function + `rateLimit` + validation | Public internet | Out-of-range values refused (400); calls after the limit refused (429) | 0 rows with reps > 300; ≤ 40 accepted in 5 min | NFR-07 |
| QAS-04 | Security — confidentiality | Attacker with the shipped app | Uses the publishable key to write `workout_logs` directly | Postgres RLS + revoked grants | Public internet | Write refused | 100 % of direct writes refused | NFR-10 |
| QAS-05 | Maintainability — modifiability | Developer | Adds a new rule to meal logging | MVVM layers | Development | Rule added in the ViewModel only, with a test and no Flet window | Change touches ≤ 2 files; layer check 0 violations | NFR-13 |
| QAS-06 | Usability — user error protection | Player | Types "150g" in grams | Meal dialog | Phone, 360 px | Field error explains the format; nothing is sent | 0 network calls; message names the fix ("like 150") | FR-09, NFR-04 |
| QAS-07 | Security — privacy | Player | Goes for a 5 km run | GPS tracker | Outdoors, Android | Only distance and time are stored | 0 coordinates in any table or request | NFR-12 |

## 2 Architectural Style Decision

### 2.1 Decision matrix

Weights come from the quality scenarios. Scores run from 1 (poor) to 5 (good).

| Criterion (weight) | A. Monolithic Flet app talking to DB directly | B. **Layered client (MVVM) + serverless backend (Edge Functions)** | C. Client + custom REST server (FastAPI on a VM) |
|---|---|---|---|
| Security: server-side rules, no secrets in client (0.30) | 1 | **5** | 5 |
| Offline tolerance (0.20) | 2 | **4** | 4 |
| Testability without UI (0.20) | 1 | **5** | 4 |
| Cost and operations for a student team (0.20) | 4 | **5** | 2 |
| Reuse of the existing web app's backend (0.10) | 2 | **5** | 1 |
| **Weighted total** | **1.9** | **4.8** | **3.5** |

**Chosen: B.** The layered Flet client and Supabase Edge Functions give the team the strongest combined result. Supabase supplies managed Postgres, Auth, Storage and serverless execution without the operational cost of running a VM. More importantly, the existing backend rules can be reused by both the Flet client and the earlier web application. The Edge Functions keep authorization, validation, rate limits and reward transactions away from the publishable client key, while MVVM keeps client rules testable without opening a Flet window. A custom FastAPI VM would provide similar control but would add deployment and maintenance work that the student team does not need for this project.

### 2.2 Architecture Decision Records

ADRs use the Nygard (2011) format: context, decision, consequences. They are kept in [`adr/`](adr/).

| ADR | Title | Status |
|---|---|---|
| [ADR-001](adr/ADR-001-mvvm-client.md) | MVVM layers in the Flet client | Accepted (meals); in progress (other screens) |
| [ADR-002](adr/ADR-002-offline-first-saves.md) | Offline-first saves with idempotent request ids | Accepted |
| [ADR-003](adr/ADR-003-edge-functions-only-write-path.md) | Edge Functions as the only write path; RLS and revoked grants | Accepted |
| [ADR-004](adr/ADR-004-on-device-pose.md) | On-device pose estimation, pure rep counters | Accepted |

## 3 Diagrams

The diagrams are Mermaid sources in [`diagrams.md`](diagrams.md), which GitHub renders directly. The Word figures are generated from these sources with mermaid-cli, so the source diagrams are the canonical version. The container diagram shows the current MVVM and repository path; SD-1 includes the local queue and `client_request_id`; AD-2 shows the server's moderator/admin decision; and SM-1 shows the consent, permission, filtering, and 100-metre GPS threshold before a run is logged.

| Diagram | Purpose | Requirement(s) |
|---|---|---|
| C4 Level 1 — System context | Players, moderators, AWXCEND, Supabase, USDA, AI endpoint | all |
| C4 Level 2 — Containers | Flet client, Edge Functions, Postgres, Auth, Storage | NFR-07, NFR-10 |
| UML use case | Actors and use cases UC-01 … UC-06 | FR-05 … FR-20 |
| UML class (meals) | View, ViewModel, Repository, FoodApiClient, FoodCache | FR-08 … FR-11 |
| UML activity AD-1 | Log a meal | FR-09 |
| UML activity AD-2 | Sanction from a report | FR-19 |
| UML sequence SD-1 | Log a workout online and offline | FR-05, FR-07 |
| UML sequence SD-2 | Food search with cache fallback | FR-08, NFR-01 |
| UML state machine SM-1 | GPS run | FR-13, FR-14 |
| ER diagram | Core tables | §3.5 |

## 4 Design Patterns

> **Rewrite: Gelorenz D. Sta. Ana**

| Pattern (GoF / architectural) | Where | Why |
|---|---|---|
| **Observer** (GoF) | `MealViewModel.subscribe(callback)`: the view registers `redraw`, and the ViewModel notifies after every state change | The ViewModel never imports Flet, and the view redraws only when state changes |
| **Repository** (Fowler, PoEAA) | `data/meal_repository.py` | One place decides server vs. device storage; ViewModels don't know which |
| **Adapter** (GoF) | `services/food_api.py` turns httpx responses and errors into `FoodApiError(message, kind)` and plain dicts | ViewModel stays independent of the HTTP library |
| **Factory Method** (GoF) | `create_meal_viewmodel(app)`; `FoodApiClient.for_api(api)` | Wiring lives in one place; tests build the same objects with fakes |
| **State** (GoF, as a state machine) | `pose/counters.py` rep counters (top → bottom → top with hysteresis); GPS tracker states | Removes double counting and makes transitions testable |
| **Strategy** (GoF) | `pose/counters.py`: each exercise is an `Exercise` with its own reading function (`_squat`, `_pushup`, `_lunge`, `_curl`); `RepCounter` runs whichever one it is given | New exercise = new reading function, no change to the counter or the camera loop |
| **Command + idempotency key** | Offline queue entries carry a `request_id`; the server ignores a repeated id | Safe retries (FR-07) |

## 5 Contracts and Security

**Interface contracts (design by contract).** Each operation states what it needs (pre), what it promises (post), and what always stays true (invariant).

| Operation | Pre | Post | Invariant |
|---|---|---|---|
| `WorkoutViewModel.prepare_log(...)` | A known exercise is selected; rep workouts provide whole-number sets and reps, while timed workouts provide minutes and seconds | Returns a validated server-shaped payload or a user-readable error without making a network call | Sets 1–20, reps 1–300, weight 0–500 kg and duration 1–21 600 s remain within the client rule boundary |
| `WorkoutRepository.add(body)` | The payload has passed ViewModel validation | A signed-in save is placed in the account-scoped local store and then synchronized when possible; an unauthenticated save uses `log-workout` directly | The server remains authoritative for XP and a queued record keeps its `client_request_id` |
| `MealViewModel.log_meal(item, grams_text, period)` | a food item is selected; returns `(False, message)` without calling the repository if `validate_grams(grams_text)` fails | A meal is stored on the server or the device; state message set; observers notified | `today_totals` equals the sum of today's logs |
| `MealRepository.add(body)` | `body` holds the food, `weight_g` 1–5000 and the period | Returns `("online" \| "synced" \| "local", gold \| None)` | A signed-in user's meal is written to the device before any network call |
| `FoodApiClient.search(q)` | `len(q.strip()) ≥ 2`; session token present | List of foods, or raises `FoodApiError` with kind `timeout`, `offline`, `http` or `bad_response` | At most 1 token refresh per call |
| Edge Function `log-workout` | Valid JWT, not banned; a rep request has sets 1–20 and reps 1–300, or a cardio request has duration 1–21 600; weight is 0–500 kg when present | One workout row is produced and progression is updated in one transaction | A repeated `client_request_id` is handled by the offline-sync boundary without a second row or reward |

**Security design (mapped to OWASP Top 10:2025).**

| Risk | Control in AWXCEND |
|---|---|
| A01 Broken Access Control | RLS on every table; direct writes revoked; Edge Functions check the user, role permissions (`_shared/permissions.ts`) and sanctions (`_shared/auth.ts`) |
| A02 Security Misconfiguration | New DB functions must `REVOKE EXECUTE`; only the publishable key ships; `config.toml` sets password length ≥ 8 |
| A03 Software Supply Chain Failures | Exact version pins in `requirements.txt`; CI installs pinned versions |
| A04 Cryptographic Failures | TLS for every call; Supabase Auth hashes passwords (bcrypt); no secrets in the repo |
| A05 Injection | Parameterised SQL in the client cache (TC-58); Postgres functions use parameters; text cleaned server-side (`cleanText`) |
| A07 Authentication Failures | 1 h JWT with refresh rotation; failed refresh signs out; bans end sessions |
| A09 Logging & Alerting Failures | Client log (`awxcend.log`, rotating) records failures by path only; admin audit log on the server |
| A10 Mishandling of Exceptional Conditions | Every network failure maps to a readable message (NFR-04); damaged storage is ignored (NFR-11) |
| Abuse / DoS | Per-user rate limits on every write function (Part I §3.8) |

## 6 Layer Check Output

> **Rewrite: Gelorenz D. Sta. Ana**

`tools/check_layers.py` enforces the MVVM allowed map below.

| Layer | May import |
|---|---|
| views | viewmodels, ui |
| viewmodels | data, services |
| data | api |

The tool runs in CI on every push. The output for this release is in [`docs/evidence/check_layers.txt`](../evidence/check_layers.txt):

```
Layer check: views -> viewmodels -> data/services
  DEBT      src/views/account.py: imports api (legacy screen, not yet MVVM)
  ... (16 legacy imports, one per older screen)
0 violation(s), 16 legacy import(s) recorded as technical debt
```

The first run found **3 real violations**:
- the meal ViewModel imported the backend client to catch `ApiError`;
- the Food view built the repository and the API client itself.

Both were fixed:
- The data layer now exports `RepositoryError`.
- Wiring moved to `create_meal_viewmodel()` in the ViewModel layer.

After the fix the check reports 0 violations. The 16 older screens that still call `api` directly are recorded as technical debt (Part IV §4, TD-1). They are not hidden.

## Summary

AWXCEND uses a layered MVVM client over Supabase Edge Functions and PostgreSQL. We chose this design because the app must keep working through weak connectivity while still keeping rewards, permissions and moderation decisions authoritative on the server.
- Views render controls and forward user actions to ViewModels; repositories own the API and local-storage boundary.
- Signed-in workout and meal saves enter the account-scoped local queue before synchronization, and the same `client_request_id` makes retries idempotent.
- Edge Functions verify the JWT, enforce sanctions and rate limits, validate input, and use service-role database transactions; RLS and revoked public grants prevent direct client writes.
- Seven quality scenarios connect the architecture to measurable requirements, while CI checks tests, coverage and layer violations.
- ADR-002 and ADR-003 record the offline-sync and server-write-path decisions; the remaining ADRs document MVVM and on-device pose processing.
