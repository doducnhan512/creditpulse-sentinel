"""Run systems A, B, C and ablations on the 25 frozen events; write reports/results/{benchmark.json,results.csv,error_analysis.md}.

python eval/benchmark.py [--mode mock|replay|record] [--repeats N]
In mock mode every LLM-like component is a designer-written keyword heuristic: numbers are PLUMBING checks only.
"""
import argparse
import csv
import hashlib
import json
import pathlib
import statistics
import sys

sys.path.insert(0, ".")
from data import loader
from eval import baselines, impact
from eval import metrics as M
from llm.client import LLM, load_settings
from tier2 import policy
from tier2.graph import Sentinel
from tier2.tools.simulator import Book

OUT = pathlib.Path("reports/results")
RECIP = {k: v["recipient"] for k, v in policy.CFG["levels"].items()}
SRC_TYPES = {"filing", "press_release", "news", "forum", "social", "digest"}


def _run_sentinel(mode, tag, **kw):
    s = Sentinel(mode=mode, audit_path=f"reports/runs/bench_{tag}/audit.jsonl", run_dir=f"reports/runs/bench_{tag}", **kw)
    # Benchmarking cannot provide a real reviewer. Pass an explicit simulated
    # approval so the run completes, and disclose that it is not a human action.
    recs = {e["event_id"]: s.process(e, decision={"decision": "approve", "simulated": True})
            for e in loader.events()}
    return s, recs


def _row_c(e, r):
    woke = r["gate"]["wake"]
    n = r.get("notification")
    return {"pred": r["policy"]["level"] if woke else "L0", "recipient": n["recipient"] if n else None,
            "woken": woke, "flags": r.get("flags", [])}


def _split_report(events, rows):
    out = {}
    for sp in ("dev", "test", "all"):
        ev = [e for e in events if sp == "all" or e["split"] == sp]
        t, p = [e["truth_level"] for e in ev], [rows[e["event_id"]]["pred"] for e in ev]
        out[sp] = {"n": len(ev), **M.binary_report(M.confusion(t, p)), "macro_f1_4class": M.macro_f1(t, p),
                   "ordinal_mae": M.ordinal_mae(t, p),
                   "latency": M.latency_days([{"truth": e["truth_level"], "pred": rows[e["event_id"]]["pred"],
                                               "timestamp": e["timestamp"], "earliest": e["earliest_detectable_date"]} for e in ev])}
    return out


def evaluate(mode):
    events, book = loader.events(), Book.load()
    market = loader.series("market")
    name2id = {b["name"]: b["borrower_id"] for b in loader.portfolio()}
    gnames = {n["name"] for n in loader.graph()["nodes"]}
    cfg = {**load_settings(), "mode": mode}
    systems, tokens, runs = {}, {"A_static_rules": 0}, {}
    systems["A_static_rules"] = {e["event_id"]: {"pred": baselines.system_a(e, market, name2id, gnames), "recipient": None}
                                 for e in events}
    llm_b = LLM(cfg)
    b = {}
    for e in events:
        lvl, flag = baselines.system_b(llm_b, e)
        b[e["event_id"]] = {"pred": lvl, "flags": [flag] if flag else []}
    systems["B_single_llm"] = b
    tokens["B_single_llm"] = llm_b.meter.tokens_in + llm_b.meter.tokens_out
    for tag, kw in [("C_v1", {"gate_mode": "v1", "policy_v": 1}), ("C_sentinel", {}), ("C_no_skeptic", {"skeptic_enabled": False}),
                      ("C_no_gate", {"gate_enabled": False})]:
        s, recs = _run_sentinel(mode, tag, **kw)
        runs[tag] = (s, recs)
        systems[tag] = {i: _row_c(r["event"], r) for i, r in recs.items()}
        tokens[tag] = s.ctx.llm.meter.tokens_in + s.ctx.llm.meter.tokens_out
    for rows in systems.values():  # push recipient for baselines = role of predicted level
        for r in rows.values():
            r.setdefault("recipient", None)
            if r["recipient"] is None and r["pred"] in M.POS:
                r["recipient"] = RECIP[r["pred"]]
    return events, book, systems, tokens, runs


