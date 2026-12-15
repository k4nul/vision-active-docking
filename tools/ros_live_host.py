"""Pi host side of the four-fan ROS demo: camera and PCA9685 stay on the host.

Each frame's detections go to the ROS container over a Unix datagram socket; the
fan command for that frame comes back and is applied. The fans are switched OFF
and the run stops on a FAULT or STALE command, a malformed or out-of-order
command, or no command for actuator.command_timeout_ms after the link started.
Only a new command refreshes the PCA9685 software watchdog, so a silent ROS side
turns the fans OFF within the same timeout.

    python3 -m tools.ros_live_host --source picamera [--enable-output]
    python3 -m tools.ros_live_host --source geometry:FILE --fake --enable-output

Run live output only with the operator present and the power cutoff within reach.
"""
import argparse
from contextlib import ExitStack
from datetime import datetime
import fcntl
import json
from pathlib import Path
import select
import socket
import sys
import time

from core import hw_config
from core.ipc import close_receiver, directory, receiver
from core.protocol import OFF, FanDuty

FRAME_LIMIT = 65536            # bytes of one frame packet (contours included)
REPLY_WAIT_S = 0.03            # how long a frame waits for its command
STATES = {"WAIT", "CLEAR", "READY", "VERIFY", "HOLD", "ACCEPT", "REJECT", "REMOVE"}
FIELDS = ("north", "south", "east", "west")


class LinkFault(RuntimeError):
    pass


def frame_rows(result):
    """Detections of a FrameResult as geometry rows (as the release geometry log)."""
    blobs = [[float(b.cx), float(b.cy), float(b.area), [int(v) for v in b.bbox],
              [] if b.contour is None else b.contour.reshape(-1, 2).tolist()]
             for b in result.blobs]
    tags = [[int(m.marker_id), float(m.cx), float(m.cy), [[float(v) for v in c] for c in m.corners]]
            for m in result.markers]
    return blobs, tags


class CommandLink:
    """Frames out, commands in; every command is checked against the frame it answers."""

    def __init__(self, folder, timeout_s, max_duty, clock=time.monotonic):
        self.frames_path = folder / "frames.sock"
        self.command_path = folder / "command.sock"
        self.timeout_s, self.max_duty, self.clock = timeout_s, max_duty, clock
        self.rx = receiver(self.command_path, replace=True)
        self.tx = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        self.tx.setblocking(False)
        self.sent = {}             # sequence -> frame stamp, recent frames only
        self.sequence = -1
        self.last_command = None   # sequence of the last accepted command
        self.last_rx = None        # receive time of the last accepted command
        self.connected = False

    def close(self):
        self.tx.close()
        close_receiver(self.rx, self.command_path)

    def send(self, stamp, blobs, tags):
        self.sequence += 1
        raw = json.dumps({"sequence": self.sequence, "t": stamp, "blobs": blobs, "tags": tags},
                         allow_nan=False, separators=(",", ":")).encode()
        if len(raw) > FRAME_LIMIT:
            raise LinkFault(f"frame packet {len(raw)} bytes over {FRAME_LIMIT}")
        self.sent[self.sequence] = stamp
        self.sent.pop(self.sequence - 64, None)
        try:
            self.tx.sendto(raw, str(self.frames_path))
        except (FileNotFoundError, ConnectionRefusedError, BlockingIOError) as exc:
            if self.connected:
                raise LinkFault(f"ROS frame socket lost: {exc}") from exc
            return False
        return True

    def decode(self, data, now):
        if not isinstance(data, dict):
            raise LinkFault("command is not an object")
        state = data.get("state")
        if state in ("FAULT", "STALE"):
            raise LinkFault(f"ROS side reported {state}: {data.get('error', '')}".rstrip(": "))
        if state not in STATES:
            raise LinkFault(f"unknown command state {state!r}")
        seq = data.get("sequence")
        if type(seq) is not int or seq not in self.sent:
            raise LinkFault(f"command for unknown frame {seq!r}")
        if self.last_command is not None and seq <= self.last_command:
            raise LinkFault(f"command sequence {seq} not after {self.last_command}")
        if data.get("frame_s") != self.sent[seq]:
            raise LinkFault("command frame time does not match the frame sent")
        if now - self.sent[seq] > self.timeout_s:
            raise LinkFault(f"command {now - self.sent[seq]:.3f} s after its frame")
        values = [data.get(k) for k in FIELDS]
        if any(type(v) is not int or not 0 <= v <= self.max_duty for v in values):
            raise LinkFault(f"command duty {values} outside 0..{self.max_duty}")
        if data.get("force_off") is not (not any(values)):
            raise LinkFault("force_off does not match the duties")
        self.last_command, self.last_rx, self.connected = seq, now, True
        return FanDuty(*values)

    def wait(self, wait_s=REPLY_WAIT_S):
        """Commands that arrived, oldest first, waiting up to wait_s for the newest frame's."""
        commands = []
        deadline = self.clock() + wait_s
        while True:
            try:
                raw = self.rx.recv(4097)
            except BlockingIOError:
                if commands and commands[-1][0]["sequence"] == self.sequence:
                    return commands
                left = deadline - self.clock()
                if left <= 0:
                    return commands
                select.select([self.rx], [], [], left)
                continue
            now = self.clock()
            if len(raw) > 4096:
                raise LinkFault("oversized command packet")
            try:
                data = json.loads(raw)
            except ValueError as exc:
                raise LinkFault(f"unreadable command: {exc}") from exc
            commands.append((data, self.decode(data, now), now))

    def check_age(self, now):
        if self.connected and now - self.last_rx > self.timeout_s:
            raise LinkFault(f"no command for {now - self.last_rx:.3f} s")


