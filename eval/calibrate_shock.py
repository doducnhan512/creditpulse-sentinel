"""Pick borrower_revenue_scale on the DEV split only (level accuracy over woken dev events). Test split untouched."""
import json
import pathlib
import sys

sys.path.insert(0, ".")
from data import loader
from tier2.graph import Sentinel

GRID = [0.02, 0.05, 0.1, 0.15, 0.2, 0.3]


def run():
    dev = [e for e in loader.events() if e["split"] == "dev"]
    rows = []
    for g in GRID:
        s = Sentinel(run_dir="reports/runs/_calib", audit_path="reports/runs/_calib_audit.jsonl")
        s.ctx.book.cfg["shock"]["borrower_revenue_scale"] = g
        recs = [(e, s.process(e)) for e in dev]
        woken = [(e, r["policy"]["level"]) for e, r in recs if r["gate"]["wake"]]
        acc = sum(lv == e["truth_level"] for e, lv in woken)
        rows.append({"scale": g, "woken": len(woken), "level_exact": acc, "levels": {e["event_id"]: lv for e, lv in woken}})
    best = max(r["level_exact"] for r in rows)
    chosen = max(r["scale"] for r in rows if r["level_exact"] == best)
    out = {"split": "dev only", "grid": rows, "chosen_scale": chosen,
           "caveat": "no dev event with truth L3 passes the gate, so the L3 boundary is NOT calibrated; mock heuristic verdicts"}
    pathlib.Path("reports/results/shock_calibration_v2.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    o = run()
    for r in o["grid"]:
        print(r["scale"], r["level_exact"], "/", r["woken"], r["levels"])
    print("chosen", o["chosen_scale"])
