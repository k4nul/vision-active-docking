"""Student-run PCA9685 CH0 read diagnostic. Never configure or command outputs."""
import fcntl
import time

from core.pca9685 import LinuxI2CBus, PCA9685
from tools._hw import ROOT, JsonlLog

RATE = 20
SECONDS = 60


def sample(bus, log, clock=time.monotonic, sleep=time.sleep):
    chip = PCA9685(bus, 0x40)
    start = clock()
    frames = attempts = errors = 0
    code = 1
    try:
        for i in range(1, RATE * SECONDS + 1):
            delay = start + (i - 1) / RATE - clock()
            if delay > 0:
                sleep(delay)
            t = clock() - start
            if t >= SECONDS or t - (i - 1) / RATE >= 1 / RATE:
                raise RuntimeError("sampling deadline missed")
            attempts += 1
            try:
                duty = chip.get_duty(0)
            except OSError:
                errors += 1
                raise
            frames += 1
            log.write(dict(type="frame", i=i, t=t, duty=duty, read_s=clock()-start-t))
            if duty != 0:
                raise RuntimeError(f"unexpected CH0 duty {duty}%")
        code = 0
    except (OSError, RuntimeError, KeyboardInterrupt) as exc:
        elapsed = clock() - start
        log.write(dict(type="fault", t=elapsed, attempt=attempts, error=repr(exc)))
        print(f"STOP t={elapsed:.4f}s {type(exc).__name__}: {exc}")
    finally:
        log.write(dict(type="summary", frames=frames, attempts=attempts,
                       io_errors=errors, exit_code=code))
        print(f"CH0 attempts={attempts} completed={frames} I/O errors={errors}")
    return code


def main():
    if input("팬 전원 물리 차단 및 시연 종료를 확인했으면 OFF 입력: ") != "OFF":
        return 2
    path = ROOT / ".workflow-local" / "continuous.lock"
    path.parent.mkdir(exist_ok=True)
    with path.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        bus = LinuxI2CBus(1)
        try:
            log = JsonlLog("i2c-read-check", dict(bus=1, address=0x40, channel=0,
                                                  rate_hz=RATE, seconds=SECONDS))
            try:
                print("CH0 읽기 시작 · 최대 60초 · Ctrl+C 중단")
                return sample(bus, log)
            finally:
                log.close()
        finally:
            bus.close()


if __name__ == "__main__":
    raise SystemExit(main())
