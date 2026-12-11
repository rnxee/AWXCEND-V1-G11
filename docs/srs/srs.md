# Part I — Software Requirements Specification (SRS)

**Product:** AWXCEND — gamified fitness and nutrition app (Python + Flet client, Supabase backend)
**Team:** Batag (CS 3110) · **Version of this SRS:** 2.0 (final) · **Release described:** 1.1.0 and the work after it
**Structure:** ISO/IEC/IEEE 29148:2018 SRS outline; requirements written as EARS "shall" statements (Mavin et al., 2009).

> Items marked **[TEAM INPUT]** need facts that only the team has (names, interview notes, dates). The document must not be submitted until they are filled in.

---

## 1 Introduction

> **Rewrite: Gelorenz D. Sta. Ana**

### 1.1 Purpose

This SRS states what AWXCEND must do and how well it must do it. It is written for the instructor, the team (Batag), and the test users. Every requirement here has an ID, a fit criterion, and at least one test case. The machine-readable copies are [`docs/testing/requirements.csv`](../testing/requirements.csv) and [`docs/testing/test_cases.csv`](../testing/test_cases.csv). `tools/trace_check.py` checks that the two files agree.

### 1.2 Scope

AWXCEND turns training and eating well into a role-playing game. Players log workouts and meals. They earn XP, gold and ranks, and they take part in a moderated community.

**In scope**
- The Windows desktop client and the Android app, built from one Flet code base.
- The Supabase backend: Postgres with Row Level Security, Auth, 66 Edge Functions and Storage.

**Out of scope**
- An iOS build.
- Payments: gold is in-game only.
- Wearable integrations.
- Medical advice. The AI coach gives general guidance and says so.

**Benefits**
- **One place for the whole routine:** training, nutrition and community.
- **Works offline:** logging still works without a connection, which matters for players with unreliable mobile data.
- **Private camera rep counting:** video stays on the device.

### 1.3 Product Overview

#### 1.3.1 Product perspective

AWXCEND is a rebuild of the group's earlier React web app as a native Python + Flet client. The old web app and the new client call the same backend.

The system has two parts (C4 context and container diagrams in Part II §3):
1. **Client** (`src/`):
   - Flet screens (`views/`);
   - ViewModels (`viewmodels/`);
   - the data layer (`data/`, `api.py`, `offline_store.py`);
   - service clients (`services/`);
   - the pose pipeline (`pose/`, desktop only);
   - GPS distance logic (`gps.py`).
2. **Backend** (`backend/supabase/`):
   - Postgres: 65 tables, RLS policies, transactional functions;
   - Edge Functions: the only write path for player data;
   - Auth: email and password, 1-hour JWT with refresh-token rotation.

**External interfaces:**
- USDA FoodData Central, an optional fallback in food search;
- an Ollama-compatible model endpoint, used by the optional AI coach;
- the device's GPS and camera.

#### 1.3.2 Product functions (summary)

| Area | Functions |
|---|---|
| Account | Sign up (18+), sign in, password recovery, legal document acceptance, data export, account deletion |
| Train | Workout logging (35 exercises), edit/delete within 24 h, routines, monthly plan, missions, dungeons |
| Food | Food search, meal logging by grams, daily totals, edit/delete meals, food budget helper |
| Camera | Rep counting for push-ups, squats, lunges and curls (desktop) |
| Run / Walk | GPS distance tracking; one workout is logged with distance and time only |
| Gymunnity | Feed with photos, community chat, friends, direct messages, leaderboards |
| Moderation | Reports, post queue, bug reports, sanctions (ban / restrict), roles, audit log |
| Offline | Local save and later sync of workouts and meals; cached routines, plans and foods |

#### 1.3.3 User characteristics

| Class | Description | Frequency | Technical skill |
|---|---|---|---|
| Player | Adult (18+) gym-goer or beginner, phone-first | Daily | Low to medium |
| Moderator | Trusted player who reviews reports and posts | Weekly | Medium |
| Admin | Team member who manages roles and reads the audit log | As needed | High |

#### 1.3.4 Limitations

- **Platforms:**
  - The camera rep counter runs only on the desktop build: MediaPipe and OpenCV are not packaged for Android.
  - GPS tracking is meaningful only on the Android build, because a PC's location is too rough.
- **Supabase free plan:**
  - password-reset emails reach only addresses that custom SMTP can deliver to;
  - Edge Function cold starts can add up to about 1 s.
- **Philippine Data Privacy Act (RA 10173):** applies to personal data, including health-related data such as weight and meals. See §3.6 and the Impact section.

### 1.4 Definitions

