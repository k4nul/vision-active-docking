import pytest

from core import hw_config


def test_builtin_defaults_match_target_yaml():
    pytest.importorskip("yaml")
    loaded = hw_config.load()
    defaults = hw_config.TargetConfig()
    for name in ("camera", "actuator", "vision", "control", "accept_target", "reject_target"):
        assert getattr(loaded, name) == getattr(defaults, name), name


def test_from_dict_parses_hex_address_and_units():
    cfg = hw_config.from_dict({
        "pwm": {"address": "0x41", "pwm_frequency_hz": 500},
        "actuators": {"command_timeout_ms": 250, "max_duty_percent": 70},
        "camera": {"frame_stale_ms": 150},
    })
    assert cfg.actuator.address == 0x41
    assert cfg.actuator.pwm_frequency_hz == 500
    assert cfg.actuator.command_timeout_s == 0.25
    assert cfg.actuator.max_duty == 70
    assert cfg.camera.frame_stale_s == 0.15
