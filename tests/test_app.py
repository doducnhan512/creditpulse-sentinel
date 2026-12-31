import pathlib

import pytest
from streamlit.testing.v1 import AppTest

from app import helpers as H

APP = str(pathlib.Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py")


def fresh():
    return AppTest.from_file(APP, default_timeout=60).run()


def test_app_starts_with_honesty_banner_and_no_exception():
    at = fresh()
    assert not at.exception
    assert any("MOCK MODE" in w.value and "SYNTHETIC" in w.value for w in at.warning)


def test_time_travel_hides_the_future():
    at = fresh()
    at.select_slider(key="as_of").set_value("2026-11-09").run()
    assert not at.exception
    shown = [r["date"] for r in H.alert_rows(H.asof(H.load_runs(), "2026-11-09"))]
    assert shown and max(shown) <= "2026-11-09"
    assert len(at.dataframe[0].value) == len(shown)  # the table on screen shows exactly the visible alerts


def test_reject_without_reason_shows_friendly_error():
    at = fresh()
    at.radio(key="dec").set_value("reject").run()
    at.button(key="record").click().run()
    assert any("reason code" in e.value for e in at.error)
    assert not at.session_state["decisions"]


def test_approve_is_recorded():
    at = fresh()
    at.button(key="record").click().run()
    assert at.session_state["decisions"][-1]["decision"] == "approve"


def _metric(at, label):
    return next(m.value for m in at.metric if label in m.label)


def test_whatif_responds_to_outage_slider_and_saturates_at_30_days():
    at = fresh()
    at.slider(key="days").set_value(0).run()
    assert not at.exception and float(_metric(at, "exposure at risk")) == 0.0
    at.slider(key="days").set_value(30).run()
    ear30 = float(_metric(at, "exposure at risk"))
    assert ear30 > 0
    at.slider(key="days").set_value(60).run()
    assert float(_metric(at, "exposure at risk")) == ear30  # model caps the outage effect at 30 days


def test_shield_quarantines_injection():
    at = fresh()
    assert float(_metric(at, "Injection risk")) > 0.5


def test_missing_demo_data_gives_message_not_traceback(tmp_path):
    with pytest.raises(H.DemoMissing, match="export_demo_runs"):
        H.load_runs(tmp_path)


def test_asof_never_returns_later_events():
    runs = H.load_runs()
    assert all(r["event"]["timestamp"] <= "2026-11-10" for r in H.asof(runs, "2026-11-10"))