def camera_frames(cfg, spec):
    from core.camera import open_source
    from core.vision import VisionPipeline
    camera = cfg.camera
    if spec == "picamera":
        source = open_source("picamera", camera.width, camera.height, camera.fps_target,
                             exposure_us=3000, gain=8)
    else:
        source = open_source(spec, camera.width, camera.height, camera.fps_target, realtime=True)
    pipeline = VisionPipeline(cfg.vision, demo_association=True, release_association=True)
    sensor = None
    try:
        while True:
            try:
                frame, stamp, meta = source.read()
            except StopIteration:
                return
            current = meta.get("sensor_ts_ns")
            if current is not None and sensor is not None:
                if not 0 < current - sensor <= camera.frame_stale_s * 1e9:
                    raise RuntimeError("camera sensor time out of order or late")
            sensor = current
            result = pipeline.process(frame, stamp)
            if result is not None:
                yield (stamp, *frame_rows(result))
    finally:
        source.close()


def geometry_frames(path, clock=time.monotonic):
    """Rows of a geometry log at their recorded spacing, stamped on the monotonic clock."""
    with open(path) as stream:
        rows = [json.loads(line) for line in stream if line.strip()]
    start, t0 = clock() + 0.1, rows[0][0]
    for t, blobs, tags in rows:
        stamp = start + (t - t0)
        time.sleep(max(0.0, stamp - clock()))
        yield stamp, blobs, tags


def run(cfg, frames, link, actuator=None, report=print, geometry=None, commands=None,
        clock=time.monotonic):
    """Send frames, apply returned commands; returns the number of frames sent."""
    armed = False
    previous = None
    count = 0
    for stamp, blobs, tags in frames:
        if geometry is not None:
            geometry.write(json.dumps([stamp, blobs, tags], separators=(",", ":")) + "\n")
        link.send(stamp, blobs, tags)
        count += 1
        for data, duty, received in link.wait():
            applied = None
            if actuator is not None:
                if not armed and data["state"] == "READY":
                    actuator.enable()
                    armed = True
                applied = actuator.command(duty)
                if applied != duty or (armed and not actuator.status()["armed"]):
                    raise LinkFault("fan output differs from command or watchdog stopped")
                applied = list(applied.values())
            if commands is not None:
                commands.write(json.dumps({**data, "host_rx_s": received,
                                           "applied_s": clock(), "applied": applied}) + "\n")
            key = (data["state"], duty.values())
            if key != previous:
                label = "출력" if actuator is not None else "예상 출력"
                report(f"[ROS] {data['state']:<7} {label} N/S/E/W={duty.values()}", flush=True)
                previous = key
        link.check_age(clock())
        if not link.connected and count % 40 == 1:
            report("ROS 판정 노드 연결 대기 · 팬 OFF", flush=True)
    return count