| Term | Meaning |
|---|---|
| XP / Level / Rank | Experience points earned from workouts; levels and ranks derive from XP and the chosen focus path |
| Gold | In-game currency earned from meals and missions, spent in the Shop |
| Focus type | Hybrid, Powerlifter, Calisthenics (cali), Aesthetic: the player's chosen path |
| Edge Function | A server function on Supabase (Deno/TypeScript); the app's only write path |
| RLS | Row Level Security: Postgres policies limiting which rows a user can read or write |
| Sanction | A moderator action: a *ban* (no access) or a *restriction* (no posting, chat, DMs, friend requests or reports) |
| Offline queue | Workouts and meals saved on the device, waiting to be uploaded |
| Request id | A unique id sent with each upload so a retried upload is never counted twice (idempotency) |
| EARS | Easy Approach to Requirements Syntax |
| MVVM | Model–View–ViewModel: views draw state, ViewModels hold rules, data layer talks to the backend |

## 2 References

> **Rewrite: Jay Marion B. Ubante and Ydonna Pearl B. Quiaño**

The full APA list is at the end of the manuscript ([`docs/references.md`](../references.md)). The key references:
- ISO/IEC/IEEE 29148:2018 (requirements engineering);
- ISO/IEC 25010:2023 (product quality);
- OWASP Top 10:2025;
- WCAG 2.1;
- RA 10173 and its IRR;
- NPC Circular 16-03;
- the Flet 0.86 and Supabase documentation.

## 3 Requirements

Priority uses **MoSCoW**: Must, Should, Could, Won't. *Source* names where the need came from:
- **E-n:** elicitation record n (Appendix D);
- **WEB:** feature parity with the group's web app;
- **LAW:** legal obligation;
- **TEAM:** team decision.

### 3.1 Functions

> **Rewrite: Gelorenz D. Sta. Ana**

#### 3.1.1 Requirements table

