"""PCA9685 PWM logic driver for the four fan MOSFET gates (no external deps).

The PCA9685 only produces 3.3 V PWM logic. It keeps its last output if the Pi
stalls, so the manual fan power cutoff stays the hardware safety boundary.
"""
import os
import threading

MODE1 = 0x00
MODE2 = 0x01
LED0_ON_L = 0x06
ALL_LED_ON_L = 0xFA
ALL_LED_OFF_L = 0xFC
PRESCALE = 0xFE

MODE1_RESTART = 0x80
MODE1_AI = 0x20
MODE1_SLEEP = 0x10
MODE1_ALLCALL = 0x01
MODE2_INVRT = 0x10
MODE2_OUTDRV = 0x04
FULL_BIT = 0x10

OSCILLATOR_HZ = 25_000_000
CHANNELS = 16


class LinuxI2CBus:
    """Minimal /dev/i2c-N access through the I2C_SLAVE ioctl."""

    I2C_SLAVE = 0x0703

    def __init__(self, bus=1):
        self.path = f"/dev/i2c-{bus}"
        self.fd = os.open(self.path, os.O_RDWR)
        self.lock = threading.RLock()
        self._selected = None

    def _select(self, address):
        import fcntl
        if self._selected != address:
            fcntl.ioctl(self.fd, self.I2C_SLAVE, address)
            self._selected = address

    def _transfer_error(self, exc, operation, address, register):
        reg = f"0x{register:02x}" if register is not None else "unknown"
        context = f"I2C {operation} {self.path} address=0x{address:02X} register={reg}"
        if exc.errno is None:
            return OSError(f"{context}: {exc}")
        return OSError(exc.errno, f"{context}: {exc.strerror or exc}")

    def write(self, address, data):
        with self.lock:
            payload = bytes(data)
            operation = "select"
            try:
                self._select(address)
                operation = "write"
                if os.write(self.fd, payload) != len(payload):
                    raise OSError("Short I2C write")
            except OSError as exc:
                raise self._transfer_error(exc, operation, address, payload[0] if payload else None) from exc

    def read_reg(self, address, register, length):
        with self.lock:
            operation = "select"
            try:
                self._select(address)
                operation = "read-pointer write"
                if os.write(self.fd, bytes([register])) != 1:
                    raise OSError("Short I2C register pointer write")
                operation = "read"
                data = os.read(self.fd, length)
                if len(data) != length:
                    raise OSError("Short I2C read")
                return data
            except OSError as exc:
                raise self._transfer_error(exc, operation, address, register) from exc

    def probe(self, address):
        """Bare one-byte read (like i2cdetect -r); writes nothing to the device."""
        with self.lock:
            try:
                self._select(address)
                return len(os.read(self.fd, 1)) == 1
            except OSError:
                return False

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None


class FakePCA9685Bus:
    """Register-level PCA9685 simulation for dry runs and tests."""

    def __init__(self, address=0x40):
        self.address = address
        self.lock = threading.RLock()
        self.registers = bytearray(256)
        self.registers[MODE1] = MODE1_SLEEP | MODE1_ALLCALL  # power-on state
        self.registers[MODE2] = MODE2_OUTDRV
        self.registers[PRESCALE] = 0x1E
        for ch in range(CHANNELS):
            self.registers[LED0_ON_L + 4 * ch + 3] = FULL_BIT  # LEDn full OFF
        self.writes = []
        self.fail = False
        self.corrupt_readback = False

    def _check(self, address):
        if self.fail:
            raise OSError("Simulated I2C failure")
        if address != self.address:
            raise OSError(f"No device at 0x{address:02X}")

    def write(self, address, data):
        with self.lock:
            self._check(address)
            data = bytes(data)
            self.writes.append(data)
            reg = data[0]
            for value in data[1:]:
                self._store(reg, value)
                if self.registers[MODE1] & MODE1_AI:
                    reg = (reg + 1) & 0xFF

    def _store(self, reg, value):
        if reg == PRESCALE and not self.registers[MODE1] & MODE1_SLEEP:
            return  # the chip ignores PRESCALE writes while awake
        if ALL_LED_ON_L <= reg <= ALL_LED_OFF_L + 1:
            offset = reg - ALL_LED_ON_L
            for ch in range(CHANNELS):
                self.registers[LED0_ON_L + 4 * ch + offset] = value
            return  # ALL_LED registers read back as zero
        if reg == MODE1:
            value &= ~MODE1_RESTART & 0xFF
        self.registers[reg] = value

    def read_reg(self, address, register, length):
        with self.lock:
            self._check(address)
            out = bytes(self.registers[(register + i) & 0xFF] for i in range(length))
            if self.corrupt_readback and LED0_ON_L <= register < ALL_LED_ON_L:
                out = bytes([0, 0, 0xFF, 0x0F])[:length]
            return out

    def probe(self, address):
        try:
            self.read_reg(address, MODE1, 1)
            return True
        except OSError:
            return False

    def close(self):
        pass

    def channel_duty(self, channel):
        base = LED0_ON_L + 4 * channel
        return _duty_from_registers(self.registers[base:base + 4])


