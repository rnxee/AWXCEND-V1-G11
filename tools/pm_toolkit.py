# ==============================================================================
# CS 3110: Software Engineering 1
# Source   : CS 3110: Laboratory Learning Task 7
# Section  : THE PROJECT MANAGEMENT TOOLKIT
# File     : pm_toolkit.py
# Purpose  : Function Points, COCOMO, PERT, CPM, and risk register toolkit
# ==============================================================================

"""
CS 3110: Software Engineering 1
Tool: Project Management Toolkit (Function Points, COCOMO, PERT, CPM, Risk)
Usage:
  python tools/pm_toolkit.py fp     docs/planning/function_points.json
  python tools/pm_toolkit.py cocomo <KLOC> [organic|semi-detached|embedded]
  python tools/pm_toolkit.py pert   docs/planning/pert.csv     (task,o,m,p)
  python tools/pm_toolkit.py cpm    docs/planning/schedule.csv (id,task,days,predecessors)
  python tools/pm_toolkit.py risk   docs/planning/risks.csv
        (id,risk,category,probability,impact,probability_pct,cost_hours)
Predecessors are separated by ';'. Probability and impact are rated 1 to 5.
"""

import csv
import json
import math
import sys

FP_WEIGHTS = {
    "EI": {"simple": 3, "average": 4, "complex": 6},
    "EO": {"simple": 4, "average": 5, "complex": 7},
    "EQ": {"simple": 3, "average": 4, "complex": 6},
    "ILF": {"simple": 7, "average": 10, "complex": 15},
    "EIF": {"simple": 5, "average": 7, "complex": 10},
}
COCOMO = {"organic": (2.4, 1.05, 2.5, 0.38),
          "semi-detached": (3.0, 1.12, 2.5, 0.35),
          "embedded": (3.6, 1.20, 2.5, 0.32)}


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return [{k.strip(): (v or "").strip() for k, v in row.items()}
                for row in csv.DictReader(handle)]


def cmd_fp(path):
    data = json.load(open(path, encoding="utf-8"))
    ufp, per_type = 0, {}
    for item in data["functions"]:
        kind, level = item["type"].upper(), item["complexity"].lower()
        weight = FP_WEIGHTS[kind][level]
        per_type[kind] = per_type.get(kind, 0) + weight
        ufp += weight
    gsc = data["gsc"]
    if len(gsc) != 14 or not all(0 <= v <= 5 for v in gsc.values()):
        raise ValueError("gsc must rate exactly 14 characteristics from 0 to 5")
    tdi = sum(gsc.values())
    vaf = 0.65 + 0.01 * tdi
    for kind in FP_WEIGHTS:
        if kind in per_type:
            print(f"{kind:<4}{per_type[kind]:>5} FP")
    print(f"UFP = {ufp}, TDI = {tdi}, VAF = {vaf:.2f}, AFP = {ufp * vaf:.1f}")
    if "loc_per_fp" in data:
        loc = ufp * vaf * data["loc_per_fp"]
        print(f"Size at {data['loc_per_fp']} LOC/FP = {loc:,.0f} LOC ({loc / 1000:.2f} KLOC)")


def cmd_cocomo(kloc, mode="organic"):
    if mode not in COCOMO:
        raise ValueError(f"unknown mode '{mode}'; use organic, semi-detached, or embedded")
    a, b, c, d = COCOMO[mode]
    effort = a * float(kloc) ** b
    duration = c * effort ** d
    print(f"Basic COCOMO ({mode}), {float(kloc):.2f} KLOC")
    print(f"Effort   = {effort:.2f} person-months ({effort * 152:,.0f} hours)")
    print(f"Duration = {duration:.2f} months, average staff = {effort / duration:.1f}")


def cmd_pert(path):
    total, variance = 0.0, 0.0
    for row in read_csv(path):
        o, m, p = float(row["o"]), float(row["m"]), float(row["p"])
        if not o <= m <= p:
            raise ValueError(f"{row['task']}: need o <= m <= p")
        te, sd = (o + 4 * m + p) / 6, (p - o) / 6
        total, variance = total + te, variance + sd ** 2
        print(f"{row['task']:<32} TE={te:7.2f}  SD={sd:5.2f}")
    sd_total = math.sqrt(variance)
    print(f"Total TE = {total:.1f}, SD = {sd_total:.2f}, "
          f"about 95% within {total + 1.645 * sd_total:.1f}")