def focuses(events, book, systems, tokens, runs):
    recs = runs["C_sentinel"][1]
    _, recs_ng = runs["C_no_gate"]  # every event reaches the Mapper in this run
    ev = {e["event_id"]: e for e in events}
    gnames = {n["name"] for n in loader.graph()["nodes"]}
    # (1) coverage
    ok_src = {e["source_type"] for e in events if e["event_id"] in recs}
    linked = [r for r in recs_ng.values() if r["mapping"]["relevance"] > 0]
    ent_types = {r["hit"]["type"] for r in linked if r.get("hit")}
    handled = {e["trap_type"] for e in events if e["event_id"] in recs}
    cov = {"source_types": [len(ok_src & SRC_TYPES), len(SRC_TYPES)], "entity_types_linked": [len(ent_types), 2],
           "event_types_handled": [len(handled), 7], "events_linked_to_book": [len(linked), len(events)]}
    # (3) relevance accuracy: truth = entity exists in portfolio/graph (data-derived; only 1 irrelevant event)
    tp = sum(1 for i, r in recs_ng.items() if r["mapping"]["relevance"] > 0 and ev[i]["entity_hint"] in gnames)
    fp = sum(1 for i, r in recs_ng.items() if r["mapping"]["relevance"] > 0 and ev[i]["entity_hint"] not in gnames)
    fn = sum(1 for i, r in recs_ng.items() if r["mapping"]["relevance"] == 0 and ev[i]["entity_hint"] in gnames)
    rel = {"tp": tp, "fp": fp, "fn": fn, "irrelevant_events": sum(e["entity_hint"] not in gnames for e in events),
           "precision": M._ratio(tp, tp + fp), "recall": M._ratio(tp, tp + fn)}
    # (6) proactive push: truth L2/L3 pushed to the role of the TRUTH level within SLA (replay clock: pushed_at == event time)
    pos = [e for e in events if e["truth_level"] in M.POS]
    good = [e for e in pos if (n := recs[e["event_id"]].get("notification")) and n["recipient"] == RECIP[e["truth_level"]]
            and n["pushed_at"] == e["timestamp"]]
    anyp = [e for e in pos if recs[e["event_id"]].get("notification")]
    push = {"pushed_to_correct_role_within_sla": M._ratio(len(good), len(pos)), "pushed_any": M._ratio(len(anyp), len(pos))}
    lat_s = [r["latency_s"] for r in recs.values() if r["gate"]["wake"]]
    return {"1_monitoring_coverage": cov, "2_timeliness": {"detection_latency_days": {k: _split(events, systems[k], "latency")
            for k in systems}, "pipeline_seconds_per_woken_event_mean": round(statistics.mean(lat_s), 3) if lat_s else None,
            "note": "replay clock: alerts are raised at the event timestamp; mock mode has no LLM network latency"},
            "3_relevance_accuracy": rel, "5_impact_depth": {"fixture_checklist": impact.checklist(book),
            "alert_completeness": impact.alert_completeness(list(recs.values())),
            "note": "checklist reuses the unit-test fixtures: it shows the simulator stays exact, not independent validation"},
            "6_proactive_push": push}


def _split(events, rows, key):
    return {sp: M.latency_days([{"truth": e["truth_level"], "pred": rows[e["event_id"]]["pred"], "timestamp": e["timestamp"],
            "earliest": e["earliest_detectable_date"]} for e in events if sp == "all" or e["split"] == sp])
            for sp in ("dev", "test", "all")}


def token_section(tokens, systems, events):
    n, woken = len(events), sum(r["woken"] for r in systems["C_sentinel"].values())
    cal = json.loads((OUT / "tier1_calibration.json").read_text())
    per_woken = tokens["C_sentinel"] / woken if woken else 0
    per_event_b = tokens["B_single_llm"] / n
    proj = per_woken * cal["background_pass_through"]
    return {"tokens_total": tokens, "tokens_per_1000_events_measured": {k: round(v / n * 1000) for k, v in tokens.items()},
            "events_woken_C": woken, "avoided_agent_runs_C": n - woken,
            "measured_reduction_C_vs_B": round(1 - tokens["C_sentinel"] / tokens["B_single_llm"], 4) if tokens["B_single_llm"] else None,
            "projection_tokens_per_1000_background_events_C": round(proj * 1000),
            "projection_reduction_vs_B": round(1 - proj / per_event_b, 4) if per_event_b else None,
            "projection_definition": f"C tokens per woken event x background gate pass-through {cal['background_pass_through']} vs B reading "
                                     "every event; PROJECTION on a synthetic calm stream, not a measurement",
            "caveat": "mock mode: token counts are len/4 estimates of real prompts plus canned replies; USD not computed (prices are placeholders)"}


