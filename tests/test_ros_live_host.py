"""Host side of the four-fan ROS demo: command checks and fan OFF paths (no ROS)."""
import json
import os
import socket
import threading
import time

import pytest

from core import hw_config
from core.actuator import FanActuator
from core.pca9685 import PCA9685, FakePCA9685Bus
from core.protocol import FanDuty
from tools import ros_live_host as host
from tools.continuous_demo import CONFIG

CFG = hw_config.load(CONFIG)
TIMEOUT = CFG.actuator.command_timeout_s


@pytest.fixture
def folder(tmp_path):
    path = tmp_path / "ipc"
    path.mkdir(mode=0o700)
    return path


class FakeRos:
    """Stands in for ipc_bridge: reads frames, answers with commands."""

    def __init__(self, folder):
        self.rx = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        self.rx.bind(str(folder / "frames.sock"))
        self.rx.settimeout(1.0)
        self.tx = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        self.command_path = str(folder / "command.sock")

    def frame(self):
        return json.loads(self.rx.recv(host.FRAME_LIMIT + 1))

    def reply(self, frame, duty=(0, 0, 0, 0), state="READY", **change):
        data = {"sequence": frame["sequence"], "frame_s": frame["t"], "received_s": time.monotonic(),
                "state": state, "force_off": not any(duty),
                **dict(zip(host.FIELDS, duty)), **change}
        self.tx.sendto(json.dumps(data).encode(), self.command_path)

    def close(self):
        self.rx.close()
        self.tx.close()


@pytest.fixture
def pair(folder):
    link = host.CommandLink(folder, TIMEOUT, CFG.actuator.max_duty)
    ros = FakeRos(folder)
    yield link, ros
    link.close()
    ros.close()


def exchange(link, ros, **change):
    link.send(time.monotonic(), [], [])
    ros.reply(ros.frame(), **change)
    return link.wait(0.5)


def test_valid_command_is_returned_with_its_duty(pair):
    link, ros = pair
    (data, duty, _), = exchange(*pair, duty=(55, 0, 0, 30), state="ACCEPT")
    assert duty == FanDuty(55, 0, 0, 30) and data["sequence"] == 0 and link.connected


@pytest.mark.parametrize("change", [
    {"state": "FAULT"}, {"state": "STALE"}, {"state": "BOGUS"},
    {"sequence": 7}, {"frame_s": 1.0},
    {"duty": (101, 0, 0, 0)}, {"duty": (50, 0, 0, 0), "force_off": True},
    {"duty": (0, 0, 0, 0), "force_off": False}, {"north": 2.5},
], ids=["fault", "stale", "unknown-state", "unknown-frame", "frame-time", "over-max",
        "force-off-on", "force-off-off", "float-duty"])
def test_bad_command_faults(pair, change):
    with pytest.raises(host.LinkFault):
        exchange(*pair, **change)


def test_repeated_command_faults(pair):
    link, ros = pair
    link.send(time.monotonic(), [], [])
    frame = ros.frame()
    ros.reply(frame)
    ros.reply(frame)
    with pytest.raises(host.LinkFault, match="not after"):
        link.wait(0.5)


def test_bridge_fault_packet_without_sequence_faults(pair):
    link, ros = pair
    link.send(time.monotonic(), [], [])
    ros.frame()
    ros.tx.sendto(json.dumps({"state": "FAULT", "error": "bad frame"}).encode(), ros.command_path)
    with pytest.raises(host.LinkFault, match="FAULT"):
        link.wait(0.5)


def test_late_command_faults(pair):
    link, ros = pair
    link.send(time.monotonic() - TIMEOUT - 0.05, [], [])
    ros.reply(ros.frame())
    with pytest.raises(host.LinkFault, match="after its frame"):
        link.wait(0.5)