def prescale_for(frequency_hz):
    if not 24 <= frequency_hz <= 1526:
        raise ValueError("PCA9685 PWM frequency must be within 24..1526 Hz")
    return max(3, min(255, round(OSCILLATOR_HZ / (4096 * frequency_hz)) - 1))


def _counts_for(percent):
    if isinstance(percent, bool) or not isinstance(percent, (int, float)):
        raise ValueError("Duty must be a number")
    if not 0 <= percent <= 100:
        raise ValueError("Duty must be within 0..100 percent")
    if percent == 0:
        return bytes([0, 0, 0, FULL_BIT])
    if percent == 100:
        return bytes([0, FULL_BIT, 0, 0])
    off = max(1, min(4095, round(percent * 4096 / 100)))
    return bytes([0, 0, off & 0xFF, off >> 8])


def _duty_from_registers(raw):
    on = raw[0] | (raw[1] << 8)
    off = raw[2] | (raw[3] << 8)
    if off & 0x1000:
        return 0.0
    if on & 0x1000:
        return 100.0
    return ((off - on) % 4096) * 100 / 4096


class PCA9685:
    def __init__(self, bus, address=0x40):
        self.bus = bus
        self.address = address

    def _write(self, register, *values):
        self.bus.write(self.address, bytes([register, *values]))

    def all_off(self, channels=range(CHANNELS)):
        """Full-OFF through ALL_LED, then per channel so read-back is exact."""
        self._write(ALL_LED_OFF_L, 0, FULL_BIT)
        for ch in channels:
            self._write(LED0_ON_L + 4 * ch, *_counts_for(0))

    def configure(self, frequency_hz):
        """Totem-pole outputs, auto-increment, the given PWM frequency."""
        prescale = prescale_for(frequency_hz)
        self.all_off()
        self._write(MODE2, MODE2_OUTDRV)
        self._write(MODE1, MODE1_SLEEP | MODE1_AI)
        self._write(PRESCALE, prescale)
        self._write(MODE1, MODE1_AI)
        import time
        time.sleep(0.001)  # oscillator start-up (500 us minimum)
        self._write(MODE1, MODE1_AI | MODE1_RESTART)
        if self.read(PRESCALE) != prescale:
            raise OSError("PCA9685 PRESCALE read-back mismatch")
        return OSCILLATOR_HZ / (4096 * (prescale + 1))

    def read(self, register):
        return self.bus.read_reg(self.address, register, 1)[0]

    def set_duty(self, channel, percent):
        if type(channel) is not int or not 0 <= channel < CHANNELS:
            raise ValueError("PCA9685 channel must be 0..15")
        self._write(LED0_ON_L + 4 * channel, *_counts_for(percent))

    def get_duty(self, channel):
        if type(channel) is not int or not 0 <= channel < CHANNELS:
            raise ValueError("PCA9685 channel must be 0..15")
        register = LED0_ON_L + 4 * channel
        if self.read(MODE1) & MODE1_AI:
            raw = self.bus.read_reg(self.address, register, 4)
        else:
            raw = bytes(self.read(register + offset) for offset in range(4))
        return _duty_from_registers(raw)

    def snapshot(self):
        return {
            "mode1": self.read(MODE1),
            "mode2": self.read(MODE2),
            "prescale": self.read(PRESCALE),
            "duty": [round(self.get_duty(ch), 2) for ch in range(CHANNELS)],
        }
