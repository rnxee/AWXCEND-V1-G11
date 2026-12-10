# Part III — Software Testing and Quality Assurance

## 1 Test Plan

> **Rewrite: Jay Marion B. Ubante and Ydonna Pearl B. Quiaño**

The plan follows the IEEE 829 / ISO/IEC/IEEE 29119-3 outline, shortened.

| Item | Plan |
|---|---|
| **Objective** | Show that every requirement in Part I is met, and find defects before the final release |
| **Scope** | Client (`src/`): unit, component and replay tests. Server shared rules (`backend/supabase/functions/_shared`): Node tests. End-to-end behaviour: manual system tests and UAT. **Out of scope:** load testing beyond the rate limits; iOS |
| **Levels** | Unit (pure rules: counters, GPS, validation, ViewModel). Integration (API client with `httpx.MockTransport`, repository with a fake store, SQLite cache on a temp file). System (manual test cases MTC-01 … MTC-06 on the real backend). Acceptance (UAT with 3 users) |
| **Techniques** | Black-box: equivalence partitioning, boundary values, decision tables, state transitions, use cases, error guessing. White-box: statement and branch coverage (`pytest-cov`, `branch = true`) |
| **Environment** | Windows 11 + Python 3.14 locally; Ubuntu + Python 3.12 in GitHub Actions; Android 13 phone for GPS and UI; Supabase project `gwtdcxvfvnyfsvnbgneo` |
| **Entry criteria** | Code builds, ruff clean, the requirement has an ID |
| **Exit criteria** | 100 % of automated tests pass; every requirement traced to ≥ 1 test (`trace_check.py`); 0 open Critical/High defects; layer check 0 violations; UAT task success ≥ 80 % |
| **Tools** | pytest 9.0.3, pytest-cov 7.1.0, ruff 0.16.9, Node test runner, `tools/check_layers.py`, `tools/trace_check.py`, GitHub Actions |
| **Roles** | Test lead and UAT: **[TEAM INPUT]**. Automated tests: Gelorenz D. Sta. Ana, Renz Angelo S. Priela. Manual system tests: **[TEAM INPUT]** |
| **Schedule** | Automated: every push (CI). Manual system tests and UAT: **[TEAM INPUT]** (before Dec 10, 2026) |
| **Risks** | Free-plan backend limits during UAT; GPS testing depends on weather and location; camera tests need a webcam |

## 2 Test Design

> **Rewrite: Jay Marion B. Ubante and Ydonna Pearl B. Quiaño**

### 2.1 Black-box

**Equivalence classes and boundary values: meal amount (FR-09, `validate_grams`).**

| Class | Values | Expected | Test |
|---|---|---|---|
| Empty | `""` | "Enter an amount in grams." | TC-19 |
| Not a number | `"abc"`, `"150g"` | "Amount must be a number, like 150." | TC-19 |
| Below range | `0`, `-5` | "Amount must be between 1 and 5000 g." | TC-19 |
| Lower edge | `1` | Accepted | TC-19 |
| Upper edge | `5000` | Accepted | TC-19 |
| Above range | `5001` | Refused | TC-19 |

**Boundary values for other inputs.**

| Input | Values tested | Rule | Test |
|---|---|---|---|
| Search query | 1 vs 2 characters | Minimum is 2 | TC-18 |
| Chat message | 100 vs 101 words; 500 vs 501 characters | Message limits | TC-32, TC-56 |
| Message edit | 14:59 vs 15:01 after sending | 15-minute edit window | TC-33 |
| Workout delete | under vs over 24 h | 24-hour delete window | TC-11 |
| GPS log | 99 m vs 100 m | Minimum distance logged | TC-29 |
| Sign-up age | 17 vs 18 | Must be 18 or over | TC-02 |

**Decision table: editing or deleting a meal (FR-11, `MealRepository`).**

| Rule | Synced to the server? | Still on the device? | Action | Message |
|---|---|---|---|---|
| R1 | No (has `local_id`) | Yes | Change on device | "Meal updated on this device; it will sync when online." |
| R2 | No | No | None | "That meal is no longer on this device." |
| R3 | Yes | — | Call `edit-meal` / `delete-meal` | "Meal updated." / "Meal deleted." |

Tests: TC-22 (R1, R3), TC-23 (R2).

**State transitions:**
- **GPS run (SM-1):** TC-27 to TC-31 cover Idle → Notice → Permission → Tracking → Review → Logged or Idle.
- **Offline sync:** TC-13 to TC-15 cover pending → failed → retry with backoff → synced.
- **Session:** TC-03, TC-04 and TC-07 cover valid → 401 → refreshed or signed out, and banned → signed out.

### 2.2 White-box

**Coverage from `pytest --cov` with branch coverage** (full output in [`docs/evidence/pytest.txt`](../evidence/pytest.txt); service-layer branch coverage in [`docs/evidence/coverage.txt`](../evidence/coverage.txt)).

