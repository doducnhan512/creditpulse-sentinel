"""Exact metric definitions. Positive = truth L2 or L3; predicted positive = a pushed L2 or L3."""
import math

LEVELS = ["L0", "L1", "L2", "L3"]
POS = {"L2", "L3"}


def wilson(k: int, n: int, z: float = 1.96):
    """Wilson score interval for a proportion k/n (returns (lo, hi); (0, 1) when n == 0)."""
    if n == 0:
        return (0.0, 1.0)
    p, d = k / n, 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def _ratio(k, n):
    return {"value": (k / n if n else None), "k": k, "n": n, "ci95": [round(x, 3) for x in wilson(k, n)]}


def confusion(truth, pred):
    tp = sum(t in POS and p in POS for t, p in zip(truth, pred, strict=True))
    fp = sum(t not in POS and p in POS for t, p in zip(truth, pred, strict=True))
    fn = sum(t in POS and p not in POS for t, p in zip(truth, pred, strict=True))
    tn = len(truth) - tp - fp - fn
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn}


def binary_report(c):
    p_den, r_den = c["tp"] + c["fp"], c["tp"] + c["fn"]
    prec, rec = (c["tp"] / p_den if p_den else 0.0), (c["tp"] / r_den if r_den else 0.0)
    return {"confusion": c, "precision": _ratio(c["tp"], p_den), "recall": _ratio(c["tp"], r_den),
            "f1": round(2 * prec * rec / (prec + rec), 4) if prec + rec else 0.0,
            "fpr": _ratio(c["fp"], c["fp"] + c["tn"]), "fnr": _ratio(c["fn"], r_den)}


def macro_f1(truth, pred, labels=LEVELS):
    fs = []
    for lab in labels:
        tp = sum(t == lab and p == lab for t, p in zip(truth, pred, strict=True))
        fp = sum(t != lab and p == lab for t, p in zip(truth, pred, strict=True))
        fn = sum(t == lab and p != lab for t, p in zip(truth, pred, strict=True))
        if tp + fp + fn == 0:  # class absent from both truth and prediction: skip
            continue
        fs.append(2 * tp / (2 * tp + fp + fn))
    return round(sum(fs) / len(fs), 4) if fs else 0.0


def ordinal_mae(truth, pred):
    return round(sum(abs(LEVELS.index(t) - LEVELS.index(p)) for t, p in zip(truth, pred, strict=True)) / len(truth), 4)


def latency_days(rows):
    """rows: dicts with truth, pred, timestamp, earliest. Days from earliest detectable date to the alert (replay clock:
    the alert is raised at the event timestamp). Missed positives are censored, reported as a count."""
    import datetime as dt
    d = lambda s: dt.date.fromisoformat(s)
    pos = [r for r in rows if r["truth"] in POS]
    hit = [(d(r["timestamp"]) - d(r["earliest"])).days for r in pos if r["pred"] in POS]
    return {"positives": len(pos), "detected": len(hit), "missed_censored": len(pos) - len(hit),
            "mean_days": round(sum(hit) / len(hit), 2) if hit else None, "max_days": max(hit) if hit else None}
