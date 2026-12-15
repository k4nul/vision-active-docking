import pytest
from core.pca9685 import FakePCA9685Bus, LED0_ON_L, MODE1, MODE1_AI
from tools import i2c_read_check as check


@pytest.mark.parametrize("case", ["normal", "error", "output", "late"])
def test_read_only(case):
    bus = FakePCA9685Bus()
    bus.registers[MODE1] = MODE1_AI
    reads = []
    read = bus.read_reg

    def observe(address, register, length):
        reads.append(register)
        if case == "error" and len(reads) == 4:
            raise OSError(5, "Input/output error")
        if case == "output" and register == LED0_ON_L:
            return bytes([0, 0, 1, 0])
        return read(address, register, length)

    bus.read_reg = observe
    tick = [0.]
    rows = []

    class Log:
        write = staticmethod(rows.append)

    def sleep(dt):
        tick[0] += dt + (.1 if case == "late" else 0)

    code = check.sample(bus, Log(), lambda: tick[0], sleep)
    assert not bus.writes
    assert code == int(case != "normal")
    n = dict(normal=1200, error=2, output=1, late=1)[case]
    assert reads == [MODE1, LED0_ON_L] * n
    assert rows[-1]["attempts"] == n
    assert rows[-1]["io_errors"] == int(case == "error")
    assert rows[-1]["frames"] == n - int(case == "error")
    if code:
        assert rows[-2]["type"] == "fault"
    else:
        assert rows[-2]["t"] == pytest.approx(59.95)
