# Changelog

All notable changes to AWXCEND are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Error log file in the user data folder (`awxcend.log`, rotating at 1 MB), with network timeouts,
  connection failures and server errors written to it. No tokens or personal data are logged.
- Data folder helper (`src/data/paths.py`): `FLET_APP_STORAGE_DATA` for packaged apps, else the OS's
  per-user data folder.
- Coverage report (`pytest-cov`) in CI, and `ruff` linting in CI.
- `LICENSE` (MIT) and this changelog.

### Changed
- CI workflow renamed to `ci.yml`; it runs ruff, pytest with coverage, and the server rule tests.
- `requirements.txt` and `pyproject.toml` pin exact versions, including `flet-desktop`, `flet-cli`,
  `flet-charts`, `pytest-cov` and `ruff`.
- Code style: `ruff check .` reports no problems.

### Removed
- `.vscode/settings.json` from the repository (editor settings are personal).

## [1.1.1] - 2026-12-04

### Added
- Workout repository and Flet-free ViewModel for validation, CRUD, and offline synchronization.
- Social repository/ViewModel boundary for community requests.
- Root Supabase schema and synthetic seed exports for CCCS 106 submission.

### Changed
- The final package version is aligned across `pyproject.toml`, the About view, and the release plan.
- Coverage reporting now requires at least 70 percent.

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

[Unreleased]: https://github.com/rnxee/AWXCEND-V1-G11/compare/v1.1.1...HEAD
[1.1.1]: https://github.com/rnxee/AWXCEND-V1-G11/compare/v1.1.0...v1.1.1
[1.1.0]: https://github.com/rnxee/AWXCEND-V1-G11/compare/v1.0.2...v1.1.0
[1.0.2]: https://github.com/rnxee/AWXCEND-V1-G11/compare/v1.0.1...v1.0.2
[1.0.1]: https://github.com/rnxee/AWXCEND-V1-G11/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/rnxee/AWXCEND-V1-G11/releases/tag/v1.0.0
