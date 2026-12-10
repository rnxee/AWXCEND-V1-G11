# Part IV — Software Project Management

## 1 Release Plan

> **Rewrite: Gelorenz D. Sta. Ana**

Versions follow Semantic Versioning 2.0.0. Changes are recorded in [`CHANGELOG.md`](../../CHANGELOG.md) in the Keep a Changelog format.

| Release | Date | Content | Requirements |
|---|---|---|---|
| v1.0.0 | 2026-09-27 | Python + Flet rebuild of the web app: sign-up and login, workout logging with XP and ranks, food, Gymunnity, camera rep counting, Windows + Android builds | FR-02, FR-05, FR-08–FR-10, FR-12, FR-15–FR-17 |
| v1.0.1 | 2026-10-16 | Moderation sanctions; account and privacy tools (export, hide, delete, report a problem); routines, plan, missions, shop; delete a workout within 24 h or a meal; forgot-password fix | FR-03, FR-06, FR-18, FR-19, FR-20, FR-22, FR-23 |
| v1.0.2 | 2026-10-22 | GPS runs and walks; edit/delete own messages; edit workouts and meals; Terms, Privacy and Cookie Policy with 18+ sign-up; typing fix (D-01) | FR-01, FR-11, FR-13–FR-15, FR-21, NFR-12 |
| v1.1.0 | 2026-11-17 | Offline mode with sync; multi-image posts, post editing, nested comments; report attachments; Android back button; friend-request cancel | FR-07, FR-16–FR-18, NFR-05, NFR-11 |
| **v1.2.0** (planned) | **by 2026-12-10** | Quality gates (lint, CI with coverage, pins, logging); About screen; meals and food search on MVVM with an async client and SQLite cache; layer and traceability checks | FR-08 (cache), FR-25, NFR-01, NFR-08, NFR-09, NFR-13 |
| Next (after the course) | — | Move the remaining 16 screens to MVVM (TD-1); fake-clock stream test (D-10) | NFR-13 |

**Release checklist for v1.2.0:**
1. Bump the version in `pyproject.toml` and `src/app_info.py`. They must match: TC-48 checks this.
2. Move the CHANGELOG "Unreleased" section under 1.2.0.
3. CI is green.
4. Build the Windows zip and the Android APK.
5. Create an annotated tag `v1.2.0` and publish the GitHub release with `SHA256SUMS`.

## 2 Estimates vs Actual

Technique: Function Points converted to size, then Basic COCOMO (organic) for effort, computed with `tools/pm_toolkit.py`. The team did not estimate at the start, so this estimate was made afterwards (2026-12-11) from the 27 functional requirements of v1.2.0. It is labelled retrospective. Inputs: [function_points.json](function_points.json); full output: [pm_toolkit_output.txt](pm_toolkit_output.txt).

| Measure | Estimate (FP + COCOMO) | Actual (Git history, tag v1.2.0) | Difference and reason |
|---|---|---|---|
| Size | 10.2 KLOC (226.7 AFP at 45 LOC/FP) | 6.1 KLOC Python in `src/` (non-blank, non-comment) plus 7.2 KLOC TypeScript Edge Functions | Python client 40% smaller: Flet and libraries do much of the work, so 45 LOC/FP is too high for Python. Most Edge Functions were reused from the GymApp web app |
| Effort | 27.5 person-months (4,179 h) | Not tracked in hours. 91 commits on 15 developer-days (Gelorenz 8, Renz 7); documentation work by Jay and Ydonna is not in Git | Far below the estimate: reused backend, AI coding assistants, and COCOMO 81 is calibrated on 1970s projects. Commit days undercount real work (batched commits) |
| Duration | 8.8 months, average staff 3.1 | 2.3 months (70 days), 2 developers plus 2 documentation members | The course deadline fixed the duration, so scope was cut to fit |
| Lesson | | | Next time: PERT estimate per work package before starting, and an hours log per member |

Actual timeline per work package (dates of tags or merges; no per-package estimate was made):

