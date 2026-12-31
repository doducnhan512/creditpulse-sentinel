"""Calibrate the gate threshold on a CALM background stream (no labelled event used), then report gate
behaviour on the 25 events, dev and test separately. Writes reports/results/tier1_calibration.json and tier1.json."""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, ".")
from data import loader
from tier1.detectors import packet
from tier1.gate import Gate

OUT = pathlib.Path("reports/results")
BG_IDX = range(60, 70)  # trading days 60..69: after the 60-row warm-up, before every planted anomaly except B06's
BG_SKIP = {"B06"}  # B06 has a planted slow-burn drift from day 50 (documented in scripts/build_book.py)
QUANT = 0.95


def run():
    market, bser = loader.series("market"), loader.series("borrower_series")
    pf = loader.portfolio()
    name2id = {b["name"]: b["borrower_id"] for b in pf}
    days = sorted(market["date"].unique())
    bg = [packet(market[market.issuer == i], bser[bser.borrower_id == i], days[k])["anomaly_score"]
          for i in name2id.values() if i not in BG_SKIP for k in BG_IDX]
    thr = round(float(np.quantile(bg, QUANT)), 4)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tier1_calibration.json").write_text(json.dumps(
        {"gate_threshold": thr, "method": f"{QUANT:.0%} quantile of anomaly_score on calm background days 60-69, B06 excluded",
         "n_background_samples": len(bg), "background_pass_through": round(float(np.mean(np.array(bg) >= thr)), 3),
         "background_score_max": round(float(max(bg)), 4)}, indent=1))
    gate, rows = Gate(thr=thr), []
    for e in loader.events():
        i = name2id.get(e["entity_hint"])
        pkt = packet(market[market.issuer == i], bser[bser.borrower_id == i], e["timestamp"]) if i else None
        d = gate.decide(e, pkt)
        rows.append({"event_id": e["event_id"], "split": e["split"], "truth": e["truth_level"], "trap": e["trap_type"],
                     "wake": d["wake"], "reasons": d["reasons"], "score": d["anomaly_score"]})
    summ = {}
    for sp in ("dev", "test"):
        r = [x for x in rows if x["split"] == sp]
        pos, neg = [x for x in r if x["truth"] in ("L2", "L3")], [x for x in r if x["truth"] not in ("L2", "L3")]
        summ[sp] = {"n": len(r), "positives": len(pos), "positives_woken": sum(x["wake"] for x in pos),
                    "negatives": len(neg), "negatives_woken": sum(x["wake"] for x in neg),
                    "missed_positives": [x["event_id"] for x in pos if not x["wake"]]}
    out = {"threshold": thr, "events": rows, "summary": summ, "skipped": gate.skipped, "woken": gate.woken,
           "note": "pilot; n=25; threshold calibrated on calm background only, never on events"}
    (OUT / "tier1.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    o = run()
    print(json.dumps({k: o[k] for k in ("threshold", "summary", "skipped", "woken")}, indent=1))
    print(pathlib.Path("reports/results/tier1_calibration.json").read_text())
