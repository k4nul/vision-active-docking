set -e
cd "$HOME/vision-active-docking-hwp0"
python3 - <<'PY'
import time
from dataclasses import asdict, replace
from types import SimpleNamespace

from core.hw_config import load
from core.protocol import ThreeFanDuty
from tools._hw import build_actuator, JsonlLog, raise_on_sigterm

base = load()
assert base.actuator.channel_map == {"F1": 0, "F2": 1, "F3": 2}
assert base.actuator.max_duty == 85
assert base.actuator.command_timeout_s == .3
cfg = replace(base, actuator=replace(base.actuator, max_duty=100))
raise_on_sigterm()
actuator, bus = build_actuator(SimpleNamespace(fake=False), cfg)
log = JsonlLog("fan1-100-percent-1s", {
    "fake": False,
    "actuator": asdict(cfg.actuator),
    "default_max_duty_percent": base.actuator.max_duty,
    "channel": 0, "duty_percent": 100, "requested_seconds": 1,
    "approval_source": "student chat confirmation",
    "physical_rotation": "awaiting student observation",
})
try:
    if any(actuator.pca.snapshot()["duty"]):
        raise RuntimeError("Existing output detected; stop before test")
    actuator.open()
    actuator.start_watchdog_thread(period_s=.01)
    actuator.enable()
    print("FAN 1 / CH0: 100% for 1 second; CH1-15 OFF", flush=True)
    started = time.monotonic()
    readback = None
    while time.monotonic() - started < 1:
        tick = time.monotonic()
        actuator.command(ThreeFanDuty(100, 0, 0))
        if readback is None:
            readback = [actuator.pca.get_duty(channel) for channel in range(16)]
            if readback != [100.0] + [0.0] * 15:
                raise RuntimeError(f"Unexpected output: {readback}")
        time.sleep(max(0, min(.05 - (time.monotonic() - tick),
                             1 - (time.monotonic() - started))))
    actuator.disable("one-second full-duty test complete")
    elapsed = time.monotonic() - started
    log.write({"type": "pulse", "elapsed_until_disable_s": elapsed,
               "all_channel_readback_during_pulse": readback})
    print(f"READBACK: {readback}", flush=True)
    print("FAN 1 OFF", flush=True)
finally:
    try:
        actuator.close()
        outputs = [actuator.pca.get_duty(channel) for channel in range(16)]
        log.write({"type": "close", "all_channel_duty": outputs})
        if any(outputs):
            raise RuntimeError("Output not OFF; use fan power cutoff")
        print("FINAL ALL 16 OFF: True", flush=True)
    finally:
        log.close()
        bus.close()
PY
