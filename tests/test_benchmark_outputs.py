import csv
import json
import pathlib

R = pathlib.Path("reports/results")


def test_benchmark_outputs_are_labelled_and_consistent():
    r = json.loads((R / "benchmark.json").read_text())
    p = r["provenance"]
    assert p["n_events"] == 25 and "pilot benchmark" in p["WARNING"]
    assert p["llm_is_real"] == (p["llm_mode"] != "mock") and (p["llm_is_real"] or "MOCK MODE" in p["WARNING"])
    for name, sp in r["systems"].items():
        assert sp["all"]["n"] == 25 and sp["dev"]["n"] + sp["test"]["n"] == 25
        assert sum(sp["all"]["confusion"].values()) == 25, name
    assert set(r["official_focuses"]) >= {"1_monitoring_coverage", "2_timeliness", "3_relevance_accuracy", "5_impact_depth",
                                          "6_proactive_push"} and "focus_4_risk_classification" in r and "focus_7_fp_fn" in r
    assert "projection_definition" in r["tokens"]  # projections are labelled, never mixed with measurements


def test_csv_has_every_system_and_split():
    rows = list(csv.DictReader((R / "results.csv").open()))
    assert len(rows) == 6 * 3 and {x["split"] for x in rows} == {"dev", "test", "all"}
    assert all(x["llm_mode"] for x in rows)


def test_silent_results_labelled_and_consistent():
    r = json.loads((R / "silent.json").read_text())
    assert r["n_planted"] == 6 and 0 <= r["detected"] <= 6 and "synthetic" in r["note"]
    assert r["false_alert_days"] <= r["calm_borrower_days"]


def test_silent_scan_flags_persistent_or_delinquent_borrowers_only():
    from tier2.silent import scan
    pk = {"B1": {"run_days": 5, "reason": "drift", "components": {}},
          "B2": {"run_days": 4, "reason": "ok", "components": {"delinquency": 0.2}},
          "B3": {"run_days": 0, "reason": "dq", "components": {"delinquency": 0.7}}}
    assert [a["borrower_id"] for a in scan(lambda b, ts: pk[b], list(pk), "2026-11-16")] == ["B1", "B3"]
