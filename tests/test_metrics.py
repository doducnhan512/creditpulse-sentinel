import pytest

from eval.metrics import (
    binary_report,
    confusion,
    latency_days,
    macro_f1,
    ordinal_mae,
    wilson,
)


def test_wilson_known_values():
    assert wilson(0, 10) == pytest.approx((0.0, 0.2775), abs=1e-3)
    assert wilson(5, 10) == pytest.approx((0.2366, 0.7634), abs=1e-3)
    assert wilson(10, 10)[1] == 1.0 and wilson(0, 0) == (0.0, 1.0)


T = ["L3", "L2", "L2", "L1", "L0", "L0"]
P = ["L3", "L2", "L1", "L2", "L0", "L3"]


def test_confusion_and_binary_report():
    c = confusion(T, P)
    assert c == {"tp": 2, "fp": 2, "fn": 1, "tn": 1}
    r = binary_report(c)
    assert r["precision"]["value"] == 0.5 and r["recall"]["value"] == pytest.approx(2 / 3)
    assert r["fpr"]["value"] == pytest.approx(2 / 3) and r["fnr"]["value"] == pytest.approx(1 / 3)
    assert r["f1"] == pytest.approx(2 * 0.5 * (2 / 3) / (0.5 + 2 / 3), abs=1e-4)


def test_empty_denominators_do_not_crash():
    r = binary_report(confusion(["L0", "L0"], ["L0", "L0"]))
    assert r["precision"]["value"] is None and r["recall"]["value"] is None and r["f1"] == 0.0


def test_macro_f1_and_ordinal_mae():
    assert macro_f1(["L0", "L1"], ["L0", "L1"]) == 1.0
    # L0: tp1 -> F1 1.0 ; L1: fn1 -> 0 ; L2: fp1 -> 0 ; mean over the 3 present classes = 1/3
    assert macro_f1(["L0", "L1"], ["L0", "L2"]) == pytest.approx(1 / 3, abs=1e-3)
    assert ordinal_mae(["L3", "L0"], ["L1", "L0"]) == 1.0


def test_latency_censors_misses():
    rows = [{"truth": "L2", "pred": "L2", "timestamp": "2026-11-16", "earliest": "2026-11-10"},
            {"truth": "L3", "pred": "L0", "timestamp": "2026-11-16", "earliest": "2026-11-12"},
            {"truth": "L0", "pred": "L2", "timestamp": "2026-11-16", "earliest": "2026-11-16"}]
    assert latency_days(rows) == {"positives": 2, "detected": 1, "missed_censored": 1, "mean_days": 6.0, "max_days": 6}
