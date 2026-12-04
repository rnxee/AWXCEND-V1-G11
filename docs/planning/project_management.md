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

> **Rewrite: Gelorenz D. Sta. Ana**

The timeline below comes from the repository history. Each "actual" end date is the date of a tag or merge.

| Work package | Estimate (person-days) | Actual (person-days) | Actual end | Variance and reason |
|---|---|---|---|---|
| WP1 Rebuild core screens (v1.0.0) | **[TEAM INPUT]** | **[TEAM INPUT]** | 2026-09-27 | **[TEAM INPUT]** |
| WP2 Edit/delete, sanctions, legal (v1.0.1) | **[TEAM INPUT]** | **[TEAM INPUT]** | 2026-10-16 | |
| WP3 GPS (v1.0.2) | **[TEAM INPUT]** | **[TEAM INPUT]** | 2026-10-22 | |
| WP4 Offline sync (v1.1.0) | **[TEAM INPUT]** | **[TEAM INPUT]** | 2026-11-17 | |
| WP5 Social fixes, navigation (PRs #7–#11) | **[TEAM INPUT]** | **[TEAM INPUT]** | 2026-11-03 | |
| WP6 Quality gates, About, meals MVVM (PRs #12–#14) | **[TEAM INPUT]** | **[TEAM INPUT]** | 2026-12-03 | |
| WP7 Manuscript, manual tests, UAT | **[TEAM INPUT]** | **[TEAM INPUT]** | **[TEAM INPUT]** | |

> Fill in only the estimates you actually made at the start of each package, for example the estimates in the midterm plan. Do not invent them afterwards. If no estimate was made for a package, write "not estimated" and say so in the variance column. That is an honest and acceptable finding.

**Commit activity** (`git shortlog -sn --all`, 2026-12-03; the same person can appear under two git names):

| Contributor | Commits |
|---|---|
| Renz Angelo S. Priela (both git names) | 39 |
| Gelorenz D. Sta. Ana (both git names) | 26 |
| Jay Marion B. Ubante (Documentation) | **[TEAM INPUT]** |
| Ydonna Pearl B. Quiaño (Documentation) | **[TEAM INPUT]** |

## 3 Risk Register and Review Log

> **Rewrite: Gelorenz D. Sta. Ana**

Probability (P) and impact (I) are each rated 1–5. Exposure = P × I.

| ID | Risk | P | I | Exp. | Response | Owner | Status |
|---|---|---|---|---|---|---|---|
| R-01 | Supabase free-plan limits or a project pause during the demo or UAT | 2 | 5 | 10 | Keep usage low; test the day before; offline mode keeps logging working | **[TEAM INPUT]** | Open |
| R-02 | Pending migrations not deployed before the demo (offline idempotency, GPS notices) | 3 | 4 | 12 | Deploy from `backend/` with `npx supabase db push`, then redeploy the functions; queued records stay safe meanwhile | Backend member | Open |
| R-03 | Password-reset emails not delivered (SMTP) | 3 | 3 | 9 | Brevo SMTP configured; verify end to end; the app accepts a pasted link | **[TEAM INPUT]** | Open |
| R-04 | A team member cannot explain their part at the defence | 2 | 5 | 10 | Each member presents what they built; walk-through rehearsal | All | Open |
| R-05 | UAT participants not available before Dec 10 | 3 | 4 | 12 | Recruit 4 people (1 spare); 20-minute sessions | **[TEAM INPUT]** | Open |
| R-06 | Personal data incident (e.g. leaked key) | 1 | 5 | 5 | Only the publishable key in the client; secrets never committed; breach response under NPC Circular 16-03 (notify within 72 h) | Backend member | Monitored |
| R-07 | Flaky timing test blocks CI near the deadline (D-10) | 2 | 2 | 4 | Rerun; replace wall-clock check with a fake clock | **[TEAM INPUT]** | Open |

**Review log**

| Date | Review | Participants | Outcome |
|---|---|---|---|
| 2026-11-03 | PR reviews #7, #8, #11 (navigation, reports, social) | Renz Angelo S. Priela (author), **[TEAM INPUT]** (reviewer) | Merged |
| 2026-12-03 | PR reviews #12–#14 (quality gates, About, meals MVVM) | Gelorenz D. Sta. Ana (author), **[TEAM INPUT]** (reviewer) | Merged |
| **[TEAM INPUT]** | SRS review against the 29148 checklist | **[TEAM INPUT]** | |
| **[TEAM INPUT]** | Risk review | **[TEAM INPUT]** | |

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
