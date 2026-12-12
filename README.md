# AWXCEND (Python + Flet)

**CCCS 106 demo and code walkthrough video:** https://youtu.be/JBmshlQWnBs

**CS 3110 SE1 capstone video:** https://youtu.be/KzKE9mkSGJ8

AWXCEND is a gamified fitness tracker for gym-goers and beginners who want a reason to keep training. Players log workouts and meals, earn XP and gold, climb ranks, and train with friends in a moderated community. It runs as a Windows desktop app and an Android app, both built from one Python + [Flet](https://flet.dev) code base, with a Supabase cloud backend. This is the CCCS 106 / CS 3110 final project of Team Batag.

| Phone (360 px): Dashboard | Phone (360 px): Summary |
|---|---|
| ![Dashboard at phone width](docs/screenshots/phone.png) | ![Summary at phone width](docs/screenshots/phone-summary.png) |

![Summary at desktop width (1280 px)](docs/screenshots/desktop.png)

The screenshots use a synthetic demo account (`demo_athlete`) and made-up workouts and meals. How the app was rebuilt, the problems we hit and what we learned are in [docs/REBUILD_JOURNAL.md](docs/REBUILD_JOURNAL.md).

## CS 3110 final project

- **Manuscript:** [docs/CS3110_Batag_Capstone_Manuscript.pdf](docs/CS3110_Batag_Capstone_Manuscript.pdf) (Word source: [docs/manuscript/AWXCEND_CS3110_Manuscript.docx](docs/manuscript/AWXCEND_CS3110_Manuscript.docx)). Release tag: `v1.2.1`.
- **Video:** https://youtu.be/KzKE9mkSGJ8 (15 minutes)

| Segment | Presenter | Time |
|---|---|---|
| Introduction | Gelorenz | [0:00](https://youtu.be/KzKE9mkSGJ8?t=0) to 1:00 |
| Requirements | Gelorenz | [1:00](https://youtu.be/KzKE9mkSGJ8?t=60) to 4:00 |
| Architecture and design | Renz | [4:00](https://youtu.be/KzKE9mkSGJ8?t=240) to 6:13 |
| Live demonstration | Jay | [6:13](https://youtu.be/KzKE9mkSGJ8?t=373) to 10:31 |
| Verification and testing | Ydonna | [10:31](https://youtu.be/KzKE9mkSGJ8?t=631) to 12:46 |
| Project management | Gelorenz | [12:46](https://youtu.be/KzKE9mkSGJ8?t=766) to 13:56 |
| Closing (first part) | Gelorenz | [13:56](https://youtu.be/KzKE9mkSGJ8?t=836) to 14:33 |
| Closing (last part) | Renz | [14:33](https://youtu.be/KzKE9mkSGJ8?t=873) to 15:00 |

- **Evidence:** the files in [docs/evidence/](docs/evidence/) are made with these commands, run from the project root:

```powershell
python -m coverage run --branch -m pytest -q > docs/evidence/pytest.txt
python -m coverage report -m --include="src/viewmodels/*,src/services/*" > docs/evidence/coverage.txt
python tools/check_layers.py src > docs/evidence/check_layers.txt
python tools/trace_check.py docs/testing/requirements.csv docs/testing/test_cases.csv > docs/evidence/trace_check.txt
```

- **Self-review:** [GitHub issues labelled `self-review`](https://github.com/rnxee/AWXCEND-V1-G11/issues?q=label%3Aself-review) (SR-01 to SR-14, all closed); the log is in [docs/testing/self_review.md](docs/testing/self_review.md).
- **Planning:** [docs/planning/](docs/planning/) (function points, risks, estimate) and [docs/release/release_plan.md](docs/release/release_plan.md).

## Features

**Integration option: API Option.** Food search calls our `search-food` REST endpoint asynchronously with `httpx.AsyncClient` (`src/services/food_api.py`). The endpoint looks foods up in our own table and in USDA FoodData Central. Results are cached in SQLite so the last search still works offline, with its age shown, and timeouts and lost connections become readable messages.

| Area | What it does |
|---|---|
| Account | Sign up (18 and over, accepting the Terms of Use and Privacy Policy), log in, reset a password with the emailed link. Download your data, hide your account, delete it, report a problem |
| Dashboard | Level and XP progress, rank, streak, quick actions, recent workouts, and any moderator restrictions on you |
| Train | Log any of 35 exercises: sets × reps × weight (kg/lbs), or a duration for timed ones. Edit or delete a mistake within 24 hours. Routines, a monthly training plan, Missions and the Dungeon board |
| Food | Search foods (API Option), log portions by grams or serving, see today's calories and macros, edit or delete a meal, and a food budget helper |
| Summary | The last 7 days computed from your stored workouts and meals: workouts, active days, lifted volume and average calories, bar charts per day and a day-by-day table (Home → Summary or Profile → Summary) |
| Run / Walk (GPS) | Live distance, time and pace on Android. Only the total distance and time are saved, never the route |
| Camera (desktop) | Rep counting for push-ups, squats, lunges and bicep curls with MediaPipe Pose, from a webcam or a phone used as one. Video never leaves the computer |
| Gymunnity | Feed with photos, community chat, friends, direct messages, XP and strength leaderboards |
| AI coach | Advice from your recent training and meals, after you accept the AI notice |
| Admin | Moderators handle reports, the post queue and sanctions; admins also manage roles and read the audit log |
| Offline | Workouts and meals are saved on the device first and synced later, with retry and no duplicates |
| About | App name, version, team and license |

## Download and install

Release page: <https://github.com/rnxee/AWXCEND-V1-G11/releases/latest>

**System requirements**
- Windows: Windows 10 or 11, 64-bit, about 350 MB of free disk space. A webcam is needed only for camera workouts.
- Android: Android 6.0 (API 23) or newer, about 150 MB free. Location permission is needed only for runs and walks.
- An internet connection to sign in and sync. Logging still works offline after the first sign-in.

**Windows**
1. Download `AWXCEND-<version>-windows.zip` and `SHA256SUMS.txt` from the release page.
2. Check the download (see below), then unzip it anywhere, for example to `Documents\AWXCEND`.
3. Run `AWXCEND.exe`. If Windows SmartScreen warns about an unknown publisher, choose **More info → Run anyway** (the app isn't code-signed).

**Android**
1. Download `AWXCEND-<version>.apk` on the phone.
2. Open it and allow installing from this source when Android asks.
3. Open AWXCEND and sign up or log in.

**Check the SHA-256 checksum.** It proves the file you downloaded is exactly the one we published, not a damaged or altered copy. Compare the printed hash with the line for that file in `SHA256SUMS.txt`:

```powershell
# Windows (PowerShell)
Get-FileHash .\AWXCEND-<version>-windows.zip -Algorithm SHA256
```

```bash
# macOS / Linux
sha256sum AWXCEND-<version>.apk    # or: shasum -a 256 AWXCEND-<version>.apk
```

**Report a bug:** open an issue at <https://github.com/rnxee/AWXCEND-V1-G11/issues>, or use **Profile → Account & privacy → Report a problem** in the app.

## Set up the environment

You need **Python 3.12 or newer** and Git. `requirements.txt` pins everything needed to run, test and build the app, at the same versions as `pyproject.toml`. The app has no `.env` file: `src/config.py` holds only the project URL and the Supabase publishable key (see Data and privacy).

**Windows (PowerShell)**

```powershell
git clone https://github.com/rnxee/AWXCEND-V1-G11.git
cd AWXCEND-V1-G11
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell refuses to run `Activate.ps1`, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then activate again.

**macOS / Linux (Terminal)**

```bash
git clone https://github.com/rnxee/AWXCEND-V1-G11.git
cd AWXCEND-V1-G11
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Type `deactivate` to leave the environment. The `.venv/` folder is made on each computer from these steps, so it is never committed.

## Run from source

With the environment active, from the project folder:

```bash
flet run src
```

`python src/main.py` also works.

## Run the tests

```bash
ruff check .
python tools/check_layers.py       # MVVM layer rules
python tools/trace_check.py        # every requirement traces to a test
pytest --cov --cov-report=term-missing --cov-report=html
node --test backend/supabase/functions/_shared/*.test.ts   # server rules (needs Node 24)
```

The coverage summary prints in the terminal, and the full report is written to `htmlcov/index.html`. The camera tests skip themselves when OpenCV and MediaPipe aren't installed. GitHub Actions (`.github/workflows/ci.yml`) runs all of these on every push and pull request.

## Build the package

Both packages were built on **Windows 11 (64-bit)** with Python 3.14 and the versions in `requirements.txt`.

**Windows app** (PyInstaller; no Visual Studio needed):

```powershell
python tools/build_windows.py
```

The result is `dist\windows\AWXCEND\AWXCEND.exe`; we zip that folder for the release page. The script then runs the packaged app with `--selfcheck`, which loads MediaPipe, the pose model and OpenCV exactly as the camera screen does, and stops if anything is missing. To check a build by hand: `AWXCEND.exe --selfcheck result.txt`.

**Android APK** (the first run downloads Flutter, a JDK and the Android SDK, a few GB):

```powershell
$env:PYTHONUTF8 = "1"; $env:PYTHONIOENCODING = "utf-8"
flet build apk --yes
```

The APK is `build\apk\awxcend.apk`. It leaves out camera tracking, because MediaPipe for Python doesn't run on Android (`pyproject.toml` excludes those files). GPS runs and walks work there. Run the two builds one after the other, not at the same time.

## Architecture

The client follows MVVM. Views only draw state and forward actions; ViewModels hold state and rules and import no Flet; repositories are the only code that reaches the backend; the API client is the only code that makes the food-search HTTP request.

```mermaid
flowchart LR
    V["views/<br/>Flet screens"] --> VM["viewmodels/<br/>state and rules, no Flet"]
    VM --> R["data/<br/>repositories, SQLite cache"]
    VM --> S["services/<br/>food_api.py (httpx.AsyncClient)"]
    R --> API["api.py<br/>backend client"]
    API --> EF["Supabase Edge Functions"]
    S --> EF
    EF --> DB[("Postgres with RLS")]
```

| Folder | What it holds |
|---|---|
| `src/views/` | One module per screen (Train, Food, Social, About, …); thin, no rules |
| `src/viewmodels/` | `meal_viewmodel.py`, `workout_viewmodel.py`, `social_viewmodel.py`, `summary_viewmodel.py`: state, validation, rules |
| `src/data/` | Repositories (`meal_repository.py`, `workout_repository.py`, `social_repository.py`), the SQLite food cache, the data-folder helper |
| `src/services/` | `food_api.py`, the async REST client (API Option) |
| `src/api.py` | Signed-in calls to the Edge Functions, token refresh, readable errors |
| `src/pose/` | Camera pipeline: `camera.py` (OpenCV + MediaPipe) and `counters.py` (pure rep-counting rules) |
| `src/ui.py`, `src/app_info.py` | Shared look ("System window" theme) and the app's name, version and team |
| `backend/supabase/` | Migrations (schema, RLS, functions) and the 66 Edge Functions |
| `supabase/` | `schema.sql` and `seed.sql` (synthetic reference data) |
| `tests/` | pytest suites; `tests/fakes.py` is a fake server |
| `tools/` | Build script, layer check, traceability check |
| `docs/` | SRS, architecture, testing, planning, manuscript (CS 3110) |

`tools/check_layers.py` enforces these rules in CI. Some screens written before the MVVM refactor still call `api.py` directly; the check lists them as technical debt (see Known limitations).

## Data and privacy

**Where data is stored.** Accounts and records live in the team's Supabase project (`gwtdcxvfvnyfsvnbgneo`, free plan, region: Asia Pacific (Seoul), `ap-northeast-2`). On the device, the app keeps an account-scoped offline copy of workouts, meals, routines and the training plan, the food-search cache (SQLite) and an error log (`awxcend.log`) in the user data folder: `FLET_APP_STORAGE_DATA` for packaged apps, else `%LOCALAPPDATA%\AWXCEND` on Windows.

**Row Level Security.** RLS is on for every table. The app holds only the publishable key, which can't write any table directly: every write goes through an Edge Function that checks the signed-in user's token, the input limits and the player's sanctions. Private tables and database functions are closed to the public API. The secret (service-role) key exists only inside the Edge Functions and never in the app, the repository or the package.

**What the app keeps.** Email, display name, age confirmation and accepted legal versions; workouts, meals, XP and ranks; posts, chat and direct messages; for runs, only the total distance and time, never the route. Camera video is processed on the computer and never uploaded. Players can download or delete their data from **Account & privacy**.

**Synthetic data only.** Test data, `supabase/seed.sql`, the screenshots and the demo use made-up accounts and no real names, ID numbers, phone numbers or photos of real people (Data Privacy Act of 2012, RA 10173).

## Definition of Done and workflow

A change is done when:
1. it meets its requirement in `docs/srs/srs.md`, and the requirement traces to a test (`trace_check.py` passes);
2. it has tests, and `pytest` passes with no drop in coverage of the changed code;
3. `ruff check .` and `check_layers.py` report no problems, and CI is green;
4. public classes and functions have docstrings;
5. another member reviewed and approved the pull request;
6. user-visible changes are in `CHANGELOG.md`.

**Branches:** `feat/<topic>`, `fix/<topic>`, `chore/<topic>` and `docs/<topic>`, made from `main`. Nobody pushes to `main` directly.

**Commits:** [Conventional Commits](https://www.conventionalcommits.org/), for example `feat(meals): cache the last food search`.

**Reviews:** every pull request is reviewed by a member other than its author, and is merged only after CI passes.

**Releases:** the version in `pyproject.toml`, `src/app_info.py` and the annotated tag `vX.Y.Z` must match (a test checks the first two).

## Team

Team Batag:

| Member | Role | Owns end to end |
|---|---|---|
| Gelorenz D. Sta. Ana | Leader, UI | Meals and food search (API Option), About view, UI theme, packaging and release |
| Renz Angelo S. Priela | Backend | Workouts, social, offline sync, Supabase schema and Edge Functions |
| Jay Marion B. Ubante | Documentation and testing | Summary view, documentation |
| Ydonna Pearl B. Quiaño | Documentation and testing | Verification and testing, documentation |

## Credits, license, and AI use disclosure

**License.** AWXCEND is released under the [MIT License](LICENSE).

**Third-party software and data**

| Item | Used for | License |
|---|---|---|
| [Flet](https://flet.dev), flet-desktop, flet-cli, flet-charts, flet-geolocator 0.86.5 | UI, packaging, charts, GPS | Apache-2.0 |
| [httpx](https://www.python-httpx.org/) | Async HTTP client | BSD-3-Clause |
| [OpenCV](https://opencv.org/) (opencv-python) | Webcam capture | Apache-2.0 |
| [MediaPipe](https://ai.google.dev/edge/mediapipe) and the `pose_landmarker_lite` model | Pose detection for rep counting | Apache-2.0 |
| [NumPy](https://numpy.org/) | Array maths for the camera | BSD-3-Clause |
| pytest, pytest-cov, [ruff](https://docs.astral.sh/ruff/) | Tests, coverage, linting | MIT |
| [PyInstaller](https://pyinstaller.org/) | Windows package | GPL-2.0 with bootloader exception |
| [Supabase](https://supabase.com/) | Database, auth, Edge Functions (hosted service) | Service terms; client code Apache-2.0/MIT |
| [USDA FoodData Central](https://fdc.nal.usda.gov/) | Food nutrient data behind food search | Public domain (CC0) |
| [Ollama](https://ollama.com/) with Llama 3.2 | AI coach model, run on a team member's computer | MIT (Ollama); Llama 3.2 Community License |
| Lato and Michroma fonts ([Google Fonts](https://fonts.google.com/)) | App typography | SIL Open Font License 1.1 (`src/assets/fonts/OFL.txt`) |
| AWXCEND logo and wordmark | Branding | Made by the team |

No code snippets were copied from other projects.

**AI use disclosure.** The course allows AI tools when their use is disclosed, and every member must be able to explain the code they submit.

| Tool | What it was used for | How the team checked it |
|---|---|---|
| Claude (Anthropic), AI coding assistant | Helped write and debug code across the Python rebuild, including the MVVM refactors, the layer and traceability checks, offline sync and the build script | Every change went through a pull request reviewed by another member, with ruff, the layer check, the traceability check and the test suite passing in CI. Each member walks through the code they own in the demo video |
| Claude (Anthropic) | Drafted this README and the user-facing documentation from the code, `pyproject.toml` and the course brief | The team checked each command on a clean computer and each fact against the code and the release |
| Codex / AI coding assistant | Helped export `supabase/schema.sql` and `supabase/seed.sql` from the existing migrations and synthetic reference data. It also assisted with the workout and social repository/ViewModel refactors, tests, and documentation. | The team reviewed the generated SQL and code, confirmed that the seed contains synthetic data only, ran the test suite, Ruff, coverage, and server-rule tests, and verified that no secrets were included. |
| Codex | AI-assisted repository audit against the CCCS 106 final-project rubric | The team verified the findings against the official project instructions, repository files, tests, and Git history before making changes. |

## Known limitations

- **Camera workouts are desktop only.** MediaPipe for Python doesn't run on Android, so the APK has no camera tracking.
- **The AI coach depends on a team member's computer.** The model runs in Ollama on a home PC behind a tunnel; when that PC or the tunnel is off, the coach says it is offline. Everything else keeps working.
- **GPS on a PC is too rough** to measure a walk; runs and walks are meant for the Android app.
- **Password-reset email** uses custom SMTP that is configured but has not been verified end to end; the app also accepts a pasted reset link.
- **Some older screens skip the ViewModel layer.** Account, admin, game and other screens written before the MVVM refactor still call `api.py` directly. `tools/check_layers.py` lists them as technical debt; meals, workouts, social and the summary are fully MVVM.
- **The Windows app isn't code-signed,** so SmartScreen warns on first launch.
- **Food search needs the internet** for a food that hasn't been searched before; earlier results are served from the cache.
- **Edits to an already-synced workout or meal need a connection,** so the server can keep rewards and ownership rules authoritative.
- **The free Supabase project pauses after about a week without activity;** the team keeps it active until grades are released.
