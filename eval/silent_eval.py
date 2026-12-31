"""Silent-distress stream, label-free: ground truth = the planted anomaly start days in scripts/build_book.py.
Scans trading days 60..89 for every borrower; reports first-alert lag and false alerts on calm borrower-days."""
import json
import pathlib
import sys

sys.path.insert(0, ".")
from data import loader
from tier1.detectors import packet
from tier2.silent import scan

PLANTED = {"B06": 50, "B09": 70, "B08": 80, "B04": 78, "B01": 75, "B07": 85}  # trading-day index of the planted start
DAYS = range(60, 90)


def run():
    m, b = loader.series("market"), loader.series("borrower_series")
    days = sorted(m["date"].unique())
    ids = [x["borrower_id"] for x in loader.portfolio()]

    def pk(i, ts):
        return packet(m[m.issuer == i], b[b.borrower_id == i], ts)

    first, calm_alerts, calm_days, alerts_by_day = {}, 0, 0, {}
    for k in DAYS:
        for a in scan(pk, ids, days[k]):
            i = a["borrower_id"]
            alerts_by_day.setdefault(i, []).append(k)
            if i in PLANTED and k >= PLANTED[i]:
                first.setdefault(i, k)
        for i in ids:
            if i not in PLANTED or k < PLANTED[i]:
                calm_days += 1
                calm_alerts += k in alerts_by_day.get(i, [])
    rows = {i: {"planted_start": s, "scan_from": max(s, DAYS.start), "first_alert": first.get(i),
                "lag_days": (first[i] - max(s, DAYS.start)) if i in first else None, "detected": i in first}
            for i, s in PLANTED.items()}
    out = {"planted": rows, "detected": sum(r["detected"] for r in rows.values()), "n_planted": len(PLANTED),
           "calm_borrower_days": calm_days, "false_alert_days": calm_alerts,
           "false_alert_rate": round(calm_alerts / calm_days, 4) if calm_days else None,
           "alert_borrower_days_total": sum(len(v) for v in alerts_by_day.values()),
           "note": "ground truth = planted anomalies authored by the system designer (synthetic); B06 started before the scan window"}
    pathlib.Path("reports/results/silent.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    o = run()
    print({k: v for k, v in o.items() if k != "planted"})
    for i, r in o["planted"].items():
        print(i, r)
