"""Check requirement-to-test traceability.

Reads docs/testing/requirements.csv and docs/testing/test_cases.csv and checks that:
  1. every requirement lists at least one test case, and every listed test case exists;
  2. every test case points back to a requirement that exists and that lists it;
  3. every automated test case points to a test that exists (a pytest function or a file).

Run from the project root:  py tools/trace_check.py
Exit code 0 when everything traces, 1 otherwise.
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTING = ROOT / "docs" / "testing"


def read(name: str) -> list[dict[str, str]]:
    with (TESTING / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_exists(reference: str) -> bool:
    path, _, func = reference.partition("::")
    file = ROOT / path
    if not file.is_file():
        return False
    if not func:
        return True
    return re.search(rf"^(async )?def {re.escape(func)}\(", file.read_text(encoding="utf-8"), re.MULTILINE) is not None


def main() -> int:
    reqs = {r["id"]: r for r in read("requirements.csv")}
    cases = {c["tc_id"]: c for c in read("test_cases.csv")}
    problems = []
    for rid, req in reqs.items():
        listed = [t for t in req["test_cases"].split(";") if t]
        if not listed:
            problems.append(f"{rid}: no test case")
        problems += [f"{rid}: lists {t}, which does not exist" for t in listed if t not in cases]
    for tid, case in cases.items():
        rid = case["requirement"]
        if rid not in reqs:
            problems.append(f"{tid}: requirement {rid} does not exist")
        elif tid not in reqs[rid]["test_cases"].split(";"):
            problems.append(f"{tid}: {rid} does not list it")
        if case["kind"] == "auto" and not test_exists(case["reference"]):
            problems.append(f"{tid}: test {case['reference']} not found")
    auto = sum(c["kind"] == "auto" for c in cases.values())
    print(f"Traceability: {len(reqs)} requirements, {len(cases)} test cases ({auto} automated, {len(cases) - auto} manual)")
    for p in problems:
        print("  PROBLEM", p)
    print("All requirements trace to tests." if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
