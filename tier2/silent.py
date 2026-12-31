"""Silent-distress stream: signal-only alerts for a borrower with NO news item (persistent hard-signal breach)."""


def scan(packet_fn, borrower_ids, ts, persistent_days=5):
    out = []
    for b in borrower_ids:
        p = packet_fn(b, ts)
        if p["run_days"] >= persistent_days or p["components"].get("delinquency", 0) >= 0.5:
            out.append({"borrower_id": b, "ts": str(ts), "reason": p["reason"], "components": p["components"]})
    return out
