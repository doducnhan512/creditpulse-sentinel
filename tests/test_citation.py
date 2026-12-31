import pytest
from pydantic import ValidationError

from tier2.citation import check_numbers, verify_claims
from tier2.schemas import Claim, Label, Mapping, Verdict

SRC = "[SYNTHETIC] Jade Peak Properties announces a profit warning:  expected net loss of about HK$410 million."


def verdict(quote, ts="2026-11-16", sid="E01", label=Label.CONFIRMED_RISK):
    return Verdict(label=label, evidence_score=0.8, rationale="r",
                   claims=[Claim(text="t", quote=quote, source_id=sid, timestamp=ts)])


def test_valid_quote_survives_whitespace_and_case():
    v, flags = verify_claims(verdict("PROFIT WARNING: expected net loss"), "E01", SRC, "2026-11-16")
    assert v.claims[0].valid and v.label == Label.CONFIRMED_RISK and flags == []


@pytest.mark.parametrize("quote,ts,sid", [("net profit of HK$900 million", "2026-11-16", "E01"),
                                          ("profit warning", "2026-11-15", "E01"),
                                          ("profit warning", "2026-11-16", "E99"), ("", "2026-11-16", "E01")])
def test_bad_citation_downgrades(quote, ts, sid):
    v, flags = verify_claims(verdict(quote, ts, sid), "E01", SRC, "2026-11-16")
    assert not v.claims[0].valid and v.label == Label.INSUFFICIENT_EVIDENCE and "downgraded_no_valid_citation" in flags
    assert v.evidence_score == 0.4


def test_weak_label_not_downgraded_but_flagged():
    v, flags = verify_claims(verdict("nonsense", label=Label.UNCONFIRMED_RUMOR), "E01", SRC, "2026-11-16")
    assert v.label == Label.UNCONFIRMED_RUMOR and flags == ["invalid_citation"]


def test_number_provenance():
    tools = {"ear": 63.0, "headroom": 0.13636, "nested": [{"x": 113.4}]}
    ok = "EaR is 63.0 and headroom 13.6% with 113 exposure; the filing cites HK$410 million."
    assert check_numbers(ok, tools, [SRC]) == []
    assert check_numbers("EaR is 99.9", tools, [SRC]) == [99.9]  # invented number caught
    assert check_numbers("loss of 410", tools, []) == [410.0]  # not allowed without the source


def test_strict_schema_rejects_unknown_and_out_of_range():
    with pytest.raises(ValidationError):
        Mapping(relevance=1.5, rationale="x")
    with pytest.raises(ValidationError):
        Mapping(relevance=0.5, rationale="x", severity="L1")  # LLM may not smuggle in extra fields
    with pytest.raises(ValidationError):
        Verdict(label="MAYBE", evidence_score=0.5, rationale="x")
