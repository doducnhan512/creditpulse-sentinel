import numpy as np
import pandas as pd
import pytest

from data import loader
from tier1.detectors import ewma_chart, packet, robust_z_last
from tier1.gate import Gate, filing_types

M, B = loader.series("market"), loader.series("borrower_series")
DAYS = sorted(M["date"].unique())


def pk(i, ts, m=M):
    return packet(m[m.issuer == i], B[B.borrower_id == i], ts)


def test_robust_z_spike_and_flat():
    rng = np.random.default_rng(1)
    base = pd.Series(rng.normal(0, 1, 80))
    assert abs(robust_z_last(base)) < 3.5
    spiked = pd.concat([base, pd.Series([12.0])], ignore_index=True)
    assert robust_z_last(spiked) >= 3.5
    assert robust_z_last(pd.Series([1.0] * 80)) == 0.0  # MAD = 0 -> no division blow-up


def test_ewma_quiet_vs_drift():
    rng = np.random.default_rng(2)
    quiet = rng.normal(0, 1, 120)
    assert ewma_chart(quiet)["run"] == 0
    drift = np.r_[quiet[:80], rng.normal(0, 1, 40) + np.linspace(0, 3, 40)]
    r = ewma_chart(drift)
    assert r["ratio"] > 1 and r["run"] >= 5


def test_no_lookahead_in_packet():
    ts = DAYS[80]
    future = M.copy()
    future.loc[future["date"] > ts, ["close", "volume"]] *= 100  # wreck every row after ts
    assert pk("B04", ts)["anomaly_score"] == pk("B04", ts, future)["anomaly_score"]


def test_planted_anomalies_detected():
    p = pk("B04", "2026-11-16")  # volume surge + price drops planted in the last 12 days
    assert p["components"]["ewma_volume"] > 0.5 and "log_ret" in p["top_features"]
    assert pk("B06", "2026-11-16")["components"]["ewma_liquidity"] > 0.5  # slow-burn liquidity drift
    assert pk("B08", "2026-11-16")["components"]["delinquency"] > 0.5  # delinquency run planted


def test_calm_issuer_stays_quiet():
    assert pk("B03", DAYS[70])["anomaly_score"] < 0.5


def test_filing_types_only_from_filings():
    t = "The company issues a profit warning for the year."
    assert filing_types(t, "filing") == ["profit_warning"]
    assert filing_types(t, "news") == [] and filing_types(t, "press_release") == []
    assert "winding_up" in filing_types("receipt of a winding-up petition", "filing")


@pytest.mark.parametrize("score,text,src,wake", [
    (0.99, "routine notice", "news", True), (0.10, "routine notice", "news", False),
    (0.10, "profit warning issued", "filing", True), (None, "routine notice", "forum", False)])
def test_gate_decisions(score, text, src, wake):
    g = Gate(thr=0.9)
    d = g.decide({"text": text, "source_type": src}, None if score is None else {"anomaly_score": score})
    assert d["wake"] is wake and (g.woken, g.skipped) == (int(wake), int(not wake)) and g.avoided_llm_calls == g.skipped
