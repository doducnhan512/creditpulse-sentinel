"""Tier 1 quantitative detectors. Every function uses only data up to the evaluation row (no look-ahead).

shortcut: Isolation Forest 'top contributing features' = features ranked by robust |z| (a proxy, not SHAP).
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

CFG = {"z_window": 60, "z_flag": 3.5, "ewma_lambda": 0.2, "ewma_L": 3.0, "ewma_base": 40,
       "contamination": "auto", "seed": 0, "min_rows": 60}
FEATS = ["log_ret", "ln_vol_ratio", "gap", "drawdown"]


def features(df: pd.DataFrame) -> pd.DataFrame:
    """Per-day features for ONE issuer (columns date, open, close, volume), sorted by date."""
    d = df.sort_values("date").reset_index(drop=True)
    f = pd.DataFrame({"date": d["date"]})
    f["log_ret"] = np.log(d["close"] / d["close"].shift(1))
    f["ln_vol_ratio"] = np.log(d["volume"] / d["volume"].rolling(20).median().shift(1))  # prior-20d median
    f["gap"] = d["open"] / d["close"].shift(1) - 1
    f["drawdown"] = d["close"] / d["close"].rolling(60, min_periods=20).max() - 1
    f["roll_vol"] = f["log_ret"].rolling(20).std()
    return f


def robust_z_last(x: pd.Series, window=CFG["z_window"]) -> float:
    """z = 0.6745 * (x - median) / MAD of the last point against the PRIOR window."""
    prev = x.iloc[-window - 1:-1].dropna()
    if len(prev) < 20:
        return 0.0
    med = prev.median()
    mad = (prev - med).abs().median()
    return float(0.6745 * (x.iloc[-1] - med) / mad) if mad > 0 else 0.0


def ewma_chart(x, lam=CFG["ewma_lambda"], L=CFG["ewma_L"], base=CFG["ewma_base"]) -> dict:
    """EWMA control chart with time-varying limits; baseline = first `base` valid points.

    Returns ratio = |ewma - mu| / limit at the last point, and the run of consecutive breaches ending there.
    """
    x = np.asarray(pd.Series(x).dropna(), dtype=float)
    if len(x) <= base + 1:
        return {"ratio": 0.0, "run": 0}
    mu, sd = x[:base].mean(), max(x[:base].std(ddof=1), 1e-9)
    z, run, ratio = mu, 0, 0.0
    for t, v in enumerate(x[base:], start=1):
        z = lam * v + (1 - lam) * z
        limit = L * sd * np.sqrt(lam / (2 - lam) * (1 - (1 - lam) ** (2 * t)))
        ratio = abs(z - mu) / limit
        run = run + 1 if ratio > 1 else 0
    return {"ratio": float(ratio), "run": int(run)}


def iforest_pct(f: pd.DataFrame, cfg=CFG) -> float:
    """Percentile of the last row's anomaly score among OUT-OF-SAMPLE training scores.

    Fit only on rows strictly before the last row, 2-fold interleaved: each training row is scored by the model
    that did not see it; the last row is scored by both and averaged. In-sample scoring would inflate percentiles.
    """
    ok = f.dropna(subset=FEATS)
    train, last = ok.iloc[:-1][FEATS], ok.iloc[[-1]][FEATS]
    if len(train) < cfg["min_rows"] - 20:
        return 0.0
    folds = [train.iloc[0::2], train.iloc[1::2]]
    ms = [IsolationForest(n_estimators=100, contamination=cfg["contamination"], random_state=cfg["seed"]).fit(x)
          for x in folds]
    oos = np.concatenate([-ms[1].score_samples(folds[0]), -ms[0].score_samples(folds[1])])
    s_last = float(np.mean([-m.score_samples(last)[0] for m in ms]))
    return float((oos < s_last).mean())


def _clip(v):
    return float(min(1.0, max(0.0, v)))


def packet(market: pd.DataFrame, borrower: pd.DataFrame, ts) -> dict:
    """Hard-signal packet for one issuer/borrower as known at `ts`: anomaly_score in [0,1], reason, components."""
    ts = pd.Timestamp(ts)
    m, b = market[market["date"] <= ts], borrower[borrower["date"] <= ts].sort_values("date")
    f = features(m)
    if len(f) < CFG["min_rows"]:
        return {"anomaly_score": 0.0, "reason": "insufficient history", "components": {}, "run_days": 0, "top_features": []}
    zs = {c: robust_z_last(f[c]) for c in FEATS}
    top = sorted(zs, key=lambda c: -abs(zs[c]))
    vol_ew = ewma_chart(f["ln_vol_ratio"])
    liq_ew = ewma_chart(b["liquidity_ratio"].diff())  # level is autocorrelated; its daily change is ~iid
    dq = float(b["delinquency_days"].iloc[-1]) if len(b) else 0.0
    comp = {"robust_z": _clip((max(abs(v) for v in zs.values()) - 2) / 5),
            "ewma_volume": _clip((vol_ew["ratio"] - 0.8) / 0.4),
            "ewma_liquidity": _clip((liq_ew["ratio"] - 0.8) / 0.4),
            "iforest": _clip((iforest_pct(f) - 0.9) / 0.1),
            "delinquency": _clip(dq / 10) if dq >= 3 else 0.0}
    score = 1 - float(np.prod([1 - v for v in comp.values()]))  # noisy-OR of components
    why = [f"{c} z={zs[c]:+.1f}" for c in top[:2] if abs(zs[c]) >= 2]
    if comp["ewma_liquidity"] > 0.3:
        why.append(f"liquidity ratio drifting (EWMA {liq_ew['ratio']:.1f}x limit)")
    if comp["ewma_volume"] > 0.3:
        why.append(f"volume trend (EWMA {vol_ew['ratio']:.1f}x limit)")
    if dq >= 3:
        why.append(f"delinquency {dq:.0f} days")
    return {"anomaly_score": round(score, 4), "reason": "; ".join(why) or "within normal range",
            "components": {k: round(v, 3) for k, v in comp.items()}, "top_features": top[:3],
            "run_days": max(vol_ew["run"], liq_ew["run"])}