| ID | Statement | Rationale | Source | Priority | Fit criterion | Verification | Status |
|---|---|---|---|---|---|---|---|
| FR-01 | When a person signs up, the system shall create the account only if the person states an age of 18 or over and accepts the current Terms of Use and Privacy Policy versions. | Adults only; consent must be recorded (RA 10173 §12) | LAW | Must | Age 17 refused with 0 accounts created; consent row stored with the document versions | Test | Implemented |
| FR-02 | When a signed-in player's token is refused with HTTP 401, the client shall refresh the session once and repeat the request; if the refresh fails, the client shall sign the player out. | Tokens expire after 1 h | TEAM | Must | Exactly 1 refresh per 401; session cleared on failed refresh | Test | Implemented |
| FR-03 | The system shall let a player reset a forgotten password by pasting the emailed link or code, and shall say when the link has expired. | Locked-out players are lost players | E-1 | Must | Link, landing URL, code and mail-scanner-wrapped link all accepted; expired link named as expired | Test | Implemented |
| FR-04 | If a banned player signs in or refreshes, the client shall sign the player out and show the ban reason. | Bans must be enforceable and explained | TEAM | Must | Banned account cannot keep a session; reason text displayed | Test | Implemented |
| FR-05 | The system shall let a player log a workout for any of 35 exercises as sets × reps × weight (sets 1–20, reps 1–300) or as a duration (1–21 600 s). | Core loop of the app | WEB, E-2 | Must | Out-of-range values refused with HTTP 400; in-range accepted | Test, Demonstration | Implemented |
| FR-06 | The system shall let a player edit or delete their own hand-logged workout within 24 h, reversing its XP, rank and strength record in one transaction. | Players make typos; rewards must stay honest | E-2 | Should | Delete offered only < 24 h; XP after delete equals XP before the log | Test | Implemented |
| FR-07 | While offline, the client shall save workouts and meals on the device and upload them once, without duplicates, when a connection returns. | Unreliable mobile data | E-3 | Must | 0 lost and 0 duplicated records after reconnect; retry backoff 5 s doubling to at most 1280 s | Test | Implemented |
| FR-08 | When a player searches foods with ≥ 2 characters, the client shall show matches; if the search fails, it shall show saved results with their age, or explain that none are saved. | Food search is the start of meal logging | E-3 | Must | 1-char query makes 0 API calls; failed search shows cache + "last updated" | Test | Implemented |
| FR-09 | The system shall let a player log a meal portion of 1–5000 g with a meal period, rejecting other amounts before contacting the server. | Bad input should be caught early | WEB | Must | 0, 5001 and "abc" refused with a message; 0 network calls | Test | Implemented |
| FR-10 | The Food screen shall show today's calories, protein, carbohydrates and fat from today's logs only. | Daily feedback | E-3 | Should | Yesterday's meal excluded from totals | Test | Implemented |
| FR-11 | The system shall let a player change a meal's amount or period, or delete it, on the server or on the device for unsynced meals. | Corrections | E-2 | Should | Unsynced meal changed locally; synced meal changed on server | Test | Implemented |
| FR-12 | When the camera is on, the desktop client shall count push-ups, squats, lunges and curls, counting only full-range reps and skipping frames with bad form or no visible person. | Honest rep counts | E-4 | Should | Replay of recorded sets gives the true count (e.g. 10/10 push-ups); half reps 0 | Test | Implemented |
| FR-13 | When a player tracks a run or walk, the client shall measure distance from fixes with accuracy ≤ 30 m, ignore jumps (> 10 m/s) and drift (< 3 m), and log one workout only for ≥ 100 m. | GPS is noisy | E-5 | Should | Standing still adds 0 m; a 100 m straight walk measures within 1 m; under 100 m not logged | Test | Implemented |
| FR-14 | Before a first GPS run, the client shall show the GPS notice and not start tracking until it is accepted and location permission is granted. | Consent for location (RA 10173) and safety notice | LAW | Must | No GPS stream opens without both | Test | Implemented |
| FR-15 | The system shall let a player send chat messages of ≤ 500 characters and ≤ 100 words, edit their own for 15 min, and delete them any time. | Moderated, readable chat | WEB | Should | 501 chars / 101 words refused; edit hidden after 15 min | Test | Implemented |
| FR-16 | The system shall let a player create a post with ≤ 10 photos and edit their own posts and comments. | Community | WEB | Could | All selected photos sent; post id unchanged after edit | Test | Implemented |
| FR-17 | The system shall let a player send, cancel, accept or decline friend requests. | Social features | WEB | Could | Cancelled request disappears for both | Test | Implemented |
| FR-18 | The system shall let a player report a user or a bug, attaching files of known types only. | Moderation input | TEAM | Should | Unknown file type refused | Test | Implemented |
| FR-19 | The system shall let a moderator ban or restrict an account for a set time or permanently; every Edge Function shall refuse a banned player except data-rights functions. | Safety of the community; data rights stay available | TEAM, LAW | Must | Banned token refused by all functions except export, delete, privacy, abandon-signup | Test | Implemented |
| FR-20 | The client shall show admin sections only as the server permissions for the role allow. | Least privilege in the UI | TEAM | Must | Moderator sees no role management | Test | Implemented |
| FR-21 | When a newer legal document version is published, the client shall ask the player to accept it; declining shall sign out. | Valid consent to current terms | LAW | Must | Prompt on next start; decline ends the session | Test | Implemented |
| FR-22 | The system shall let a player download their data and delete their account; after deletion the client shall sign out. | Data subject rights (RA 10173 §16) | LAW | Must | Export returns the player's rows; deleted account signed out | Test | Implemented |
| FR-23 | The system shall let a player play missions with manual sets and buy shop items with a new request id per purchase. | Game loop; no double charges | WEB | Could | Two taps → two distinct request ids | Test | Implemented |
| FR-24 | The system shall show relative-strength board lines for players who opted in. | Motivation with privacy | WEB | Could | Only opted-in players listed | Test | Implemented |
| FR-25 | The About screen shall show the app name, the release version (equal to the packaged version), the team and a bug-report link. | Support and release identity (CCCS 106) | TEAM | Must | About version == `pyproject.toml` version | Test | Implemented |
| FR-26 | After the player accepts the AI notice, the AI coach shall give advice based on recent training and meals. | Guidance for beginners | E-1 | Could | Advice appears within 30 s after acceptance; no advice before | Demonstration | Implemented |
| FR-27 | The Summary screen shall show, for the last 7 days, the workouts, sets, lifted volume and calories per day, computed from the player's stored workout and meal logs, as charts and a table. | Progress at a glance (CCCS 106 R7) | TEAM | Must | Totals equal the sums of the logs for each day; a damaged row or a failed meal load never stops the screen | Test | Implemented |

#### 3.1.2 Use case specifications

```mermaid
flowchart LR
  P([Player]) --- UC1[UC-01 Log a workout]
  P --- UC2[UC-02 Search food and log a meal]
  P --- UC3[UC-03 Track a run or walk]
  P --- UC5[UC-05 Use the app offline]
  M([Moderator]) --- UC4[UC-04 Sanction a player from a report]
  A([Admin]) --- UC6[UC-06 Change a user's role]
  UC2 -. include .-> UC5
  UC1 -. include .-> UC5
  F[(USDA FoodData Central)] --- UC2
```
*Figure 1. Use case overview. Mermaid has no UML use case shape, so actors are drawn as rounded nodes. The UML version is in [`docs/architecture/diagrams.md`](../architecture/diagrams.md).*

**UC-01 Log a workout**

