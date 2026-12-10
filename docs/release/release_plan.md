# AWXCEND Release Plan

Source: Part IV §1 of the Capstone Manuscript. CHANGELOG: [../../CHANGELOG.md](../../CHANGELOG.md).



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