| Module | Statements | Branch-aware coverage |
|---|---|---|
| `viewmodels/meal_viewmodel.py` | 146 | 91 % |
| `services/food_api.py` | 51 | 92 % |
| `data/food_cache.py` | 29 | 100 % |
| `data/meal_repository.py` | 55 | 90 % |
| `viewmodels/summary_viewmodel.py` | 74 | 96 % |
| `viewmodels/workout_viewmodel.py` | 164 | 74 % |
| `data/workout_repository.py` | 50 | 79 % |
| `pose/counters.py` | 165 | 97 % |
| `gps.py` | 33 | 100 % |
| `api.py` | 145 | 88 % |
| **Whole client** (`src/`, camera I/O files omitted) | 4 183 | **59 %** |

The meals and summary layers are at 90 % or above; the workout ViewModel and repository are at 74–79 %. Whole-client coverage is held down by the older screens that still mix drawing with logic (`admin.py` 11 %, `profile.py` 12 %, `coach.py` 0 %). Moving them to MVVM (TD-1) is how coverage will rise.

**Mutation check (meals).** Six faults were planted by hand in the meal code, for example:
- `<=` changed to `<` at the 5000 g edge;
- a skipped cache write;
- malformed foods kept in the results.

The tests caught 5 of the 6 at first. The one that survived, a food whose nutrition was not a dictionary, led to a new test case. After that, all 6 were caught.

## 3 Manual System Test Cases

> **Rewrite: Jay Marion B. Ubante and Ydonna Pearl B. Quiaño**

These run on the real backend with a test account. **Results are [TEAM INPUT]**: run each case, then fill in the Actual and Pass/Fail columns, with the tester's name and the date.

| ID | Req | Preconditions | Steps | Expected | Actual | Pass/Fail |
|---|---|---|---|---|---|---|
| <a id="mtc-01"></a>MTC-01 | FR-26 | Signed in; AI endpoint configured; ≥ 3 workouts logged | 1. Open AI coach. 2. Decline the notice. 3. Reopen, accept. 4. Ask for advice | No advice before acceptance; advice mentioning recent training within 30 s after | **[TEAM INPUT]** | |
| <a id="mtc-02"></a>MTC-02 | NFR-06 | Android phone or desktop window at 360 px | Visit every tab and sub-screen; check text contrast with a contrast checker (e.g. WebAIM) on 5 representative screens | No clipped or overlapping controls; contrast ≥ 4.5:1 for body text | **[TEAM INPUT]** | |
| <a id="mtc-03"></a>MTC-03 | NFR-07 | Test account; a script or the app | Send 31 chat messages within 60 s | Messages 1–30 accepted; 31st refused with HTTP 429 and a "slow down" message | **[TEAM INPUT]** | |
| <a id="mtc-04"></a>MTC-04 | NFR-10 | Publishable key from `src/config.py`; a signed-in test user's JWT | `POST /rest/v1/workout_logs` with `{"exercise":"Push-up","reps":999}` | 401/403 or RLS error; no row created | **[TEAM INPUT]** | |
| <a id="mtc-05"></a>MTC-05 | NFR-12 | Android build; network inspector or Supabase table view | 1. Walk 200 m with GPS on. 2. Stop. 3. Inspect the request body and the `workout_logs` row | Only `distance_m` and `duration_seconds`; no coordinates anywhere | **[TEAM INPUT]** | |
| <a id="mtc-06"></a>MTC-06 | FR-05 | Test account | Log Push-up with sets 21, then reps 301, then duration 21 601 s; then 20 / 300 / 21 600 | First three refused with a message; last accepted | **[TEAM INPUT]** | |

## 4 User Acceptance Testing (UAT)

> **Rewrite: Jay Marion B. Ubante and Ydonna Pearl B. Quiaño**

**Participants:** 3 real users, who must not be team members. **[TEAM INPUT]**: names or codes (U1–U3), ages 18+, and whether each one is a beginner or experienced.
**Consent:** each participant signs a short consent form before the session. It says what is recorded (task success, time, comments, no video of faces) and that they may stop at any time.

| Task | Success criterion |
|---|---|
| T1. Sign up and accept the terms | Account created without help |
| T2. Log a workout: 3 × 10 push-ups | Workout appears with XP |
| T3. Search "rice", log 150 g at lunch | Totals update |
| T4. Turn on airplane mode, log a meal, turn it off | Meal syncs; no duplicate |
| T5. Edit the meal to 200 g, then delete it | Both done |
| T6. Send a community chat message | Message visible |

**Results template:**

| User | T1 | T2 | T3 | T4 | T5 | T6 | Time (min) | SUS score | Comments |
|---|---|---|---|---|---|---|---|---|---|
| U1 | **[TEAM INPUT]** | | | | | | | | |
| U2 | | | | | | | | | |
| U3 | | | | | | | | | |

**Acceptance rule:** task success is at least 80 % (15 of 18 tasks) and the mean SUS score is at least 68.

