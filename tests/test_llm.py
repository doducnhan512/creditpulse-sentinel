import socket

import pytest

from llm.client import LLM, ReplayMiss
from llm.meter import BudgetExceeded

BASE = {"mode": "mock", "base_url": "http://x", "model": "m", "temperature": 0,
        "usd_per_1k_in": 0.0, "usd_per_1k_out": 0.0, "budget_usd": 1.0}
MSG = [{"role": "user", "content": "hello"}]


def cfg(tmp_path, **kw):
    return {**BASE, "cassette_dir": str(tmp_path / "c"), **kw}


def test_mock_returns_canned_and_meters(tmp_path):
    llm = LLM(cfg(tmp_path))
    assert llm.complete(MSG, mock='{"ok": 1}') == '{"ok": 1}'
    assert llm.meter.calls == 1 and llm.meter.tokens_in > 0


def test_replay_roundtrip_without_network(tmp_path, monkeypatch):
    LLM(cfg(tmp_path)).cassette.put(
        __import__("llm.cassette", fromlist=["key"]).key("m", MSG, {"temperature": 0}),
        {"text": "cached"})

    def boom(*a, **k):
        raise AssertionError("network used in replay")

    monkeypatch.setattr(socket, "socket", boom)
    assert LLM(cfg(tmp_path, mode="replay")).complete(MSG) == "cached"


def test_replay_miss_raises(tmp_path):
    with pytest.raises(ReplayMiss):
        LLM(cfg(tmp_path, mode="replay")).complete(MSG)


def test_budget_cap(tmp_path):
    llm = LLM(cfg(tmp_path, budget_usd=0.001, usd_per_1k_in=1.0))
    with pytest.raises(BudgetExceeded):
        llm.complete(MSG * 50)
    assert llm.meter.calls == 0  # rejected before it can consume budget


def test_live_without_key_fails_clearly(tmp_path, monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="LLM_API_KEY"):
        LLM(cfg(tmp_path, mode="live")).complete(MSG)