def error_analysis(events, systems, runs):
    lines = ["# Error analysis (system C_sentinel; every event where the pushed/not-pushed decision or the level differs from truth)\n"]
    recs = runs["C_sentinel"][1]
    for e in events:
        r, row = recs[e["event_id"]], systems["C_sentinel"][e["event_id"]]
        binary_wrong = (e["truth_level"] in M.POS) != (row["pred"] in M.POS)
        if row["pred"] == e["truth_level"] and not binary_wrong:
            continue
        if not r["gate"]["wake"]:
            cause = f"gate skipped: {r['gate']['reasons'][0]} (score {r['gate']['anomaly_score']})"
        else:
            cause = (f"verdict {r['verdict']['label']} -> policy {r['policy']['level']}: " + "; ".join(r["policy"]["reasons"]))
        kind = "BINARY ERROR" if binary_wrong else "level mismatch"
        lines.append(f"- **{e['event_id']}** [{e['split']}, {e['trap_type']}] truth {e['truth_level']}, predicted {row['pred']} "
                     f"({kind}). Cause: {cause}. Label rationale: {e['truth_rationale']}")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="mock")
    ap.add_argument("--repeats", type=int, default=1)
    a = ap.parse_args()
    f1s = {}
    for k in range(a.repeats):
        events, book, systems, tokens, runs = evaluate(a.mode)
        for name, rows in systems.items():
            for sp, rep in _split_report(events, rows).items():
                f1s.setdefault(f"{name}/{sp}", []).append(rep["f1"])
    report = {k: _split_report(events, v) for k, v in systems.items()}
    res = {"provenance": {"llm_mode": a.mode, "llm_is_real": a.mode != "mock", "n_events": len(events), "repeats": a.repeats,
                          "events_sha256": hashlib.sha256(pathlib.Path("data/events.json").read_bytes()).hexdigest(),
                          "WARNING": "pilot benchmark, n=25, synthetic, labels by the designer" + (
                              "; MOCK MODE: all LLM-like components are designer-written heuristics, results are plumbing checks, "
                              "NOT evidence of LLM performance" if a.mode == "mock" else "")},
           "systems": report,
           "f1_repeat_stats": {k: {"mean": round(statistics.mean(v), 4), "sd": round(statistics.pstdev(v), 4), "runs": len(v)}
                               for k, v in f1s.items()},
           "official_focuses": focuses(events, book, systems, tokens, runs), "tokens": token_section(tokens, systems, events),
           "focus_4_risk_classification": {k: {sp: {"macro_f1_4class": r[sp]["macro_f1_4class"], "ordinal_mae": r[sp]["ordinal_mae"]}
                                               for sp in r} for k, r in report.items()},
           "focus_7_fp_fn": {k: {sp: {"fpr": r[sp]["fpr"], "fnr": r[sp]["fnr"]} for sp in r} for k, r in report.items()}}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "benchmark.json").write_text(json.dumps(res, indent=1, default=str))
    (OUT / "error_analysis.md").write_text(error_analysis(events, systems, runs))
    with (OUT / "results.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["system", "split", "n", "tp", "fp", "fn", "tn", "precision", "recall", "f1", "fpr", "fnr", "macro_f1_4class",
                    "ordinal_mae", "mean_latency_days", "llm_mode"])
        for name, r in report.items():
            for sp, x in r.items():
                c = x["confusion"]
                w.writerow([name, sp, x["n"], c["tp"], c["fp"], c["fn"], c["tn"], x["precision"]["value"], x["recall"]["value"],
                            x["f1"], x["fpr"]["value"], x["fnr"]["value"], x["macro_f1_4class"], x["ordinal_mae"],
                            x["latency"]["mean_days"], a.mode])
    print("written", OUT / "benchmark.json")


if __name__ == "__main__":
    main()