**Use the standard SUS questionnaire.** It has 10 items on a 1–5 scale; Brooke (1996) gives the scoring. Do not use any other set of questions.

## 5 Automated Results

> **Rewrite: Jay Marion B. Ubante and Ydonna Pearl B. Quiaño**

The run below is from 2026-12-03, on branch `docs/cs3110-manuscript`, on Windows 11 with Python 3.14.3. CI on Ubuntu runs the same checks on every push.

| Check | Command | Result |
|---|---|---|
| Lint | `ruff check .` | All checks passed |
| Unit and integration tests | `py -m pytest -q --cov` | **207 passed**, 0 failed (155 test functions, some parametrised) |
| Server rule tests | `node --test backend/supabase/functions/_shared/*.test.ts` | **9 passed**, 0 failed |
| Layer check | `py tools/check_layers.py` | 0 violations, 16 legacy imports recorded |
| Traceability | `py tools/trace_check.py` | 40 requirements → 70 test cases; all trace |

Raw outputs are in [`docs/evidence/`](../evidence/).

## 6 Defect Log

> **Rewrite: Jay Marion B. Ubante and Ydonna Pearl B. Quiaño**

These defects were found during development and testing. They come from the commit history and the team's testing notes.

| ID | Found by | Description | Severity | Req | Fix | Status |
|---|---|---|---|---|---|---|
| D-01 | Team member (manual use) | Typing did nothing in any text field on Android: an input filter rejected every key | Critical | NFR-05 | Filter removed; TC-55 added | Closed |
| D-02 | Manual | Back button exited the app from a sub-tab instead of returning to Home | High | NFR-05 | `681d278`, `06b4e34`; TC-54 | Closed |
| D-03 | Code review | SQLite food cache never closed its connection (file stayed locked on Windows) | Medium | NFR-11 | `_run()` opens, commits and closes per call | Closed |
| D-04 | Mutation check | A food with non-dict nutrition reached the results list | Medium | FR-08 | `parse_results` skips it; test added | Closed |
| D-05 | Layer check | ViewModel imported the backend client; Food view built the repository (3 violations) | Medium | NFR-13 | `RepositoryError` export, `create_meal_viewmodel()` | Closed |
| D-06 | Code review | Post edit lost images when an insert failed | Medium | FR-16 | Rollback on insert failure, `5796887` | Closed |
| D-07 | Build | APK build failed on a non-ASCII character in a cp1252 log | Low | — | UTF-8 build environment | Closed |
| D-08 | Lint | Ruff fix removed an import still in use (`date` in `plan.py`, F821) | Low | — | Import restored before commit | Closed |
| D-09 | Analysis | Offline retry backoff never reaches its 3600 s cap (exponent stops at 8 → 1280 s) | Low | FR-07 | Documented; behaviour acceptable | Open (won't fix) |
| D-10 | Full-suite run with coverage | `test_slow_processing_stays_on_the_newest_frame` failed once (fell 41 frames behind) under machine load; passed on 6 reruns. Timing-dependent (flaky) test | Low | NFR-03 | Planned: measure frame lag against a fake clock instead of wall time | Open |

## 7 Summary Report

> **Rewrite: Jay Marion B. Ubante and Ydonna Pearl B. Quiaño**

| Metric | Value |
|---|---|
| Requirements | 40 (27 functional, 13 non-functional) |
| Test cases | 70: 64 automated, 6 manual |
| Automated pass rate | 100 % (207 + 9 tests) |
| Manual system tests run | **[TEAM INPUT]** / 6 |
| UAT | **[TEAM INPUT]** |
| Defects | 10 found, 8 closed, 1 accepted, 1 open (Low); 0 open Critical/High |
| Coverage | New MVVM layers 90–100 %; whole client 56 % (branch-aware) |

**Exit criteria status:**
- Automated tests, traceability, layer check and defect criteria: **met**.
- Manual system tests and UAT: **pending** until the team runs them.

## 8 Traceability Check

> **Rewrite: Jay Marion B. Ubante and Ydonna Pearl B. Quiaño**

`tools/trace_check.py` reads `requirements.csv` and `test_cases.csv`. It fails CI when any of the following happens:
- a requirement has no test case;
- a test case points to a missing requirement;
- the two files disagree;
- an automated case names a test function that does not exist.

Output:

```
Traceability: 40 requirements, 70 test cases (64 automated, 6 manual)
All requirements trace to tests.
```

## Summary

> **Rewrite: Jay Marion B. Ubante and Ydonna Pearl B. Quiaño**

- All 40 requirements trace to at least one test case, and the check runs in CI.
- 207 client tests and 9 server rule tests pass.
- The layers that were refactored to MVVM are covered at 90 % or above.
- Ten real defects are logged; none of the open ones is Critical or High.
- Two pieces are still needed before the testing part is complete: the six manual system tests and the UAT with three real users. Both need the team.
