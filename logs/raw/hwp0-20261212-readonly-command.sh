set -e
cd "$HOME/vision-active-docking-hwp0"
git rev-parse HEAD
git status --short
date -Iseconds
python3 -m tools.course_harness require-plan 2026-12-12-1524-hw-p0-three-fan
python3 -m tools.course_harness ready hwp0-3fan-readonly-20261212
python3 -m tools.pca9685_check --read-only
python3 - <<'PY'
import json
from dataclasses import asdict
from datetime import datetime
from core.hw_config import load
from core.pca9685 import LinuxI2CBus, PCA9685

cfg = load()
assert cfg.source != "built-in defaults"
assert cfg.actuator.channel_map == {"F1": 0, "F2": 1, "F3": 2}
assert cfg.actuator.max_duty == 85
assert cfg.actuator.command_timeout_s == 0.3
bus = LinuxI2CBus(cfg.actuator.bus)
try:
    found = [address for address in range(0x03, 0x78) if bus.probe(address)]
    assert cfg.actuator.address in found
    pca = PCA9685(bus, cfg.actuator.address)
    channels = []
    for channel in range(16):
        registers = [pca.read(0x06 + 4 * channel + offset) for offset in range(4)]
        duty = pca.get_duty(channel)
        channels.append({
            "channel": channel, "registers": registers, "duty_percent": duty,
            "full_off": bool(registers[3] & 0x10),
            "full_on": bool(registers[1] & 0x10),
        })
        if duty != 0:
            raise RuntimeError(f"Unexpected nonzero register on CH{channel}; stop")
    print(json.dumps({
        "device_time": datetime.now().astimezone().isoformat(timespec="seconds"),
        "config_source": cfg.source,
        "actuator_configuration": asdict(cfg.actuator),
        "found_addresses": [hex(address) for address in found],
        "channels": channels,
        "unused_channels": list(range(3, 16)),
        "oe_physical_level": "NOT VERIFIED",
        "physical_pwm_waveform": "NOT VERIFIED",
        "fan_rotation": "NOT VERIFIED",
    }, ensure_ascii=False, indent=2))
finally:
    bus.close()
PY
