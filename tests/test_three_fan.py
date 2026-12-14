import math
import pytest
from core.three_fan import FanGeometry, ThreeFanControlConfig, allocate, reconstruct, angle_error, compute_three
from core.protocol import ThreeFanDuty, THREE_OFF, FanDuty
from core.actuator import FanActuator, ActuatorConfig, ActuatorFault
from core.pca9685 import PCA9685, FakePCA9685Bus
from core.runtime import DockingController
from core.decision import Observation, Mode

def test_vector_sweep():
    cfg=ThreeFanControlConfig()
    worst_cont=worst_int=0
    saturated=multi=0
    for mag in (20,50,85,120):
        for deg in range(360):
            r=math.radians(deg)
            target=(mag*math.cos(r),mag*math.sin(r))
            a=allocate(*target,cfg)
            assert any(a.fans.values()), (deg,mag,a)
            assert all(0<=v<=85 for v in a.fans.values())
            c=angle_error(target,reconstruct(cfg.geometry,a.continuous))
            q=angle_error(target,reconstruct(cfg.geometry,a.fans.values()))
            assert c<=1e-6 and q<=3,(deg,mag,c,q)
            worst_cont=max(worst_cont,c)
            worst_int=max(worst_int,q)
            saturated+=a.scale<1
            multi+=sum(v>0 for v in a.fans.values())>1
    assert saturated and multi
    print(f"SWEEP n=1440 continuous_max_deg={worst_cont:.12g} integer_max_deg={worst_int:.9f} saturated={saturated} multi={multi}")

def test_geometry_and_calibration():
    with pytest.raises(ValueError):
        ThreeFanControlConfig(geometry=tuple(FanGeometry(a) for a in (0,30,80)))
    cfg=ThreeFanControlConfig(geometry=(FanGeometry(10,1.2,calibration_curve=((0,0),(50,20),(100,100))),FanGeometry(135,.8),FanGeometry(250,1.1)))
    for deg in range(0,360,5):
        target=(65*math.cos(math.radians(deg)),65*math.sin(math.radians(deg)))
        a=allocate(*target,cfg)
        assert angle_error(target,reconstruct(cfg.geometry,a.continuous))<1e-6
        if a.fans!=THREE_OFF:
            assert angle_error(target,reconstruct(cfg.geometry,a.fans.values()))<=3
    cfg=ThreeFanControlConfig(geometry=tuple(FanGeometry(a,start_duty_percent=45) for a in (0,120,240)))
    assert allocate(5,0,cfg).fans==THREE_OFF

def test_runtime_accept_reject_and_invalid():
    cfg=ThreeFanControlConfig()
    assert compute_three(160,120,160,120,cfg).fans==THREE_OFF
    ctl=DockingController(cfg,(160,120),(290,120))
    for i in range(3):
        result=ctl.step(Observation(1,1,60,60,True,True),i*.05,i*.05)
    assert result.decision.mode==Mode.ACCEPT and result.fans!=THREE_OFF
    assert ctl.step(Observation(1,1,float("nan"),60,True,True),1,1).fans==THREE_OFF
    ctl.reset()
    for i in range(10):
        result=ctl.step(Observation(1,1,60,60,False,True),i*.05,i*.05)
    assert result.decision.mode==Mode.REJECT and result.fans!=THREE_OFF
    assert ctl.step(Observation(1,1,60,60),1,2).fans==THREE_OFF

def test_active_channels_timeout_fault_and_shutdown():
    bus=FakePCA9685Bus()
    clock=[0.]
    pca=PCA9685(bus)
    act=FanActuator(pca,ActuatorConfig(channel_map={"F1":0,"F2":1,"F3":2}),clock=lambda:clock[0])
    pca.set_duty(3,50)
    act.open()
    assert all(bus.channel_duty(ch)==0 for ch in range(16))
    act.enable()
    for i in range(3):
        v=[0,0,0];v[i]=50
        act.command(ThreeFanDuty(*v))
        assert tuple(bus.channel_duty(ch) for ch in range(4))==(*v,0)
    act.command(ThreeFanDuty(50,25,0))
    assert bus.channel_duty(3)==0
    clock[0]=.301
    assert act.service()
    assert act.command(ThreeFanDuty(50,0,0))==THREE_OFF
    act.enable()
    with pytest.raises(ActuatorFault):
        act.command(FanDuty(north=50))
    assert all(bus.channel_duty(ch)==0 for ch in range(16))
    act.clear_fault();act.enable()
    with pytest.raises(ActuatorFault):
        act.command(ThreeFanDuty(86,0,0))
    act.close()
    assert all(bus.channel_duty(ch)==0 for ch in range(16))


