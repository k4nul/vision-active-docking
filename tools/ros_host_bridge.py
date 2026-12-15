"""Pi host side of ROS IPC, camera and actuator in separate processes.

Run only with the operator present and physical cutoff within reach. No real
device is accessed by the default synthetic/fake options.
"""
import argparse
import socket
import time
from pathlib import Path
from core.camera import open_source
from core.vision import VisionPipeline
from core.protocol import THREE_OFF
from core.ipc import directory, receiver, close_receiver, send, receive, decode_command
from tools._hw import add_common_args, load_config, build_actuator, confirm_live, raise_on_sigterm, JsonlLog

def vision(args,cfg,p):
    source=open_source(args.source,cfg.camera.width,cfg.camera.height,cfg.camera.fps_target,realtime=True)
    pipeline=VisionPipeline(cfg.vision)
    with socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM) as s:
        s.setblocking(False)
        try:
            while True:
                frame,t,_=source.read()
                r=pipeline.process(frame,t)
                if r is None:
                    continue
                o=r.observation
                send(s,p/"observation.sock",{"t":t,"track_id":o.track_id or 0,
                    "object_present":o.object_count>0,"object_count":min(o.object_count,255),
                    "cx":o.x,"cy":o.y,"vx":r.vx,"vy":r.vy,"area":r.blobs[0].area if r.blobs else 0.,
                    "marker_visible":r.marker_id>=0,"marker_id":r.marker_id,
                    "marker_valid_now":o.marker_valid_now,"marker_roi_evaluable":o.marker_roi_evaluable,
                    "tracking_stable":o.tracking_stable,"association_ambiguous":o.association_ambiguous})
        except StopIteration:
            return 0
        finally:
            source.close()

def actuator(args,cfg,p):
    if args.enable_output and not confirm_live(args,"run guarded ROS three-fan bridge"):
        return 1
    sock=receiver(p/"command.sock")
    tx=socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM);tx.setblocking(False)
    act=bus=None
    last_stamp=last_seq=None
    permitted=args.enable_output
    started=False
    log=JsonlLog("ros-host-actuator",{"config":cfg.source,"fake":args.fake,"live":permitted,"actuator":cfg.actuator.__dict__},enabled=not args.no_log)
    ticks=0
    try:
        act,bus=build_actuator(args,cfg)
        act.open();act.start_watchdog_thread()
        while True:
            try:
                msg=receive(sock)
                if msg is not None:
                    duty,last_stamp,last_seq=decode_command(msg,time.monotonic(),
                        cfg.actuator.command_timeout_s,cfg.actuator.max_duty,last_stamp,last_seq)
                    if permitted and not started:
                        act.enable();started=True
                    act.command(duty if permitted else THREE_OFF)
            except (ValueError,KeyError,TypeError) as exc:
                permitted=False
                act.disable(f"IPC rejected: {exc}")
            status=act.status()
            try:
                unused_off=all(act.pca.get_duty(ch)==0 for ch in act.unused)
            except Exception:
                unused_off=False
                act.disable("Unused channel read-back failure")
                permitted=False
            if not unused_off:
                permitted=False
                act.disable("Unused channel not OFF")
            packet={"t":time.monotonic(),"sequence":last_seq or 0,
                "unused_channels_off":unused_off,"backend":"fake-host" if args.fake else "pca9685-host",**status}
            send(tx,p/"status.sock",packet)
            ticks+=1
            log.write({"type":"status","i":ticks,**packet})
            time.sleep(.05)
    finally:
        try:
            if act is not None:
                act.close()
        finally:
            if bus is not None:
                bus.close()
            tx.close();close_receiver(sock,p/"command.sock")
            log.close()

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    add_common_args(p)
    p.add_argument("role",choices=["vision","actuator"])
    p.add_argument("--socket-dir",required=True)
    p.add_argument("--source",default="synthetic")
    p.add_argument("--real-board",action="store_true",help="Explicitly access actual I2C board")
    p.add_argument("--enable-output",action="store_true")
    args=p.parse_args(argv)
    if args.fake and args.real_board:
        p.error("Select fake or real board, not both")
    args.fake=not args.real_board
    cfg=load_config(args);d=directory(args.socket_dir)
    raise_on_sigterm()
    try:
        return vision(args,cfg,d) if args.role=="vision" else actuator(args,cfg,d)
    except KeyboardInterrupt:
        return 130

if __name__=="__main__":
    raise SystemExit(main())
