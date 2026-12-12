import pytest

from core.pca9685 import (LED0_ON_L, MODE1, MODE1_AI, MODE1_SLEEP, PRESCALE, PCA9685,
                          FakePCA9685Bus, prescale_for)


def make():
    bus = FakePCA9685Bus()
    return bus, PCA9685(bus)


def test_prescale_matches_datasheet_formula():
    assert prescale_for(200) == 30
    assert prescale_for(1526) == 3
    assert prescale_for(24) == 253
    with pytest.raises(ValueError):
        prescale_for(10)


def test_configure_sets_prescale_while_sleeping_and_wakes():
    bus, pca = make()
    freq = pca.configure(200)
    assert bus.registers[PRESCALE] == 30
    assert not bus.registers[MODE1] & MODE1_SLEEP
    assert freq == pytest.approx(196.9, abs=0.1)


def test_duty_registers_and_readback():
    bus, pca = make()
    pca.configure(200)
    pca.set_duty(0, 50)
    assert bytes(bus.registers[LED0_ON_L:LED0_ON_L + 4]) == bytes([0, 0, 0x00, 0x08])
    assert pca.get_duty(0) == 50
    pca.set_duty(1, 100)
    assert pca.get_duty(1) == 100
    pca.set_duty(1, 0)
    assert pca.get_duty(1) == 0
    pca.set_duty(2, 0.5)
    assert 0 < pca.get_duty(2) < 1


def test_all_off_clears_every_channel():
    bus, pca = make()
    pca.configure(200)
    for ch in range(16):
        pca.set_duty(ch, 40)
    pca.all_off()
    assert all(bus.channel_duty(ch) == 0 for ch in range(16))


def test_snapshot_reads_standby_registers_without_auto_increment():
    class StandbyBus(FakePCA9685Bus):
        def read_reg(self, address, register, length):
            if not self.registers[MODE1] & MODE1_AI:
                return super().read_reg(address, register, 1) * length
            return super().read_reg(address, register, length)

    bus = StandbyBus()
    pca = PCA9685(bus)
    bus.registers[LED0_ON_L + 3] = 0x08
    snapshot = pca.snapshot()
    assert snapshot["duty"] == [50.0] + [0.0] * 15
    assert bus.writes == []


@pytest.mark.parametrize("channel,duty", [(16, 10), (-1, 10), (0, 101), (0, -1), (0, True)])
def test_invalid_channel_or_duty_rejected(channel, duty):
    _, pca = make()
    with pytest.raises(ValueError):
        pca.set_duty(channel, duty)
