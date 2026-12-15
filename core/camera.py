"""Frame sources yielding (frame_bgr, host_monotonic_s, metadata).

PicameraSource runs on the Raspberry Pi OS host (python3-picamera2).
FolderSource replays saved frames; SyntheticSource draws a moving canopy with
an optional ArUco tag so the full pipeline runs without a camera.
"""
import time
from pathlib import Path


def manual_exposure_controls(fps, exposure_us=None, gain=None):
    """Optional fixed exposure/gain controls; empty when both are unset (auto exposure)."""
    frame_us = int(1_000_000 / fps)
    controls = {}
    if exposure_us is not None:
        if not 0 < exposure_us <= frame_us:
            raise ValueError(f"exposure_us must be in (0, {frame_us}]")
        controls["ExposureTime"] = int(exposure_us)
    if gain is not None:
        if not 1.0 <= gain <= 16.0:
            raise ValueError("gain must be in [1, 16]")
        controls["AnalogueGain"] = float(gain)
    return controls


class PicameraSource:
    def __init__(self, width=320, height=240, fps=20.0, exposure_us=None, gain=None):
        manual = manual_exposure_controls(fps, exposure_us, gain)
        from picamera2 import Picamera2
        self.camera = Picamera2()
        frame_us = int(1_000_000 / fps)
        config = self.camera.create_video_configuration(
            main={"size": (width, height), "format": "RGB888"},
            buffer_count=4,
            controls={"FrameDurationLimits": (frame_us, frame_us), **manual})
        self.camera.configure(config)
        self.camera.start()
        self.info = {"camera": str(self.camera.camera_properties.get("Model", "unknown")),
                     "size": (width, height), "fps_request": fps,
                     "exposure_request_us": manual.get("ExposureTime"),
                     "gain_request": manual.get("AnalogueGain")}

    def read(self):
        request = self.camera.capture_request()
        try:
            frame = request.make_array("main")
            meta = request.get_metadata()
        finally:
            request.release()
        now = time.monotonic()
        return frame, now, {
            "sensor_ts_ns": meta.get("SensorTimestamp"),
            "exposure_us": meta.get("ExposureTime"),
            "analogue_gain": meta.get("AnalogueGain"),
            "frame_duration_us": meta.get("FrameDuration"),
            "lens_position": meta.get("LensPosition"),
        }

    def close(self):
        self.camera.stop()
        self.camera.close()


class FolderSource:
    """Replay *.png/*.jpg in name order at a fixed rate (sim timestamps)."""

    def __init__(self, folder, fps=20.0, realtime=False):
        import cv2
        self.cv2 = cv2
        self.paths = sorted(p for p in Path(folder).iterdir()
                            if p.suffix.lower() in (".png", ".jpg", ".jpeg"))
        if not self.paths:
            raise RuntimeError(f"No .png/.jpg frames in {folder}")
        self.period = 1.0 / fps
        self.realtime = realtime
        self.index = 0
        self.t0 = time.monotonic()
        self.info = {"camera": f"folder:{folder}", "frames": len(self.paths)}

    def read(self):
        if self.index >= len(self.paths):
            raise StopIteration
        path = self.paths[self.index]
        frame = self.cv2.imread(str(path))
        if frame is None:
            raise RuntimeError(f"Cannot read {path}")
        t = self.t0 + self.index * self.period
        self.index += 1
        if self.realtime:
            time.sleep(max(0.0, t - time.monotonic()))
            t = time.monotonic()
        return frame, t, {"file": path.name}

    def close(self):
        pass


class SyntheticSource:
    """Static gray background, then a disc crossing the frame.

    The first `empty_frames` frames are empty for background learning. The disc
    carries an ArUco tag when marker_id is not None.
    """

    def __init__(self, width=320, height=240, fps=20.0, frames=60, empty_frames=15,
                 marker_id=1, start=(60, 60), velocity=(4.0, 2.5), radius=28,
                 dictionary="DICT_4X4_50", realtime=False, clock=None):
        import cv2
        import numpy as np
        self.cv2, self.np = cv2, np
        self.width, self.height = width, height
        self.period = 1.0 / fps
        self.frames, self.empty_frames = frames, empty_frames
        self.start, self.velocity, self.radius = start, velocity, radius
        self.realtime = realtime
        self.clock = clock or time.monotonic
        self.index = 0
        self.t0 = self.clock()
        self.tag = None
        if marker_id is not None:
            aruco = cv2.aruco
            dic = aruco.getPredefinedDictionary(getattr(aruco, dictionary))
            side = int(radius * 1.2)
            if hasattr(aruco, "generateImageMarker"):
                self.tag = aruco.generateImageMarker(dic, marker_id, side)
            else:
                self.tag = aruco.drawMarker(dic, marker_id, side)
            self.tag = cv2.copyMakeBorder(self.tag, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=255)
        self.info = {"camera": "synthetic", "marker_id": marker_id, "frames": frames}

    def position(self, index):
        k = index - self.empty_frames
        return self.start[0] + self.velocity[0] * k, self.start[1] + self.velocity[1] * k

    def read(self):
        if self.index >= self.frames:
            raise StopIteration
        np, cv2 = self.np, self.cv2
        frame = np.full((self.height, self.width, 3), 90, np.uint8)
        meta = {"synthetic_index": self.index}
        if self.index >= self.empty_frames:
            x, y = self.position(self.index)
            cv2.circle(frame, (int(round(x)), int(round(y))), self.radius, (235, 235, 235), -1)
            if self.tag is not None:
                s = self.tag.shape[0]
                x0, y0 = int(round(x)) - s // 2, int(round(y)) - s // 2
                if 0 <= x0 and 0 <= y0 and x0 + s <= self.width and y0 + s <= self.height:
                    frame[y0:y0 + s, x0:x0 + s] = cv2.cvtColor(self.tag, cv2.COLOR_GRAY2BGR)
            meta["truth"] = (x, y)
        t = self.t0 + self.index * self.period
        self.index += 1
        if self.realtime:
            time.sleep(max(0.0, t - time.monotonic()))
            t = self.clock()
        return frame, t, meta

    def close(self):
        pass


def open_source(spec, width, height, fps, realtime=False, exposure_us=None, gain=None):
    """spec: 'picamera', 'synthetic', 'synthetic:none' (no tag) or 'folder:<dir>'."""
    if spec == "picamera":
        return PicameraSource(width, height, fps, exposure_us, gain)
    if exposure_us is not None or gain is not None:
        raise ValueError("exposure/gain apply only to the picamera source")
    if spec.startswith("synthetic"):
        marker = None if spec == "synthetic:none" else int(spec.split(":")[1]) if ":" in spec else 1
        return SyntheticSource(width, height, fps, marker_id=marker, realtime=realtime)
    if spec.startswith("folder:"):
        return FolderSource(spec.split(":", 1)[1], fps, realtime)
    raise ValueError(f"Unknown source {spec!r}")