def test_silence_after_connection_faults_but_not_before(pair):
    link, ros = pair
    link.check_age(time.monotonic() + 10)          # never connected: waiting, no fault
    exchange(*pair)
    link.check_age(link.last_rx + TIMEOUT)
    with pytest.raises(host.LinkFault, match="no command"):
        link.check_age(link.last_rx + TIMEOUT + 0.01)


def test_oversized_frame_faults(pair):
    link, _ = pair
    big = [[1.0, 1.0, 1.0, [0, 0, 1, 1], [[1000, 1000]] * 8000]]
    with pytest.raises(host.LinkFault, match="over"):
        link.send(time.monotonic(), big, [])


def test_missing_ros_side_is_waiting_then_lost_after_connection(folder):
    link = host.CommandLink(folder, TIMEOUT, CFG.actuator.max_duty)
    try:
        assert link.send(time.monotonic(), [], []) is False
        link.connected = True
        with pytest.raises(host.LinkFault, match="lost"):
            link.send(time.monotonic(), [], [])
    finally:
        link.close()


def make_actuator():
    act = FanActuator(PCA9685(FakePCA9685Bus(CFG.actuator.address), CFG.actuator.address),
                      CFG.actuator)
    act.open()
    act.start_watchdog_thread()
    return act


def test_silent_ros_side_turns_fans_off_within_timeout(pair):
    """Only new commands refresh the watchdog: fans go OFF one timeout after the last."""
    link, ros = pair
    act = make_actuator()
    answered, last = 6, {}

    def responder():
        for i in range(answered):
            frame = ros.frame()
            ros.reply(frame, duty=(0, 0, 0, 0) if i < 2 else (60, 0, 0, 0),
                      state="READY" if i < 2 else "REJECT")
            last["t"] = time.monotonic()

    def frames():
        for _ in range(40):
            yield time.monotonic(), [], []
            time.sleep(0.05)

    off = {}

    def watch():
        while "t" not in off:
            if "t" in last and any(act.status()["applied"].values()) is False and last.get("on"):
                off["t"] = time.monotonic()
            if any(act.status()["applied"].values()):
                last["on"] = True
            time.sleep(0.002)

    threads = [threading.Thread(target=responder), threading.Thread(target=watch, daemon=True)]
    for t in threads:
        t.start()
    try:
        with pytest.raises(host.LinkFault, match="no command"):
            host.run(CFG, frames(), link, act, report=lambda *a, **k: None)
        threads[0].join()
        deadline = time.monotonic() + 1
        while "t" not in off and time.monotonic() < deadline:
            time.sleep(0.01)
        assert last.get("on"), "fans never driven: premise of the test failed"
        assert "t" in off and off["t"] - last["t"] <= TIMEOUT + 0.05
    finally:
        off.setdefault("t", 0)
        act.close()


def test_run_applies_commands_and_arms_on_ready(pair):
    link, ros = pair
    act = make_actuator()
    states = [("CLEAR", (0, 0, 0, 0)), ("READY", (0, 0, 0, 0)), ("ACCEPT", (0, 40, 0, 70))]

    def responder():
        for state, duty in states:
            ros.reply(ros.frame(), duty=duty, state=state)

    def frames():
        for _ in states:
            yield time.monotonic(), [], []

    records = []

    class Sink:
        def write(self, line):
            records.append(json.loads(line))

    t = threading.Thread(target=responder)
    t.start()
    try:
        assert host.run(CFG, frames(), link, act, report=lambda *a, **k: None, commands=Sink()) == 3
        t.join()
        assert [r["applied"] for r in records] == [[0, 0, 0, 0], [0, 0, 0, 0], [0, 40, 0, 70]]
        assert {k: round(v) for k, v in act.read_outputs().items()} == {"N": 0, "S": 40, "E": 0, "W": 70}
    finally:
        act.close()


def test_socket_directory_must_be_private(tmp_path):
    path = tmp_path / "open"
    path.mkdir(mode=0o755)
    os.chmod(path, 0o755)
    from core.ipc import directory
    with pytest.raises(ValueError):
        directory(path)
