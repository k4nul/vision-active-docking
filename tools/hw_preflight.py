"""Read-only Pi host preflight: Python modules, I2C device, PCA9685 probe, camera.

Writes nothing to the PCA9685. Run on the Raspberry Pi OS host:
    python3 -m tools.hw_preflight
"""
import argparse
import grp
import importlib
import os
import shutil
import subprocess

from core import hw_config


def check(label, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {label}{': ' + detail if detail else ''}")
    return ok


def module_version(name):
    try:
        mod = importlib.import_module(name)
        return True, str(getattr(mod, "__version__", "ok"))
    except Exception as exc:  # report every import problem, do not stop
        return False, f"{type(exc).__name__}: {exc}"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config")
    args = p.parse_args()
    results = []
    try:
        cfg = hw_config.load(args.config, warn=lambda m: print(f"[WARN] {m}"))
        results.append(check("config", True, cfg.source))
    except Exception as exc:
        check("config", False, str(exc))
        return 1

    for name, needed_for in (("yaml", "config edits"), ("numpy", "vision"),
                             ("cv2", "vision"), ("picamera2", "camera"),
                             ("gpiozero", "OE pin (optional)")):
        ok, detail = module_version(name)
        if name == "cv2" and ok:
            import cv2
            ok = hasattr(cv2, "aruco")
            detail += "" if ok else " (no cv2.aruco)"
        optional = name == "gpiozero" and cfg.actuator.oe_gpio is None
        results.append(check(f"python module {name} [{needed_for}]", ok, detail) or optional)

    dev = f"/dev/i2c-{cfg.actuator.bus}"
    exists = os.path.exists(dev)
    results.append(check(f"{dev} present", exists,
                         "" if exists else "enable I2C: sudo raspi-config nonint do_i2c 0"))
    if exists:
        access = os.access(dev, os.R_OK | os.W_OK)
        groups = [grp.getgrgid(g).gr_name for g in os.getgroups()]
        results.append(check(f"{dev} read/write", access,
                             f"groups={','.join(groups)}" if not access else ""))
        if access:
            from core.pca9685 import LinuxI2CBus, MODE1, MODE2, PRESCALE
            bus = LinuxI2CBus(cfg.actuator.bus)
            try:
                addr = cfg.actuator.address
                found = [a for a in range(0x03, 0x78) if bus.probe(a)]
                results.append(check(f"PCA9685 at 0x{addr:02X}", addr in found,
                                     "bus devices: " + (" ".join(f"0x{a:02X}" for a in found) or "none")))
                if addr in found:
                    regs = {n: bus.read_reg(addr, r, 1)[0]
                            for n, r in (("MODE1", MODE1), ("MODE2", MODE2), ("PRESCALE", PRESCALE))}
                    print("       registers: " + " ".join(f"{k}=0x{v:02X}" for k, v in regs.items()))
            finally:
                bus.close()

    tool = shutil.which("rpicam-hello") or shutil.which("libcamera-hello")
    if tool:
        out = subprocess.run([tool, "--list-cameras"], capture_output=True, text=True, timeout=20)
        text = (out.stdout + out.stderr).strip()
        results.append(check("camera listed", "imx708" in text.lower(),
                             text.splitlines()[-1] if text else "no output"))
    else:
        results.append(check("rpicam-hello available", False, "install rpicam-apps"))

    print("PREFLIGHT", "PASS" if all(results) else "FAIL")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
