# AWXCEND — Python + Flet

AWXCEND is a cross-platform gamified fitness tracker for people who want to log workouts, track meals, earn XP, and train with friends. The application uses Flet 0.86.5, Python 3.12+, Supabase Edge Functions, and account-scoped offline synchronization.

> Demo video: **replace this line with the final Unlisted YouTube URL before submission.**

![AWXCEND phone-width screenshot](docs/screenshots/phone-360.png)
![AWXCEND desktop-width screenshot](docs/screenshots/desktop-1280.png)

## Features

- Account registration, sign-in, password recovery, privacy tools, and legal notices.
- Workout logging for 35 exercises, timed workouts, routines, plans, missions, and GPS runs.
- Meal search and logging with nutrition totals and an offline food cache.
- Gymunnity feed, community chat, friends, direct messages, reactions, and leaderboards.
- Offline workout and meal saves with retry, backoff, idempotent synchronization, and clear pending/failed labels.
- **Integration option:** API Option, using an asynchronous food REST client with timeout handling and a local cache.

## Download and install

Download the final package and `SHA256SUMS.txt` from the [GitHub Releases page](https://github.com/rnxee/AWXCEND-V1-G11/releases). The final release target is the annotated `v1.1.1` tag.

The Windows package runs without Python. Extract the complete package folder and start `AWXCEND.exe`. The Android package installs as `awxcend.apk`; allow installation from the file manager when Android asks.

Verify a downloaded file on macOS/Linux with:

```bash
shasum -a 256 path/to/package
```

Verify it on Windows PowerShell with:

```powershell
Get-FileHash .\path\to\package -Algorithm SHA256
```

## Set up the environment

Requirements: Python 3.12 or newer, Node.js 24 for server-rule tests, and Git.

### macOS/Linux

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
flet run
```

### Windows PowerShell

```powershell
py --version
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
flet run
```

The client contains only the Supabase publishable key. The server-only service key and optional USDA/Ollama secrets are configured in the Supabase dashboard or CLI and are never copied into this repository.

## Run from source

```bash
flet run
```

The entry point is `src/main.py`; it ends with `ft.run(main, assets_dir="assets")`.

## Run the tests

```bash
ruff check .
python -m pytest -q --cov-report=term-missing
node --test backend/supabase/functions/_shared/*.test.ts
```

The coverage configuration requires at least 70 percent. Tests use fakes, temporary files, and `httpx.MockTransport`; they never touch the live Supabase project.

## Build the package

Windows desktop package:

```powershell
py tools/build_windows.py
```

Android package:

```powershell
flet build apk --yes
```

The package contains only `src/` and its runtime assets. Tests, migrations, credentials, local databases, logs, and development environments are not shipped.

## Architecture

```text
Flet views
    ↓ user actions and state rendering
ViewModels
    ↓ validation, commands, derived state
Repositories and API clients
    ↓ Edge Function requests, local cache, offline queue
Supabase Edge Functions → PostgreSQL with RLS
```

- `src/views/`: Flet controls and event forwarding only.
- `src/viewmodels/`: state, validation, commands, and derived values without Flet imports.
- `src/data/`: repositories, local storage, cache, and user-data paths.
- `src/services/`: asynchronous external API clients.
- `backend/supabase/functions/`: server-side authorization, validation, rewards, and database transactions.
- `supabase/schema.sql`: ordered schema export with tables, foreign keys, RLS, policies, and grants.
- `supabase/seed.sql`: synthetic reference/demo data only.

## Data and privacy

Supabase stores shared records in the project’s PostgreSQL database. The schema enables RLS on every table; direct public database writes are closed where business rules require Edge Functions. `workout_logs.user_id` references `public.users(id)` with cascading deletion. The client ships only the publishable key, while the secret service-role key stays server-side.

The device stores account-scoped offline records, API cache data, preferences, and rotating logs in Flet’s per-user application-data directory, never beside the package. GPS routes are used only to calculate distance and are not stored. All repository, test, screenshot, and demo data must remain synthetic.

## Definition of Done and workflow

- A feature has a tested ViewModel/repository path, friendly validation, error logging, and documentation.
- `ruff check .`, pytest with coverage, and server-rule tests pass.
- Work is developed on a feature branch, committed with Conventional Commits, and merged through a pull request reviewed by another member.
- The final tag is annotated, matches the About view and `pyproject.toml`, and has a package plus matching SHA-256 checksums on the release page.

## Team

| Member | Role | Ownership |
|---|---|---|
| Gelorenz D. Sta. Ana | Leader, UI | Meals, food search, About view |
| Renz Angelo S. Priela | Backend | Workouts, social, offline sync, Supabase |
| **Add third member name** | Documentation and testing | Summary view, documentation, release evidence |

## Credits, license, and AI use disclosure

- Flet, flet-geolocator, flet-charts, httpx, pytest, pytest-cov, ruff, PyInstaller, OpenCV, and MediaPipe are third-party dependencies; their licenses are retained with their distributions.
- Lato and Michroma font assets are included with their accompanying license notice in `src/assets/fonts/OFL.txt`.
- Supabase provides the hosted PostgreSQL, Auth, Storage, and Edge Function platform.
- USDA food data is accessed through the server-side food-search integration when configured.
- This project is released under the MIT License; see [LICENSE](LICENSE).
- AI use: Codex was used to audit the repository against the CCCS 106 brief, generate the committed schema/seed exports from existing migrations, implement and test the workout repository/ViewModel boundary, refactor social calls behind a repository/ViewModel boundary, and draft this documentation. The team must review, run, and explain every submitted change.

## Known limitations

- The final YouTube URL and screenshots must be added before submission.
- Camera rep counting is desktop-only because the Python MediaPipe build is not included in Android.
- GPS tracking requires a phone with usable location accuracy and stops when the screen is left.
- The optional USDA and Ollama integrations require their server-side configuration.
- macOS and Linux standalone packages are not included unless built on those platforms.

## Backend and Supabase operations

The canonical migration history remains under `backend/supabase/migrations/`. The submission exports are at the repository root as required by the CCCS 106 brief.

From `backend/`, a project owner can apply migrations and deploy functions with the Supabase CLI:

```powershell
npx supabase link --project-ref <project-ref>
npx supabase db push
npx supabase functions deploy --use-api
```

Keep the Supabase project active until grading is complete. Never commit `.env`, service-role keys, database files, logs, build folders, or real personal data.

## Rebuild journal

The engineering history and trade-offs are documented in [docs/REBUILD_JOURNAL.md](docs/REBUILD_JOURNAL.md).
