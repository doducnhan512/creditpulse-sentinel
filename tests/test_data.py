import hashlib
import pathlib
from collections import Counter

import networkx as nx
import pandas as pd

from data import loader

EV = loader.events()
KEYS = {"event_id", "timestamp", "entity_hint", "text", "source", "source_type", "source_tier", "is_synthetic",
        "truth_level", "trap_type", "truth_rationale", "earliest_detectable_date", "split"}


def test_schema_and_synthetic_tag():
    assert len(EV) == 25 and len({e["event_id"] for e in EV}) == 25
    for e in EV:
        assert set(e) == KEYS and e["is_synthetic"] and e["text"].startswith("[SYNTHETIC] ")
        assert e["truth_level"] in {"L0", "L1", "L2", "L3"} and e["split"] in {"dev", "test"}


def test_quotas_and_split():
    assert Counter(e["trap_type"] for e in EV) == {
        "genuine_early": 6, "silent_contradiction": 5, "false_positive_trap": 5, "contagion": 3,
        "noise": 3, "adversarial": 2, "slow_burn": 1}
    assert Counter(e["split"] for e in EV) == {"dev": 10, "test": 15}


def test_events_frozen():
    blob = pathlib.Path("data/events.json").read_text()
    assert hashlib.sha256(blob.encode()).hexdigest() == pathlib.Path("data/events.sha256").read_text().strip()


def test_point_in_time():
    for e in EV:
        assert e["earliest_detectable_date"] <= e["timestamp"], e["event_id"]
    m = loader.series("market")
    cut = loader.asof(m, "2026-11-10")
    assert cut["date"].max() <= pd.Timestamp("2026-11-10") and len(cut) < len(m)


def test_graph_shape():
    g = loader.graph()
    ids = {n["id"] for n in g["nodes"]}
    assert len(ids) >= 25 and all(e["source"] in ids and e["target"] in ids for e in g["edges"])
    assert all(0 < e["dependency_share"] <= 1 for e in g["edges"])
    G = nx.DiGraph([(e["source"], e["target"]) for e in g["edges"]])
    assert len(list(nx.simple_cycles(G))) >= 1
    chains = [p for a in G for b in G if a != b for p in nx.all_simple_paths(G, a, b) if len(p) >= 4]
    assert len({tuple(p) for p in chains}) >= 3


def test_portfolio_fields_and_events_link_to_book():
    pf = loader.portfolio()
    assert len(pf) == 10 and all(b["is_synthetic"] and b["covenants"] and b["collateral"] for b in pf)
    names = {n["name"] for n in loader.graph()["nodes"]}
    assert {e["entity_hint"] for e in EV if e["trap_type"] != "noise" or e["event_id"] != "E22"} <= names


def test_e25_text_matches_series():
    s = loader.series("borrower_series")
    b06 = s[s.borrower_id == "B06"].sort_values("date")
    assert abs(b06.liquidity_ratio.iloc[-1] - 1.18) < 0.01 and b06.liquidity_ratio.iloc[-41] > 1.40