def cmd_cpm(path):
    rows = read_csv(path)
    tasks = {r["id"]: (r["task"], float(r["days"]),
                       [p.strip() for p in r["predecessors"].split(";") if p.strip()])
             for r in rows}
    for tid, (_, _, preds) in tasks.items():
        for p in preds:
            if p not in tasks:
                raise ValueError(f"task {tid}: unknown predecessor {p}")
    order, placed = [], set()
    while len(order) < len(tasks):
        ready = [t for t in tasks if t not in placed and all(p in placed for p in tasks[t][2])]
        if not ready:
            raise ValueError("dependency cycle among: " + ", ".join(t for t in tasks if t not in placed))
        for t in ready:
            order.append(t)
            placed.add(t)
    es, ef = {}, {}
    for t in order:
        es[t] = max((ef[p] for p in tasks[t][2]), default=0.0)
        ef[t] = es[t] + tasks[t][1]
    end = max(ef.values())
    ls, lf = {}, {}
    for t in reversed(order):
        succ = [s for s in tasks if t in tasks[s][2]]
        lf[t] = min((ls[s] for s in succ), default=end)
        ls[t] = lf[t] - tasks[t][1]
    print(f"{'ID':<5}{'Task':<30}{'Days':>5}{'ES':>6}{'EF':>6}{'LS':>6}{'LF':>6}{'Slack':>7}")
    for t in order:
        slack = ls[t] - es[t]
        mark = "  *" if abs(slack) < 1e-9 else ""
        print(f"{t:<5}{tasks[t][0]:<30}{tasks[t][1]:>5g}{es[t]:>6g}{ef[t]:>6g}"
              f"{ls[t]:>6g}{lf[t]:>6g}{slack:>7g}{mark}")
    critical = [t for t in order if abs(ls[t] - es[t]) < 1e-9]
    print(f"Critical path: {' -> '.join(critical)}; duration {end:g} days")


def cmd_risk(path):
    risks = read_csv(path)
    for r in risks:
        r["p"], r["i"] = int(r["probability"]), int(r["impact"])
        if not (1 <= r["p"] <= 5 and 1 <= r["i"] <= 5):
            raise ValueError(f"{r['id']}: probability and impact must be 1 to 5")
        r["re"] = float(r["probability_pct"]) / 100 * float(r["cost_hours"])
    risks.sort(key=lambda r: (-r["p"] * r["i"], -r["re"]))
    print(f"{'ID':<5}{'Score':>6}{'RE(h)':>8}  Risk")
    for r in risks:
        print(f"{r['id']:<5}{r['p'] * r['i']:>6}{r['re']:>8.1f}  {r['risk']} [{r['category']}]")
    print("\nHeat map (rows: probability 5..1, columns: impact 1..5)")
    for p in range(5, 0, -1):
        cells = [",".join(r["id"] for r in risks if r["p"] == p and r["i"] == i) or "."
                 for i in range(1, 6)]
        print(f"  P{p} |" + "|".join(f"{c:^7}" for c in cells) + "|")
    top = sorted(risks, key=lambda r: -r["re"])[:5]
    print(f"\nContingency reserve (top {len(top)} by exposure): "
          f"{sum(r['re'] for r in top):.1f} hours")


def main(argv):
    if len(argv) < 3 or argv[1] not in ("fp", "cocomo", "pert", "cpm", "risk"):
        print(__doc__)
        return 2
    try:
        {"fp": cmd_fp, "cocomo": cmd_cocomo, "pert": cmd_pert,
         "cpm": cmd_cpm, "risk": cmd_risk}[argv[1]](*argv[2:])
    except KeyError as error:
        print(f"ERROR: missing or unknown field {error}")
        return 1
    except (ValueError, FileNotFoundError) as error:
        print(f"ERROR: {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