| Field | Content |
|---|---|
| Actor | Player |
| Requirements | FR-05, FR-06, FR-07 |
| Preconditions | Player is signed in and has accepted the current legal documents |
| Main flow | 1. Player opens **Train** and picks an exercise. 2. Player enters sets, reps and weight (or a duration). 3. The client saves the workout on the device and sends it to `log-workout` with a request id. 4. The server validates, applies XP, rank and strength record in one transaction, and replies. 5. The client marks the workout synced and shows the XP earned. |
| Alternative flows | 3a. No connection: the workout stays "saved locally · pending sync"; Home retries with backoff. 4a. Value out of range: server replies 400 and the client shows the message. 4b. Rate limit hit (40 / 5 min): HTTP 429, "slow down" message. |
| Postconditions | One `workout_logs` row; XP and rank updated exactly once |
| Diagram | Sequence diagram SD-1 (Part II §3) |

**UC-02 Search food and log a meal**

| Field | Content |
|---|---|
| Actor | Player; USDA FoodData Central (secondary) |
| Requirements | FR-08, FR-09, FR-10, NFR-01 |
| Preconditions | Player is signed in |
| Main flow | 1. Player types at least 2 characters and searches. 2. `MealViewModel.search` calls `FoodApiClient.search` (async, 10 s timeout). 3. Results are shown and stored in the SQLite cache. 4. Player picks a food, enters grams and a meal period. 5. The ViewModel validates the amount and calls `MealRepository.add`. 6. Totals for today update. |
| Alternative flows | 2a. Timeout or no internet: cached results for the query are shown with "Last updated …"; if none, the message explains both. 5a. Invalid grams: field error, nothing sent. 5b. Offline: saved on the device, "it will sync when online". |
| Postconditions | One `fitrack_logs` row (or a queued local meal) with a nutrition snapshot |
| Diagram | Sequence diagram SD-2; activity diagram AD-1 |

**UC-03 Track a run or walk**

| Field | Content |
|---|---|
| Actor | Player |
| Requirements | FR-13, FR-14, NFR-12 |
| Preconditions | Android build; player signed in |
| Main flow | 1. Player opens **Run / Walk** and presses Start. 2. First time only: the GPS notice is shown and accepted. 3. Location permission is granted. 4. Distance, time and pace update from accepted fixes. 5. Player presses Stop. 6. If the distance is at least 100 m, one workout with distance and time is logged. |
| Alternative flows | 2a. Notice declined: nothing starts. 3a. Permission denied: "location is off" message. 6a. Under 100 m: not logged, player told why. |
| Postconditions | One workout row with `distance_m` and `duration_seconds`; no route stored |
| Diagram | State machine SM-1 (Part II §3) |

**UC-04 Sanction a player from a report**

| Field | Content |
|---|---|
| Actor | Moderator |
| Requirements | FR-19, FR-20 |
| Preconditions | Signed in with moderator or admin role |
| Main flow | 1. Moderator opens **Admin → Reports**. 2. Opens a report and reads the context excerpt. 3. Chooses a ban or restriction, the privileges, a duration and a reason. 4. Reviews the preview ("ends on …"). 5. Confirms; `sanctions` stores the sanction and the report is resolved. 6. Audit log records the action. |
| Alternative flows | 5a. Target is a moderator and the actor is not an admin: server refuses ("Only an admin can sanction a moderator."). 5b. Target is an admin: server refuses ("Admins can't be sanctioned."). |
| Postconditions | `user_sanctions` row; banned player is signed out at the next request |
| Diagram | Activity diagram AD-2 |

**UC-05 Use the app offline** — covered by the alternative flows of UC-01 and UC-02. FR-07 and NFR-11 apply. See SD-1.

**UC-06 Change a user's role** (Admin): `update-user-role`. Only admins may do it, and the audit log records each change (FR-20).

### 3.2 Performance

> **Rewrite: Gelorenz D. Sta. Ana**

| ID | Statement | Fit criterion | Verification |
|---|---|---|---|
| NFR-01 | A food search shall time out after 10 s (5 s connect) and show a plain message. | Message shown ≤ 10.5 s after the request | Test (TC-49) |
| NFR-02 | A backend call shall stop after its time limit (30 s by default, 160 s for the AI coach) and tell the player that the call took too long. | No call waits longer than its limit; the message says the call took too long | Test (TC-50) |
| NFR-03 | The camera pipeline shall always process the newest frame. | No backlog: frame age never grows | Test (TC-51) |

### 3.3 Usability

> **Rewrite: Gelorenz D. Sta. Ana**

| ID | Statement | Fit criterion | Verification |
|---|---|---|---|
| NFR-04 | Failures shall reach the player as readable messages, never raw errors. | 0 stack traces or HTTP bodies shown in the tested error paths | Test (TC-52, TC-53) |
| NFR-05 | The system back button shall close a sub-screen first, return a tab to Home next, and exit only from Home; text fields shall accept typing. | Back-stack tests pass on desktop and Android | Test (TC-54, TC-55) |
| NFR-06 | Every screen shall be usable at 360 px width with text contrast ≥ 4.5:1 (WCAG 2.1 AA, 1.4.3). | Manual check of all screens at 360 px | Inspection (MTC-02) |

