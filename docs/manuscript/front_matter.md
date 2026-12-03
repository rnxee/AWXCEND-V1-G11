# Front Matter

## Title page

**AWXCEND: A Gamified, Offline-Tolerant Fitness and Nutrition Application — Software Requirements, Architecture, Testing and Project Management**

| | |
|---|---|
| Course | CS 3110 — Software Engineering (Capstone) |
| Team | Apollo |
| Members | Gelorenz D. Sta. Ana · Renz Angelo S. Priela · **[TEAM INPUT: other members]** |
| Instructor | **[TEAM INPUT]** |
| Date | December 2026 |
| Repository | https://github.com/rnxee/AWXCEND-V1-G11 |

## Abstract

*About 230 words. Adjust it if the final numbers change.*

Many beginners stop training because progress is hard to see. Fitness apps also tend to lose logged data when the gym's mobile signal drops. AWXCEND addresses both problems. It is a fitness and nutrition app for Android and Windows that works like a role-playing game: players log workouts and meals and earn experience, ranks and in-game gold for them. The app also provides a moderated community, GPS run tracking, and camera-based rep counting that runs on the device.

This manuscript documents how the team specified, designed, verified and managed the system.
- **Requirements:** 39 requirements written as EARS "shall" statements in an ISO/IEC/IEEE 29148 specification. Each one has a measurable fit criterion.
- **Architecture:** chosen with a weighted decision matrix and recorded in four architecture decision records. The client is a layered Model–View–ViewModel (MVVM) Flet application over a serverless Supabase backend. Every write goes through one of 66 Edge Functions behind Row Level Security, with per-user rate limits.
- **Quality targets:** seven quality-attribute scenarios based on ISO/IEC 25010:2023.
- **Verification:**
  - 197 automated client tests and 9 server rule tests, all passing;
  - a requirement-to-test traceability check (39 requirements, 67 test cases) and an MVVM layer check, both run in continuous integration;
  - planned manual system tests and acceptance testing with three users.
- **Results:** the layers moved to MVVM reach 90–100 % branch-aware coverage. The first layer check found three real violations, which were fixed. Ten defects are logged, with no open critical ones.
- **Project management:** four releases in seven weeks, with risks and technical debt tracked.

The manuscript closes with the system's privacy obligations under the Philippine Data Privacy Act and with the team's lessons learned.

**Keywords:** software requirements specification, MVVM, offline-first, gamification, Supabase, traceability

## Document Revision History

| Version | Date | Author | Changes |
|---|---|---|---|
| 0.1 | **[TEAM INPUT]** (midterm) | **[TEAM INPUT]** | Midterm SRS draft |
| 1.0 | 2026-12-03 | Gelorenz D. Sta. Ana | Full draft of Parts I–IV, traceability and layer checks, evidence |
| 1.1 | **[TEAM INPUT]** | **[TEAM INPUT]** | Manual test results, UAT, estimates, elicitation records filled in |

## Table of Contents

In Word, generate the table of contents from the headings: References → Table of Contents. Do not type it by hand.

## AI Use Disclosure

The course allows AI tools if their use is disclosed. Every member must be able to explain the work submitted. The table below records each use.

| Tool | Task | How the output was checked |
|---|---|---|
| Claude (Anthropic), AI coding assistant | Drafted the wording of Parts I–IV from the project's code, migrations, tests and git history; drafted the Mermaid diagram sources | Every number (limits, rate limits, counts, coverage, dates) was checked against the source files and tool output in `docs/evidence/`; claims the code does not support were removed. **[TEAM INPUT: who reviewed which part, and when]** |
| Claude (Anthropic) | Wrote `tools/check_layers.py` and `tools/trace_check.py`, and the MVVM refactor of the meals feature | Code reviewed in pull requests; ruff, the 197 tests and both checks run in CI |
| Claude (Anthropic), research mode | Found and checked the publication details of the cited standards (ISO/IEC/IEEE 29148, ISO/IEC 25010, OWASP Top 10:2025, WCAG 2.1, EARS, NPC Circular 16-03) | Checked against the publishers' pages; see the † marks in the References |
| **[TEAM INPUT: any other tool, e.g. Copilot or ChatGPT, used by any member]** | | |

**Not done with AI:**
- the elicitation interviews and survey;
- the manual system tests;
- user acceptance testing;
- the estimates;
- the team's reflections in "Impact, Ethics, and Learning" §6.

These must be the team's own work.

## Acknowledgments

**[TEAM INPUT]**: thank the instructor, the testers and UAT participants (only with their permission), and anyone else who helped.
