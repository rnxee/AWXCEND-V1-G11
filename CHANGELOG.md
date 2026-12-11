# Changelog

All notable changes to AWXCEND are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.2.1] - 2026-12-11

Release for the CS 3110 final project. It is mostly documents. The only code change since 1.2.0 is the
camera preview fix below (pull request #28); the app still reports version 1.2.0.

### Added
- CS 3110 manuscript PDF (`docs/CS3110_Batag_Capstone_Manuscript.pdf`), manuscript version 1.2.1.
- Evidence files made with the course commands: `docs/evidence/pytest.txt`, `coverage.txt`,
  `check_layers.txt` and `trace_check.txt`.
- Planning files: function point count (`docs/planning/function_points.json`), risk scores
  (`docs/planning/risks.csv`) and `tools/pm_toolkit.py` output; release plan in `docs/release/`.
- Pattern cards and diagrams for Observer, Adapter and Strategy, a layer diagram, and a
  basis-path analysis of `WorkoutViewModel.prepare_log`.
- Self-review log (`docs/testing/self_review.md`), filed as GitHub issues with the `self-review` label.

### Fixed
- Camera workout: the preview is shown before counting starts and stays responsive; macOS camera
  dependencies are listed in `pyproject.toml`; the camera view test is skipped when the desktop
  dependencies are missing (pull request #28).

### Changed
- Backend sections of the SRS, architecture document, ADR-002 and ADR-003, and the manuscript rewritten
  to match the deployed code (pull request #26).
- NFR-02 now states a measurable time limit (30 s, or 160 s for the AI coach).
- Evidence files renamed to the course names; old `layer_check.txt` and `pytest_coverage.txt` removed.

## [1.2.0] - 2026-12-04

### Added
- About view (Profile → About AWXCEND) with the app name, release version, team and a bug-report link.
- Summary view (Home or Profile → Summary): the last 7 days of workouts, active days, lifted volume
  and average calories, with bar charts per day and a day-by-day table, all computed from the stored logs.
- Error log file in the user data folder (`awxcend.log`, rotating at 1 MB), with network timeouts,
  connection failures and server errors written to it. No tokens or personal data are logged.
- Data folder helper (`src/data/paths.py`): `FLET_APP_STORAGE_DATA` for packaged apps, else the OS's
  per-user data folder.
- Food search: an async API client with a 10 s timeout and friendly messages for each failure, and a
  SQLite cache that shows saved results with their "last updated" time when the search fails.
- `supabase/schema.sql` and `supabase/seed.sql` (synthetic data only).
- CI checks: ruff, pytest with coverage, the MVVM layer check (`tools/check_layers.py`) and the
  requirement traceability check (`tools/trace_check.py`).
- `LICENSE` (MIT) and this changelog.

### Changed
- Meals, workouts and social moved to MVVM: views draw state, ViewModels hold the rules, repositories
  reach the data.
- CI workflow renamed to `ci.yml`.
- `requirements.txt` and `pyproject.toml` pin exact versions.
- README rewritten with setup, run, test and build steps, architecture, data and privacy, credits,
  the AI use disclosure and known limitations; docstrings on every public class and function.

### Removed
- `.vscode/settings.json` from the repository (editor settings are personal).

## [1.1.0] - 2026-11-17

### Added
- Offline mode: workouts and meals can be logged without internet and sync later, with retry and
  backoff; training plans and routines are cached for offline viewing.
- Social: multiple images per post, post editing, comments with nested replies, comment reactions,
  and editing comments.
- Reports: evidence attachments on user reports and attachments on bug reports.
- Android back button returns to the dashboard from any tab.

### Fixed
- Offline sync stops when the signed-in account changes; malformed cached records are ignored.
- Cancelling an outgoing friend request.

## [1.0.2] - 2026-10-22

### Added
- GPS runs and walks (Train, Run or walk): live distance, time and pace, logged as one workout.
  Only the total distance and time are saved, never the route.
- Editing and deleting your own chat and direct messages; editing logged workouts and meals.
- Terms of Use, Privacy Policy and Cookie Policy, with an 18+ age requirement at sign-up.

### Fixed
- Text boxes accept typing again.

## [1.0.1] - 2026-10-16

### Added
- Moderation sanctions (ban or restrict posting, chat, DMs, friend requests or reporting).
- Account and privacy tools: download your data, hide or delete your account, report a problem.
- Routines, training plan, missions, shop, collection and the dungeon board.
- Deleting a workout (within 24 hours) or a meal.

### Fixed
- Forgot-password flow, duplicate saves, timestamps and phone layouts.

## [1.0.0] - 2026-09-27

### Added
- First release of the Python + Flet rebuild: sign-up and login, workout logging with XP and ranks,
  food search and meal logging, Gymunnity feed and chat, friends and direct messages, leaderboards,
  AI coach, admin panel, and camera rep counting on desktop.

[Unreleased]: https://github.com/rnxee/AWXCEND-V1-G11/compare/v1.2.1...HEAD
[1.2.1]: https://github.com/rnxee/AWXCEND-V1-G11/compare/v1.2.0...v1.2.1
[1.2.0]: https://github.com/rnxee/AWXCEND-V1-G11/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/rnxee/AWXCEND-V1-G11/compare/v1.0.2...v1.1.0
[1.0.2]: https://github.com/rnxee/AWXCEND-V1-G11/compare/v1.0.1...v1.0.2
[1.0.1]: https://github.com/rnxee/AWXCEND-V1-G11/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/rnxee/AWXCEND-V1-G11/releases/tag/v1.0.0