### 3.4 Interfaces

> **Rewrite: Gelorenz D. Sta. Ana**

- **User interface:**
  - The "System window" design (`src/ui.py`): a dark background, glass panels and chamfered buttons.
  - It is phone-first, with a bottom navigation of Home, Train, Food, Gymunnity and Profile.
- **Software interfaces:**
  - **Supabase Edge Functions:** HTTPS JSON at `https://<project>.supabase.co/functions/v1/<name>`, with a Bearer JWT.
  - **Supabase Auth:** a REST API.
  - **USDA FoodData Central:** server side only, so the API key never ships.
  - **Ollama-compatible endpoint:** server side, for the AI coach.
- **Hardware interfaces:**
  - **Webcam or phone camera:** OpenCV capture; the IP Webcam app over Wi-Fi is also supported.
  - **GPS:** the `flet-geolocator` plugin.
- **Communication:**
  - TLS 1.2 or later for every call.
  - No raw database access from the client: only the publishable key is shipped.

### 3.5 Logical Database Requirements (data dictionary)

The following data dictionary covers the entities used by the main player, moderation, and offline-sync flows. It was checked against the baseline schema and the later migrations in `backend/supabase/migrations/`. Primary keys shown here are UUIDs; configuration tables and reference tables may instead use a text key. Server-side validation is distinguished from database constraints because several limits are enforced by Edge Functions or PostgreSQL functions rather than by a column `CHECK`.

| Entity | Attribute | Type | Constraints | Meaning |
|---|---|---|---|---|
| users | id | uuid | PK and linked to the Supabase Auth user | Player account |
| | username | text | NOT NULL; username validation limits it to 30 characters | Public name |
| | role | text | NOT NULL, default `user`; database check | `user`, `moderator`, `admin` |
| | focus_type | text | Database check over the supported paths | Chosen path |
| | xp / rank / rank_sub_index | int / text / int | XP and attributes are non-negative; sub-index 1–10 | Progression |
| | weight_kg / height_cm / age | numeric / numeric / smallint | Database ranges are positive and below 500 kg, 300 cm and 120 years; sign-up additionally requires 18+ | Body data (personal data) |
| | deactivated_at | timestamptz | nullable | Hidden account |
| | relative_leaderboard_opt_in | boolean | default false | Strength-board consent |
| workout_logs | user_id | uuid | FK `users`; `ON DELETE CASCADE` | Owner |
| | exercise / sets / reps / weight_kg | text / int / int / numeric | Server validates sets 1–20, reps 1–300 and weight 0–500 kg; sets and reps are nullable for cardio | What was done |
| | duration_seconds | int | Database range 0–21 600; cardio requests require at least 1 second | Timed exercise or run |
| | distance_m | numeric | Database range 0–200 000 | GPS distance; route points are not stored |
| | xp_earned / base_xp / quality_multiplier | int / int / numeric | | Reward awarded |
| | workout_source | text | default `manual` | manual, camera, gps |
| fitrack_logs | user_id | uuid | FK `users`, NOT NULL, `ON DELETE CASCADE` | Owner |
| | food_id | uuid | FK foods, ON DELETE SET NULL | Food picked |
| | food_name, weight_g, calories, protein, carbs, fat | text, numeric… | NOT NULL; weight 1–5000 (server) | Logged portion |
| | meal_period | text | CHECK in Breakfast, Lunch, Dinner, Snack | |
| | nutrition_source / nutrition_snapshot | text / jsonb | CHECK source in local_food, usda, user_edited, user_entered | Where numbers came from |
| foods | slug, name | text | NOT NULL; name 1–120 chars | Food reference |
| | calories, protein, carbs, fat | numeric | per 100 g; 0–900 kcal, 0–100 g | Nutrition |
| | source / source_reference / is_estimate | text / text / boolean | NOT NULL | Provenance |
| chat_messages | user_id, message, flagged, created_at | uuid, text, bool, timestamp | FK `users`; `chat-send` enforces ≤ 500 characters and ≤ 100 words | Community chat |
| direct_messages | sender_id, recipient_id, message | uuid, uuid, text | FKs users; sender ≠ recipient; ≤ 2000 chars | Private messages |
| friendships | requester_id, addressee_id, status, responded_at | uuid, uuid, text, timestamptz | FKs users; requester ≠ addressee | Friend graph |
| gymmunity_posts | user_id, tab, title, content, image_url, status | uuid, text… | content ≤ 1000, title ≤ 100; status default `approved` | Feed posts |
| user_reports | reporter_id, reported_user_id, reason, status, context_type, context_excerpt | uuid, uuid, text… | status default `pending` | Moderation input |
| user_sanctions | user_id, kind, privileges, reason, ends_at, issued_by, lifted_at | uuid, text, text[], text, timestamptz… | `kind` is `ban` or `restrict`; restrictions need at least one known privilege; service role only | Bans and restrictions |
| user_consents | user_id, consent_type, notice_version, decision, acknowledged_at | uuid, text… | NOT NULL; FK to `users` and the published notice; immutable trigger | Consent evidence (GPS, AI, legal) |