| Work package | Actual end |
|---|---|
| WP1 Rebuild core screens (v1.0.0) | 2026-09-27 |
| WP2 Edit/delete, sanctions, legal (v1.0.1) | 2026-10-16 |
| WP3 GPS (v1.0.2) | 2026-10-22 |
| WP5 Social fixes, navigation (PRs #7–#11) | 2026-11-03 |
| WP4 Offline sync (v1.1.0) | 2026-11-17 |
| WP6 Quality gates, About, meals MVVM (PRs #12–#14) | 2026-12-03 |
| WP7 Manuscript, manual tests, UAT, CS 3110 package | 2026-12-11 |

## 3 Risk Register and Review Log

> **Rewrite: Gelorenz D. Sta. Ana**

Probability (P) and impact (I) are each rated 1–5. Exposure = P × I. Scores and risk exposure in hours: `python tools/pm_toolkit.py risk docs/planning/risks.csv` (output in [pm_toolkit_output.txt](pm_toolkit_output.txt)).

| ID | Risk | P | I | Exp. | Response | Owner | Status |
|---|---|---|---|---|---|---|---|
| R-01 | Supabase free-plan limits or a project pause during the demo or UAT | 2 | 5 | 10 | Keep usage low; test the day before; offline mode keeps logging working | Renz Angelo S. Priela | Open |
| R-02 | Pending migrations not deployed before the demo (offline idempotency, GPS notices) | 3 | 4 | 12 | Deploy from `backend/` with `npx supabase db push`, then redeploy the functions; queued records stay safe meanwhile | Backend member | Open |
| R-03 | Password-reset emails not delivered (SMTP) | 3 | 3 | 9 | Brevo SMTP configured; verify end to end; the app accepts a pasted link | Gelorenz D. Sta. Ana | Open |
| R-04 | A team member cannot explain their part in the video | 2 | 5 | 10 | Each member presents what they built; walk-through rehearsal | All | Open |
| R-05 | UAT participants not available before Dec 10 | 3 | 4 | 12 | Recruit 4 people (1 spare); 20-minute sessions | Jay Marion B. Ubante, Ydonna Pearl B. Quiaño | Closed (UAT done with 3 users) |
| R-06 | Personal data incident (e.g. leaked key) | 1 | 5 | 5 | Only the publishable key in the client; secrets never committed; breach response under NPC Circular 16-03 (notify within 72 h) | Backend member | Monitored |
| R-07 | Flaky timing test blocks CI near the deadline (D-10) | 2 | 2 | 4 | Rerun; replace wall-clock check with a fake clock | Gelorenz D. Sta. Ana | Open |

**Review log**

| Date | Review | Participants | Outcome |
|---|---|---|---|
| 2026-11-03 | PR reviews #7, #8, #11 (navigation, reports, social) | Renz Angelo S. Priela (author), Gelorenz D. Sta. Ana (reviewer) | Merged |
| 2026-12-03 | PR reviews #12–#14 (quality gates, About, meals MVVM) | Gelorenz D. Sta. Ana (author), Renz Angelo S. Priela (reviewer) | Merged |
| 2026-12-07 | SRS review against the 29148 checklist (Appendix C) | Gelorenz D. Sta. Ana | Done |
| Ongoing (not dated) | Risk review | Gelorenz D. Sta. Ana, Renz Angelo S. Priela | Informal: risks discussed whenever a problem came up |

## 4 Change Control and Technical Debt

> **Rewrite: Gelorenz D. Sta. Ana**

**Change control process**
1. Every change starts from an issue or a requirement ID.
2. Work happens on a branch: `feat/…`, `fix/…`, `chore/…` or `docs/…`.
3. A pull request into `main` runs CI: lint, tests with coverage, the layer check, the traceability check and the server rule tests.
4. Another member reviews and approves the pull request before it is merged.
5. User-visible changes go into `CHANGELOG.md`.
6. A requirement change updates `requirements.csv`, `test_cases.csv` and this SRS in the same pull request. `trace_check.py` fails if they disagree.

**Change requests during the project**

| CR | Date | Change | Reason | Impact | Decision |
|---|---|---|---|---|---|
| CR-01 | 2026-10 | Add GPS runs and walks | Team decision: cardio was the main gap in the feature set | New FR-13, FR-14, NFR-12; new legal versions | Approved (v1.0.2) |
| CR-02 | 2026-10 | Moderation sanctions instead of delete-only | Need to stop repeat abusers | FR-19, new table, ban check in every function | Approved (v1.0.1) |
| CR-03 | 2026-10 | Offline-first saves | Data lost in gyms with weak signal | FR-07, migration, sync UI | Approved (v1.1.0) |
| CR-04 | 2026-12 | MVVM refactor of meals; async food client; SQLite cache | Course requirements (CCCS 106 R3, API option); testability | ADR-001; NFR-01, NFR-09, NFR-13 | Approved (v1.2.0) |

**Technical debt register**

| ID | Debt | Where | Interest (cost of leaving it) | Plan |
|---|---|---|---|---|
| TD-1 | 16 older screens call the backend directly (no ViewModel) | `src/views/*.py` except `food.py`, `about.py` | Low coverage (11–52 % on those screens); logic only testable through Flet | One screen per week after the course, starting with `train.py` and `social.py` |
| TD-2 | `social.py` is 987 lines | `src/views/social.py` | Hard to review; merge conflicts | Split into feed, chat, friends, DMs during TD-1 |
| TD-3 | Each Edge Function bundles its own copy of `_shared/` | `backend/supabase/functions` | Forgetting to redeploy one leaves old rules live | Deploy script that redeploys all; checklist in README |
| TD-4 | Flaky wall-clock stream test | `tests/test_stream.py` | Random CI failures | Fake clock (D-10) |
| TD-5 | Workout limits have no automated server test | `log-workout` | Regression risk | Extract the limits into `_shared` and add a Node test (MTC-06 meanwhile) |

## Summary

> **Rewrite: Gelorenz D. Sta. Ana**

AWXCEND shipped four releases in about seven weeks, with a fifth (v1.2.0) planned for the deadline.
- Every change goes through a branch, a pull request and CI.
- Requirement changes are checked automatically for traceability.
- The largest remaining risks are deployment (pending migrations) and UAT scheduling.
- The largest debt is the 16 older screens still to move to MVVM. It is measured on every CI run, so it cannot grow unnoticed.
