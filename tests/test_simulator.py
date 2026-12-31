import copy

import pytest

from tier2.tools.simulator import (
    Book,
    contagion_ear,
    covenant_breach_distance,
    direct_ear,
    net_exposure,
    portfolio_exposure,
    run_whatif,
    source_severity,
    total_ear,
)

BK = Book.load()

# Hand-computed: drawn + 0.5*undrawn - sum(value*(1-haircut)), floored at 0.
HAND_NET = {"B01": 80, "B02": 225, "B03": 140, "B04": 200, "B05": 113, "B06": 110, "B07": 170, "B08": 159,
            "B09": 153, "B10": 76}


def test_net_exposure_hand_fixtures_and_total():
    for i, v in HAND_NET.items():
        assert net_exposure(BK, i) == pytest.approx(v)
    assert portfolio_exposure(BK) == pytest.approx(1426)


def test_net_exposure_floors_at_zero_when_overcollateralised():
    b = copy.deepcopy(BK.borrowers)
    b["B01"]["collateral"][0]["value"] = 10_000
    assert net_exposure(Book(b, BK.nodes, BK.out_edges, BK.cfg), "B01") == 0.0


def test_direct_ear_is_severity_times_exposure():
    assert direct_ear(BK, "B04", 0.5) == pytest.approx(100)
    assert direct_ear(BK, "B04", 7) == pytest.approx(200)  # severity clipped to 1


def test_contagion_chain_hand_fixture():
    r = contagion_ear(BK, "S01", 1.0)  # S01->B03 .45, ->B05 .30, ->B09 .20 ; decay .7
    s = {k: v["stress"] for k, v in r["per_node"].items()}
    assert s["B03"] == pytest.approx(0.45)
    assert s["B05"] == pytest.approx(0.45 * 0.30 * 0.7)
    assert s["B09"] == pytest.approx(0.45 * 0.30 * 0.20 * 0.7**2)
    assert r["total_ear"] == pytest.approx(0.45 * 140 + 0.0945 * 113 + 0.01323 * 153)


def test_contagion_cycle_noisy_or_hand_fixture():
    r = contagion_ear(BK, "S03", 1.0)  # cycle B07->B08->B09->B07
    n = r["per_node"]
    assert n["B07"]["stress"] == pytest.approx(1 - (1 - 0.5) * (1 - 0.3 * 0.2 * 0.1 * 0.7**2))
    assert n["B08"]["stress"] == pytest.approx(1 - (1 - 0.3) * (1 - 0.5 * 0.25 * 0.7))
    assert "S03" not in n  # source never revisited
    for v in n.values():
        for p in v["paths"]:
            assert len(set(p["path"])) == len(p["path"])  # no node twice on a path


def test_contagion_respects_max_hops():
    assert "B09" not in contagion_ear(BK, "S01", 1.0, max_hops=2)["per_node"]


def test_monotonic_and_non_negative():
    sev = [0, 0.1, 0.3, 0.6, 1.0]
    for src in ("S01", "S02", "S03", "B07"):
        tots = [total_ear(BK, src, s) for s in sev]
        assert tots == sorted(tots) and tots[0] == 0 and all(t >= 0 for t in tots)
    days = [0, 5, 15, 30, 60]
    ears = [run_whatif(BK, "S02", d)["total_ear"] for d in days]
    assert ears == sorted(ears) and ears[-1] == ears[-2]  # outage effect saturates at 30 days


def test_idempotent_and_no_mutation():
    before = copy.deepcopy(BK.borrowers)
    a, b = run_whatif(BK, "S01", 30, 0.2), run_whatif(BK, "S01", 30, 0.2)
    assert a == b and BK.borrowers == before


def test_covenant_distance_hand_fixture_b04():
    r = covenant_breach_distance(BK, "B04", revenue_drop=0.2)["covenants"]
    cr, ic, ltv = r["current_ratio"], r["interest_cover"], r["ltv"]
    assert cr["headroom_before"] == pytest.approx((1.25 - 1.1) / 1.1)
    assert cr["shocked"] == pytest.approx(1.0) and cr["breach"]
    assert cr["days_to_breach"] == pytest.approx(30 * (1.25 - 1.1) / (1.25 - 1.0))  # 18 days
    assert ic["days_to_breach"] == pytest.approx(30 * (2.1 - 1.8) / (2.1 - 1.68))
    assert not ltv["breach"] and ltv["headroom_after"] == pytest.approx((0.70 - 0.64) / 0.70)


def test_ltv_revalued_on_collateral_drop():
    r = covenant_breach_distance(BK, "B04", collateral_drop=0.2)["covenants"]["ltv"]
    assert r["shocked"] == pytest.approx(0.8) and r["breach"] and r["headroom_after"] == pytest.approx((0.7 - 0.8) / 0.7)


def test_whatif_revenue_cut_scales_with_outage_and_share():
    w30, w15 = run_whatif(BK, "S01", 30), run_whatif(BK, "S01", 15)
    assert w30["revenue_drop"]["B03"] == pytest.approx(0.45) and w15["revenue_drop"]["B03"] == pytest.approx(0.225)
    assert "B03" in w30["breached"]  # 1.60*(1-.45)=0.88 < 1.3 floor


def test_whatif_price_drop_only_hits_pledged_borrowers():
    w = run_whatif(BK, "S04", 0, price_drop_pct=0.2)
    assert set(w["covenants"]) >= {"B01", "B04", "B10"} and "B02" not in w["covenants"]
    assert w["covenants"]["B04"]["covenants"]["ltv"]["breach"]  # .64/.8 = .8 > .70 cap


def test_source_severity_is_deterministic_and_bounded():
    a = source_severity(BK, "CONFIRMED_RISK", 0.8, 0.9)
    assert a == pytest.approx(0.6 * 0.9 + 0.2 * 0.9) and a == source_severity(BK, "CONFIRMED_RISK", 0.8, 0.9)
    assert source_severity(BK, "NOISE", 0, 0) == 0.0 and source_severity(BK, "CONFIRMED_RISK", 1, 1) <= 1.0
