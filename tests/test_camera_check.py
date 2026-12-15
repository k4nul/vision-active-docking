import json

import pytest

from tools import _hw, camera_check


@pytest.mark.parametrize("deferred", [False, True])
def test_camera_save_preserves_frame_order_and_capture_times(tmp_path, monkeypatch, deferred):
    cv2 = pytest.importorskip("cv2")
    np = pytest.importorskip("numpy")

    class Source:
        info = {"camera": "test"}
        closed = False

        def __init__(self):
            self.index = 0
            self.buffer = np.zeros((240, 320, 3), dtype=np.uint8)

        def read(self):
            if self.index == 3:
                raise StopIteration
            self.index += 1
            self.buffer.fill(self.index)
            return self.buffer, self.index * .05, {"sensor_ts_ns": self.index * 50_000_000}

        def close(self):
            self.closed = True

    source = Source()
    monkeypatch.setattr(_hw, "CAPTURES", tmp_path)
    monkeypatch.setattr(camera_check, "open_source", lambda *args, **kwargs: source)
    original_save = cv2.imwrite

    def save(path, frame):
        assert source.closed == deferred
        return original_save(path, frame)

    monkeypatch.setattr(cv2, "imwrite", save)
    options = ["--save", "2"]
    if deferred:
        options.append("--defer-save")
    assert camera_check.main(options) == 0

    pngs = sorted(tmp_path.glob("*-frames/*.png"))
    assert [int(cv2.imread(str(p))[0, 0, 0]) for p in pngs] == [1, 2]
    log = next(tmp_path.glob("*.jsonl"))
    records = [json.loads(line) for line in log.read_text().splitlines()]
    assert [r["t"] for r in records if r["type"] == "frame"] == [.05, .1, .15]
    assert records[-1]["saved_frames"] == 2
