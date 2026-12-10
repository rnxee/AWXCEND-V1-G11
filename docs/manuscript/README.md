# CS 3110 Capstone Manuscript — where each section lives

The manuscript follows `CS3110_Capstone_Manuscript_Template.docx`. Each template section is drafted in Markdown in this repository, so it can be reviewed in pull requests. The Word file is assembled from these files.

| Template section | File |
|---|---|
| Title, Abstract, Revision History, ToC, AI Use Disclosure, Acknowledgments | [front_matter.md](front_matter.md) |
| Part I — SRS (Introduction, References, Requirements 3.1–3.8, Verification, Appendices A–D) | [../srs/srs.md](../srs/srs.md) |
| Part I — machine-readable requirements and test cases | [../testing/requirements.csv](../testing/requirements.csv), [../testing/test_cases.csv](../testing/test_cases.csv) |
| Part II — QAS, style decision, ADRs, patterns, contracts and security, layer check | [../architecture/architecture.md](../architecture/architecture.md), [../architecture/adr/](../architecture/adr/) |
| Part II §3 — Diagrams (C4, UML, ER) | [../architecture/diagrams.md](../architecture/diagrams.md) |
| Part III — Test plan, design, manual tests, UAT, results, defects, summary, traceability | [../testing/test_report.md](../testing/test_report.md) |
| Part IV — Release plan, estimates, risks, change control, technical debt | [../planning/project_management.md](../planning/project_management.md) |
| Impact, Ethics, and Learning | [impact_ethics_learning.md](impact_ethics_learning.md) |
| References | [../references.md](../references.md) |
| Evidence (tool output) | [../evidence/](../evidence/) |

## Build the Word manuscript

```powershell
py tools/build_manuscript.py "..\CS3110_Capstone_Manuscript_Template.docx"
```

This writes `docs/manuscript/AWXCEND_CS3110_Manuscript.docx`. Open it in Word, right-click the table of contents and choose **Update Field**. If a diagram changes, re-render its PNG into `docs/manuscript/figures/` with mermaid-cli (`npx -p @mermaid-js/mermaid-cli mmdc -i in.mmd -o diagrams_<n>.png -s 2 -b white`).

## Regenerate the evidence

Run these from the project root:

```powershell
python -m coverage run --branch -m pytest -q > docs/evidence/pytest.txt
python -m coverage report -m --include="src/viewmodels/*,src/services/*" > docs/evidence/coverage.txt
python tools/check_layers.py src > docs/evidence/check_layers.txt
python tools/trace_check.py docs/testing/requirements.csv docs/testing/test_cases.csv > docs/evidence/trace_check.txt
py -m ruff check .         > docs/evidence/ruff.txt
node --test backend/supabase/functions/_shared/*.test.ts > docs/evidence/server_rule_tests.txt
```

## What the team still has to supply (search for `[TEAM INPUT]`)

1. Member names, the instructor, and acknowledgments (front matter).
2. Elicitation records E-1 to E-5: real dates, participants and findings (SRS Appendix D). Delete any record that did not happen.
3. Open-issue owners and the SRS self-review sign-off (SRS Appendix C).
4. Manual system tests MTC-01 to MTC-06: run them and record actual results (Part III §3).
5. UAT with 3 non-team adults: consent, the 6 tasks, the SUS scores (Part III §4).
6. Estimates vs actual, using only estimates that were really made (Part IV §2).
7. Risk owners, PR reviewers and review dates (Part IV §3).
8. Each member's own reflection (Impact §6), and the DPO and retention decision (Impact §2).
9. The AI Use Disclosure: who reviewed which part, and any other AI tools members used.
