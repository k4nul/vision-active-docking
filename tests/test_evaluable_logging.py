"""Diagnostic bbox/visibility fields in the live_dock frame log (session 2026-12-14-2019)."""
import json

import pytest


def test_live_dock_log_has_visibility_fields(tmp_path, monkeypatch):
    cv2 = pytest.importorskip("cv2")
    if not hasattr(cv2, "aruco"):
        pytest.skip("cv2.aruco unavailable")
    from tools import _hw, live_dock
    monkeypatch.setattr(_hw, "CAPTURES", tmp_path)
    assert live_dock.main(["--source", "synthetic", "--actuator", "pca9685", "--fake",
                           "--enable-output", "--quiet"]) == 0
    frames = [json.loads(l) for l in next(tmp_path.glob("*.jsonl")).read_text().splitlines()]
    frames = [f for f in frames if f["type"] == "frame"]
    seen = [f for f in frames if f["track_id"] is not None]
    assert seen
    for f in frames:
        assert {"bbox", "area", "fully_visible", "evaluable_raw"} <= set(f)
    for f in seen:
        assert len(f["bbox"]) == 4 and f["area"] > 0
        assert isinstance(f["fully_visible"], bool) and isinstance(f["evaluable_raw"], bool)
        # evaluable_raw is the marker-independent part of the logged evaluable flag
        assert f["evaluable"] == (f["evaluable_raw"] or f["marker_valid"])
