"""One OpenAI-compatible client with four modes: live, record, replay, mock.

replay and mock never touch the network. API key comes only from env LLM_API_KEY.
"""
import json
import os
import urllib.request

import yaml

from llm.cassette import Cassette, key
from llm.meter import Meter

MODES = ("live", "record", "replay", "mock")


class ReplayMiss(RuntimeError):
    pass


def load_settings(path="config/settings.yaml"):
    with open(path) as f:
        return yaml.safe_load(f)["llm"]


class LLM:
    def __init__(self, cfg=None):
        cfg = cfg or load_settings()
        if cfg["mode"] not in MODES:
            raise ValueError(f"mode must be one of {MODES}")
        self.cfg = cfg
        self.cassette = Cassette(cfg["cassette_dir"])
        self.meter = Meter(cfg["budget_usd"], cfg["usd_per_1k_in"], cfg["usd_per_1k_out"], cfg.get("cost_log"))

    def complete(self, messages, mock="{}"):
        """Return assistant text. `mock` is the schema-valid canned output used in mock mode."""
        mode = self.cfg["mode"]
        max_out = int(self.cfg.get("max_output_tokens", 1024))
        params = {"temperature": self.cfg["temperature"], "max_tokens": max_out}
        if mode == "mock":
            tin, tout = _est(messages), _est(mock)
            self.meter.check_estimate(tin, tout)
            self.meter.add(tin, tout)
            return mock
        k = key(self.cfg["model"], messages, params)
        if mode == "replay":
            hit = self.cassette.get(k)
            # Preserve compatibility with cassettes recorded before max_output_tokens
            # became explicit in the request parameters.
            if hit is None and "max_output_tokens" not in self.cfg:
                hit = self.cassette.get(key(self.cfg["model"], messages, {"temperature": self.cfg["temperature"]}))
            if hit is None:
                raise ReplayMiss(f"no cassette for {k[:12]}; run in record mode first")
            tin, tout = hit.get("tokens_in", _est(messages)), hit.get("tokens_out", _est(hit["text"]))
            self.meter.check_estimate(tin, tout)
            self.meter.add(tin, tout)
            return hit["text"]
        self.meter.check_estimate(_est(messages), max_out)
        text, tin, tout = self._call(messages, params)  # live | record
        self.meter.add(tin, tout)
        if mode == "record":
            self.cassette.put(k, {"text": text, "tokens_in": tin, "tokens_out": tout})
        return text

    def _call(self, messages, params):
        api_key = os.environ.get("LLM_API_KEY")
        if not api_key:
            raise RuntimeError("LLM_API_KEY not set (put it in a local .env, never in chat)")
        body = json.dumps({"model": self.cfg["model"], "messages": messages, **params}).encode()
        req = urllib.request.Request(
            self.cfg["base_url"].rstrip("/") + "/chat/completions", body,
            {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"})
        with urllib.request.urlopen(req, timeout=60) as r:
            d = json.load(r)
        u = d.get("usage", {})
        return d["choices"][0]["message"]["content"], u.get("prompt_tokens", 0), u.get("completion_tokens", 0)


def _est(x):  # shortcut: len/4 token estimate, only used for mock mode metering
    return max(1, len(json.dumps(x, ensure_ascii=False)) // 4)