ER diagram: [`docs/architecture/diagrams.md`](../architecture/diagrams.md#er-diagram).

### 3.6 Design Constraints

1. **Write path:** all writes to player data go through Edge Functions. Direct table writes with the publishable key are refused (migration `20261016140000_close_direct_writes.sql`).
2. **New database functions** must end with `REVOKE EXECUTE … FROM PUBLIC, anon, authenticated`.
3. **Client layering:** the client follows MVVM. The layer checker permits views to use viewmodels and shared UI/application modules, viewmodels to use data/services, and data to use the API client. `tools/check_layers.py` reports 0 violations while listing older direct imports as technical debt.
4. **Camera:** video and pose data never leave the device.
5. **GPS:** only the total distance and time are stored, never the route.
6. **Personal data:** handled under RA 10173 and its IRR: consent, data-subject rights, and the team's documented breach-response obligations.
7. **Tooling:** Python 3.12+, Flet 0.86.5, pinned dependencies (`requirements.txt`), ruff, pytest.

### 3.7 System Attributes (ISO/IEC 25010:2023)

| ID | Characteristic | Statement | Fit criterion | Verification |
|---|---|---|---|---|
| NFR-07 | Security — integrity | Every Edge Function shall check the user, rate-limit and validate input on the server. | Chat 30/60 s, posts 10/h, workouts 40/5 min, meals 60/h, reports 10/h; 31st chat in 60 s → 429 | Test, Inspection |
| NFR-08 | Security — confidentiality | The client log shall never contain tokens or passwords. | grep of the log after error tests finds 0 tokens | Test (TC-57) |
| NFR-09 | Security — integrity | Local SQL shall use placeholders. | 0 string-built queries | Test (TC-58) |
| NFR-10 | Security — confidentiality | The client ships only the publishable key; private tables and functions are closed to the API. | Direct write returns 401/403 | Inspection (MTC-04) |
| NFR-11 | Reliability — fault tolerance | Damaged local storage or cache rows shall be ignored, not crash the app. | App starts with empty local data | Test (TC-59, TC-60) |
| NFR-12 | Security — privacy | Only total distance and time for runs; no video leaves the device. | 0 route points or frames in tables or traffic | Inspection, Test |
| NFR-13 | Maintainability — modularity, testability | Lint, tests and layer check pass on every push. | CI green; 0 layer violations | Test (TC-61) |

### 3.8 Supporting Information

- **Glossary:** §1.4.
- **Feature list:** `README.md`.
- **Rate limits:** the 67 deployed Edge Functions use `checkRateLimit(userId, action, max, windowSeconds)`. The limits below are the values in the function source; when two functions share an action, they share one bucket.

| Action | Max per window |
|---|---|
| chat_send | 30 / 60 s |
| create_post | 10 / 3600 s |
| log_workout | 40 / 300 s |
| log_meal, edit_meal, delete_meal | 60 / 3600 s each |
| edit_post | 30 / 600 s |
| delete_post | 30 / 300 s |
| post_comments | 120 / 600 s |
| report_user, report_bug | 10 / 3600 s each |
| update_profile | 20 / 600 s |
| save_routine, delete_routine, save_exercise_template | 30 / 600 s each |
| remove_friend, respond_friend_request | 60 / 600 s each |
| send_friend_request | 30 / 3600 s |
| send_dm | 60 / 300 s |
| search_users | 40 / 300 s |
| search_food | 60 / 60 s |
| scan_food | 20 / 300 s |
| strength_leaderboard | 60 / 60 s |
| get_suggestions | 20 / 300 s |
| set_account_active | 10 / 3600 s |
| privacy | 30 / 300 s |
| export_my_data, delete_account | 5 / 3600 s each |
| budget_assistant | 60 / 300 s |
| shop | 30 / 300 s |
| collection | 40 / 300 s |
| sanctions | 60 / 3600 s |
| verification | 20 / 3600 s |
| admin_foods | 120 / 600 s |
| admin_dungeons | 40 / 300 s |
| training_plan_read | 120 / 600 s |
| training_plan_write | 60 / 600 s |
| training_plan_tips | 10 / 600 s |
| mission_attempt | 60 / 300 s; submit also uses the shared `log_workout` bucket |
| dungeon_state | 250 / 300 s; submit also uses the shared `log_workout` bucket |
| dungeon_action | 60 / 300 s |
| delete_workout | 30 / 300 s; deletion also uses the shared `log_workout` bucket |

## 4 Verification

> **Rewrite: Jay Marion B. Ubante and Ydonna Pearl B. Quiaño**

Every requirement's verification method and test case IDs are listed below. The full test cases are in Part III and in `test_cases.csv`.

| Req | Method | Test case IDs |
|---|---|---|
| FR-01 | Test | TC-01, TC-02 |
| FR-02 | Test | TC-03, TC-04 |
| FR-03 | Test | TC-05, TC-06 |
| FR-04 | Test | TC-07 |
| FR-05 | Test, Demonstration | TC-08, TC-09, MTC-06 |
| FR-06 | Test | TC-11, TC-12 |
| FR-07 | Test | TC-13, TC-14, TC-15 |
| FR-08 | Test | TC-16, TC-17, TC-18 |
| FR-09 | Test | TC-19, TC-20 |
| FR-10 | Test | TC-21 |
| FR-11 | Test | TC-22, TC-23 |
| FR-12 | Test | TC-24, TC-25, TC-26 |
| FR-13 | Test | TC-27, TC-28, TC-29 |
| FR-14 | Test | TC-30, TC-31 |
| FR-15 | Test | TC-32, TC-33 |
| FR-16 | Test | TC-34, TC-35 |
| FR-17 | Test | TC-36 |
| FR-18 | Test | TC-37 |
| FR-19 | Test | TC-38, TC-39, TC-40 |
| FR-20 | Test | TC-41 |
| FR-21 | Test | TC-42, TC-43 |
| FR-22 | Test | TC-44 |
| FR-23 | Test | TC-45, TC-46 |
| FR-24 | Test | TC-47 |
| FR-25 | Test | TC-48 |
| FR-26 | Demonstration | MTC-01 |
| FR-27 | Test | TC-62, TC-63, TC-64 |
| NFR-01 – NFR-05 | Test | TC-49 – TC-55 |
| NFR-06 | Inspection | MTC-02 |
| NFR-07 | Test, Inspection | TC-10, TC-56, MTC-03 |
| NFR-08 | Test | TC-57 |
| NFR-09 | Test | TC-58 |
| NFR-10 | Inspection | MTC-04 |
| NFR-11 | Test | TC-59, TC-60 |
| NFR-12 | Test, Inspection | TC-28, MTC-05 |
| NFR-13 | Test | TC-61 |

## 5 Appendices

### Appendix A — Requirements Traceability Matrix

> **Rewrite: Jay Marion B. Ubante and Ydonna Pearl B. Quiaño**

The **Need** column gives the elicitation record or source. **Design** points to Part II. **Code** gives the main module.

| Need | Req | Design | Code | Test | Status |
|---|---|---|---|---|---|
| LAW | FR-01 | ADR-003, C4 container | `src/views/legal.py`, `src/views/auth.py`, fn `register` | TC-01, TC-02 | Pass |
| TEAM | FR-02 | SD-1 | `src/api.py` (`Api.call`, refresh) | TC-03, TC-04 | Pass |
| E-1 | FR-03 | — | `src/api.py` (`recover`) | TC-05, TC-06 | Pass |
| TEAM | FR-04 | ADR-003 | `src/api.py`, fn `_shared/auth.ts` | TC-07 | Pass |
| WEB, E-2 | FR-05 | SD-1, class diagram | `src/views/train.py`, fn `log-workout` | TC-08, TC-09, MTC-06 | Pass / manual pending |
| E-2 | FR-06 | ADR-003 | `src/views/train.py`, migration `delete_workout_log` | TC-11, TC-12 | Pass |
| E-3 | FR-07 | ADR-002, SD-1 | `src/offline_store.py` | TC-13–TC-15 | Pass |
| E-3 | FR-08 | ADR-001, SD-2, AD-1 | `src/viewmodels/meal_viewmodel.py`, `src/services/food_api.py`, `src/data/food_cache.py` | TC-16–TC-18 | Pass |
| WEB | FR-09 | ADR-001 | `src/viewmodels/meal_viewmodel.py` (`validate_grams`) | TC-19, TC-20 | Pass |
| E-3 | FR-10 | ADR-001 | `src/viewmodels/meal_viewmodel.py` (`today_totals`) | TC-21 | Pass |
| E-2 | FR-11 | ADR-001 | `src/data/meal_repository.py` | TC-22, TC-23 | Pass |
| E-4 | FR-12 | ADR-004 | `src/pose/counters.py` | TC-24–TC-26 | Pass |
| E-5 | FR-13 | SM-1 | `src/gps.py`, `src/views/run.py` | TC-27–TC-29 | Pass |
| LAW | FR-14 | SM-1 | `src/views/run.py` | TC-30, TC-31 | Pass |
| WEB | FR-15 | — | `src/views/social.py`, `_shared/messageRules.ts` | TC-32, TC-33 | Pass |
| WEB | FR-16 | — | `src/views/social.py` | TC-34, TC-35 | Pass |
| WEB | FR-17 | — | `src/views/social.py` | TC-36 | Pass |
| TEAM | FR-18 | — | `src/views/account.py` | TC-37 | Pass |
| TEAM, LAW | FR-19 | AD-2, ADR-003 | `src/views/sanctions.py`, `_shared/sanctionRules.ts` | TC-38–TC-40 | Pass |
| TEAM | FR-20 | — | `src/views/admin.py`, `_shared/permissions.ts` | TC-41 | Pass |
| LAW | FR-21 | — | `src/views/legal.py` | TC-42, TC-43 | Pass |
| LAW | FR-22 | — | `src/views/account.py`, fns `export-my-data`, `delete-account` | TC-44 | Pass |
| WEB | FR-23 | — | `src/views/game.py` | TC-45, TC-46 | Pass |
| WEB | FR-24 | — | `src/views/profile.py` | TC-47 | Pass |
| TEAM | FR-25 | — | `src/app_info.py`, `src/views/about.py` | TC-48 | Pass |
| E-1 | FR-26 | — | `src/views/coach.py`, fn `get-suggestions` | MTC-01 | Manual pending |
| TEAM | FR-27 | — | `src/viewmodels/summary_viewmodel.py`, `src/views/summary.py` | TC-62–TC-64 | Pass |
| — | NFR-01–13 | Part II §1 (QAS) | see `requirements.csv` | TC-49–TC-61, MTC-02–05 | Pass / manual pending |

### Appendix B — Assumptions and Dependencies

> **Rewrite: Jay Marion B. Ubante and Ydonna Pearl B. Quiaño**

1. Supabase (free plan) stays available, and project `gwtdcxvfvnyfsvnbgneo` keeps its current limits.
2. Players use Android 10 or newer, or Windows 10/11. The camera feature needs a webcam or a phone used as one.
3. USDA FoodData Central and the AI endpoint are optional. The app works without them, with less coverage.
4. The pending migrations (offline sync idempotency, GPS notices) are deployed before the final demo. Until then, queued uploads stay queued and are not lost.
5. Test users are adults who agree to take part in UAT.

### Appendix C — Open Issues and Self-Review

> **Rewrite: Jay Marion B. Ubante and Ydonna Pearl B. Quiaño**

| # | Issue | Owner | Status |
|---|---|---|---|
| OI-1 | 16 older screens still call the backend directly instead of through a ViewModel (layer-check debt) | **[TEAM INPUT]** | Open; planned after the final release (TD-1) |
| OI-2 | Password-reset email delivery depends on custom SMTP (Brevo), configured but not verified end to end | **[TEAM INPUT]** | Open |
| OI-3 | The WCAG contrast check (NFR-06) was done by eye, not with a measuring tool | **[TEAM INPUT]** | Open |
| OI-4 | Workout limits (FR-05) are checked on the server but have no automated server test | **[TEAM INPUT]** | Open; covered by MTC-06 |

**Self-review checklist (29148 §5.2.5 characteristics):** ✔ each requirement is necessary, singular, verifiable and traceable; ✔ IDs are unique; ✔ there are no "and/or" or "etc." terms; ✔ every fit criterion is measurable. Reviewer: **[TEAM INPUT]**, date **[TEAM INPUT]**.

### Appendix D — Elicitation

> **Rewrite: whoever ran each interview or survey**

| ID | Technique | Date | Participants | Key findings → requirements |
|---|---|---|---|---|
| E-1 | Interview | **[TEAM INPUT]** | **[TEAM INPUT]** (gym-goer, beginner) | Forgot-password pain; wants guidance → FR-03, FR-26 |
| E-2 | Interview / observation at the gym | **[TEAM INPUT]** | **[TEAM INPUT]** | Typos while logging; needs quick correction → FR-05, FR-06, FR-11 |
| E-3 | Survey | **[TEAM INPUT]** | **[TEAM INPUT]** (n = ?) | Mobile data drops in the gym; local foods missing → FR-07, FR-08, FR-10 |
| E-4 | Prototype demo | **[TEAM INPUT]** | **[TEAM INPUT]** | Rep counter counted half reps → FR-12 |
| E-5 | Tester feedback on v1.0.2 | **[TEAM INPUT]** | Tester(s) | GPS distance jumped while standing → FR-13 |

> Replace the findings above with what was actually said or observed. If a record did not happen, delete it and re-point the requirement's *Source* to WEB or TEAM. Do not keep an elicitation record that did not take place.