def main(argv=None):
    from tools._hw import ROOT, build_actuator, confirm_live, raise_on_sigterm
    from tools.continuous_demo import CONFIG, shutdown
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", default="picamera",
                        help="picamera, synthetic[:ID|:none] or geometry:FILE")
    parser.add_argument("--socket-dir", default=str(ROOT / ".workflow-local" / "ros-ipc"))
    parser.add_argument("--config", default=str(CONFIG))
    parser.add_argument("--fake", action="store_true", help="simulated PCA9685")
    parser.add_argument("--enable-output", action="store_true")
    parser.add_argument("--log-dir", default=str(ROOT / ".workflow-local"),
                        help="where ros-geometry-*.jsonl and ros-commands-*.jsonl go; '' for none")
    args = parser.parse_args(argv)
    cfg = hw_config.load(args.config)
    if cfg.bench_only or not cfg.actuator.four_fan_bench:
        parser.error("4팬 제어 설정 확인 필요")
    if cfg.vision.min_sharpness > 0:
        parser.error("ROS 경로는 선명도 값을 전달하지 않음 · min_sharpness 0 필요")
    raise_on_sigterm()
    folder = directory(args.socket_dir)
    logs = Path(args.log_dir) if args.log_dir else None
    if logs is not None:
        logs.mkdir(parents=True, exist_ok=True)
    lockpath = ROOT / ".workflow-local" / "continuous.lock"
    lockpath.parent.mkdir(exist_ok=True)
    with lockpath.open("a") as lock, ExitStack() as cleanup:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        actuator = None
        if args.enable_output:
            if not args.fake:
                print("실물 팬 사용 · 전원 차단 수단을 손 닿는 곳에 두세요. 무인 운전 금지.")
            if not confirm_live(args, "ROS four-fan demonstration, up to 2 seconds of guidance per object"):
                raise RuntimeError("ENABLE 확인 필요")
        else:
            print("미리보기 · 팬 제어 장치 연결 안 함")
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        geometry = commands = None
        if logs is not None:
            geometry = cleanup.enter_context((logs / f"ros-geometry-{stamp}.jsonl").open("w"))
            commands = cleanup.enter_context((logs / f"ros-commands-{stamp}.jsonl").open("w"))
        link = CommandLink(folder, cfg.actuator.command_timeout_s, cfg.actuator.max_duty)
        cleanup.callback(link.close)
        if args.source.startswith("geometry:"):
            frames = geometry_frames(args.source.split(":", 1)[1])
        else:
            frames = camera_frames(cfg, args.source)
        cleanup.callback(frames.close)
        if args.enable_output:
            actuator, bus = build_actuator(args, cfg)
            cleanup.callback(bus.close)
            cleanup.callback(shutdown, actuator)
            actuator.open()
            actuator.command(OFF)
            actuator.start_watchdog_thread()
        print(f"START ROS {'LIVE' if actuator else 'PREVIEW'} · 소켓 {folder} · 기록 ros-*-{stamp}.jsonl",
              flush=True)
        count = run(cfg, frames, link, actuator, geometry=geometry, commands=commands)
        print(f"입력 종료 · 프레임 {count}개 전송", flush=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("ROS 시연 종료")
    except Exception as exc:
        sys.exit(f"ROS 시연 중단 · {exc}")
