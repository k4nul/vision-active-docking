"""Supervised four-fan demonstration. No camera frames or per-frame logs retained."""
import argparse
from contextlib import ExitStack
import fcntl
import math
import sys
import time

from core import hw_config
from core.camera import open_source
from core.decision import Mode
from core.vision import VisionPipeline
from tools._hw import ROOT, build_actuator, confirm_live, raise_on_sigterm
from tools.live_dock import make_controller

CONFIG = ROOT / "config/hardware-rpi-pca9685-4fan.yaml"
GUIDE_WINDOW = 2.0  # seconds from first guide decision, never extended by a track change


class Demo:
    def __init__(self, cfg):
        self.control = make_controller(cfg)
        self.off = self.control.off
        self.state = "CLEAR"
        self.empty_since = self.guide_since = self.previous = None
        self.number = 0
        self.active = False
        self.last_guide = None

    def update(self, obs, stamp, now):
        if (not math.isfinite(now) or not math.isfinite(stamp)
                or not -0.05 <= now - stamp <= self.control.frame_stale_s
                or (self.previous is not None and
                    not 0 < stamp - self.previous <= self.control.frame_stale_s)):
            self.state = "FAULT"
        self.previous = stamp
        if self.state == "FAULT":
            return self.off
        if not obs.object_count:
            if self.empty_since is None:
                self.empty_since = stamp
            if stamp - self.empty_since > self.control.engine.missing_grace_seconds:
                if self.state != "READY":
                    self.control.reset()
                    self.control.engine.update(obs, now)  # First observation is confirmed empty.
                    self.active = False
                    self.guide_since = self.last_guide = None
                self.state = "READY"
            elif self.active:
                self.state = "CLEAR"
            return self.off
        self.empty_since = None
        if not self.active:
            if self.state != "READY":
                return self.off
            self.active = True
            self.number += 1
        step = self.control.step(obs, stamp, now)
        mode = step.decision.mode
        if mode == Mode.FAIL_SAFE:
            self.state = "FAULT"
        elif self.guide_since is not None and now - self.guide_since >= GUIDE_WINDOW:
            self.state = "REMOVE"
        elif obs.frame_filling or obs.association_ambiguous or obs.object_count != 1:
            self.state = "HOLD"
        elif mode in (Mode.ACCEPT, Mode.REJECT):
            if self.guide_since is None:
                self.guide_since = now
            self.state = self.last_guide = mode.name
            return step.fans
        else:
            self.state = "VERIFY" if mode == Mode.VERIFY else "HOLD"
        return self.off


MESSAGES = {
    "CLEAR": "시야를 비우세요", "READY": "다음 물체를 놓으세요",
    "VERIFY": "마커 확인 중", "HOLD": "판정 보류 · 팬 OFF",
    "ACCEPT": "중앙 유도", "REJECT": "외곽 유도",
    "REMOVE": "출력 시간 종료 · 물체를 치우세요", "FAULT": "이상 감지 · 중단",
}


def run(cfg, source, actuator=None):
    pipeline = VisionPipeline(cfg.vision)
    demo = Demo(cfg)
    previous = None
    last_print = 0.0
    last_guide = None
    armed = False
    sensor = None
    print("빈 배경 학습 중 · READY 이후 물체를 하나씩 놓으세요 · Ctrl+C 종료", flush=True)
    while True:
        frame, stamp, meta = source.read()
        result = pipeline.process(frame, stamp)
        if result is None:
            continue
        now = time.monotonic()
        current = meta.get("sensor_ts_ns")
        if current is not None and sensor is not None:
            if not 0 < current - sensor <= cfg.camera.frame_stale_s * 1e9:
                raise RuntimeError("카메라 센서 시각 이상")
        sensor = current
        duty = demo.update(result.observation, stamp, now)
        if demo.state == "FAULT":
            raise RuntimeError("프레임 지연 또는 제어 오류")
        if actuator:
            if not armed and demo.state == "READY":
                actuator.enable()
                armed = True
            applied = actuator.command(duty)
            if applied != duty or (armed and not actuator.status()["armed"]):
                raise RuntimeError("팬 출력 불일치 또는 watchdog 중단")
        if demo.state == "READY" and previous and previous[0] != "READY" and demo.number:
            print(f"#{demo.number} 종료 · 마지막 유도 {last_guide or '없음 (판정 보류)'}", flush=True)
        last_guide = demo.last_guide
        key = (demo.state, demo.number)
        if previous != key or (demo.active and now - last_print >= 1):
            label = "출력" if actuator else "예상 출력"
            print(f"#{demo.number} {demo.state:<7} {MESSAGES[demo.state]} | "
                  f"ID={result.marker_id if result.marker_id >= 0 else '-'} "
                  f"{label} N/S/E/W={duty.values()} | 최근 유도={demo.last_guide or '-'}",
                  flush=True)
            last_print, previous = now, key


def shutdown(actuator):
    try:
        actuator.close()
        if any(actuator.read_outputs().values()):
            raise RuntimeError("출력 0 확인 실패")
    except Exception as exc:
        raise RuntimeError("팬 OFF 확인 실패 · 즉시 팬 전원을 차단하세요") from exc


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--enable-output", action="store_true")
    args = parser.parse_args(argv)
    args.fake = False
    cfg = hw_config.load(CONFIG)
    if cfg.bench_only or not cfg.actuator.four_fan_bench:
        parser.error("4팬 제어 설정 확인 필요")
    raise_on_sigterm()
    lockpath = ROOT / ".workflow-local" / "continuous.lock"
    lockpath.parent.mkdir(exist_ok=True)
    with lockpath.open("a") as lock, ExitStack() as cleanup:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        actuator = None
        if args.enable_output:
            print("실물 팬 사용 · 전원 차단 수단을 손 닿는 곳에 두세요. 무인 운전 금지.")
            if not confirm_live(args, "continuous demonstration, up to 2 seconds of guidance per object"):
                raise RuntimeError("ENABLE 확인 필요")
        else:
            print("미리보기 · 카메라만 사용, 팬 제어 장치 연결 안 함")
        camera = cfg.camera
        source = open_source("picamera", camera.width, camera.height, camera.fps_target,
                             exposure_us=3000, gain=8)
        cleanup.callback(source.close)
        if args.enable_output:
            actuator, bus = build_actuator(args, cfg)
            cleanup.callback(bus.close)
            cleanup.callback(shutdown, actuator)
            actuator.open()
            actuator.start_watchdog_thread()
        run(cfg, source, actuator)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("시연 종료")
    except Exception as exc:
        sys.exit(f"시연 중단 · {exc}")