def test_curve_plateau_and_safe_range():
    g=FanGeometry(0,calibration_curve=((0,0),(20,0),(50,30),(85,70)))
    cfg=ThreeFanControlConfig(geometry=(g,FanGeometry(120),FanGeometry(240)))
    assert g.force(10)==0 and g.inverse(15)==35
    assert allocate(30,0,cfg).fans.f1==50
    with pytest.raises(ValueError):
        ThreeFanControlConfig(geometry=(FanGeometry(0,calibration_curve=((0,0),(50,50))),FanGeometry(120),FanGeometry(240)))

def test_nonfinite_safety_config_rejected():
    from core.hw_config import from_dict
    for data in ({"actuators":{"command_timeout_ms":float("nan")}},{"camera":{"frame_stale_ms":float("nan")}},{"camera":{"fps_target":float("inf")}}):
        with pytest.raises(ValueError):
            from_dict(data)

def test_unused_channel_readback_fault():
    bus=FakePCA9685Bus();pca=PCA9685(bus)
    act=FanActuator(pca,ActuatorConfig(channel_map={"F1":0,"F2":1,"F3":2}))
    act.open();act.enable()
    pca.set_duty(4,30)
    with pytest.raises(ActuatorFault):
        act.command(ThreeFanDuty(30,0,0))
    assert act.status()["faulted"] and not any(bus.channel_duty(c) for c in range(16))
    act.close()


@pytest.mark.parametrize("max_duty", [86, 100])
def test_three_fan_configuration_rejects_max_duty_above_85(max_duty):
    with pytest.raises(ValueError):
        ActuatorConfig(channel_map={"F1": 0, "F2": 1, "F3": 2}, max_duty=max_duty)


def test_three_fan_configuration_accepts_max_duty_85():
    cfg = ActuatorConfig(channel_map={"F1": 0, "F2": 1, "F3": 2}, max_duty=85)
    assert cfg.max_duty == 85


def test_four_fan_vector_routes_and_stale_outputs():
    from core.hw_config import load

    cfg = load("config/hardware-rpi-pca9685-4fan.yaml")
    bus = FakePCA9685Bus()
    clock = [0.]
    actuator = FanActuator(PCA9685(bus), cfg.actuator, clock=lambda: clock[0])
    directions = {
        # N0=90, S1=180, E2=0, W3=270 deg (config fan_geometry, mirrored image, 2026-12-14).
        (0, 1): {0}, (1, 0): {2}, (-1, 0): {1}, (0, -1): {3},
        (-1, 1): {0, 1}, (1, 1): {0, 2},
        (-1, -1): {1, 3}, (1, -1): {2, 3},
    }
    with actuator:
        actuator.enable()
        for (x, y), channels in directions.items():
            target = (120 * x, 120 * y)
            result = allocate(*target, cfg.control)
            assert angle_error(target, reconstruct(cfg.control.geometry, result.fans.values())) <= 3
            actuator.command(result.fans)
            assert {ch for ch in range(16) if bus.channel_duty(ch)} == channels
            assert max(result.fans.values()) <= cfg.control.max_duty

        controller = DockingController(cfg.control, cfg.accept_target, cfg.reject_target)
        observation = Observation(1, 1, 60, 60, True, True)
        for i in range(3):
            step = controller.step(observation, i * .05, i * .05)
        assert step.decision.mode == Mode.ACCEPT
        assert any(actuator.command(step.fans).values())
        stale = controller.step(observation, .1, .4)
        assert stale.decision.mode == Mode.FAIL_SAFE
        actuator.command(stale.fans)
        assert not any(bus.channel_duty(ch) for ch in range(16))
