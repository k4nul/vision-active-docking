"""Local Unix datagrams across host/container sharing a private directory.

No ROS or device imports. Monotonic timestamps are valid only on the same host
kernel. A received command is not an authorization to enable hardware.
"""
import json
import os
import socket
import stat
from pathlib import Path
from math import isfinite
from core.protocol import ThreeFanDuty, THREE_OFF

MAX_PACKET=4096

def directory(path):
    p=Path(path)
    if not p.is_absolute():
        raise ValueError("IPC directory must be absolute")
    p.mkdir(mode=0o700,parents=True,exist_ok=True)
    s=p.stat()
    if p.is_symlink() or s.st_uid!=os.getuid() or stat.S_IMODE(s.st_mode)!=0o700:
        raise ValueError("IPC directory must be private (0700) and owned by the current user")
    return p

def receiver(path,replace=False):
    """Bind a datagram socket; replace=True first removes a leftover socket file."""
    p=Path(path)
    if replace and p.is_socket():
        p.unlink()
    s=socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM)
    try:
        s.bind(str(p))
        p.chmod(0o600)
        s.setblocking(False)
    except BaseException:
        s.close()
        raise
    return s

def close_receiver(s,path):
    s.close()
    Path(path).unlink(missing_ok=True)

def send(s,path,data,limit=MAX_PACKET):
    raw=json.dumps(data,allow_nan=False,separators=(",",":")).encode()
    if len(raw)>limit:
        raise ValueError("Oversized IPC packet")
    try:
        s.sendto(raw,str(path))
        return True
    except (FileNotFoundError,ConnectionRefusedError,BlockingIOError):
        return False

def receive(s,limit=MAX_PACKET):
    try:
        raw=s.recv(limit+1)
    except BlockingIOError:
        return None
    if len(raw)>limit:
        raise ValueError("Oversized IPC packet")
    data=json.loads(raw)
    if not isinstance(data,dict):
        raise ValueError("Invalid IPC packet")
    return data

def fresh_stamp(data,now,timeout):
    stamp=data.get("t")
    if type(stamp) not in (int,float) or not isfinite(stamp) or not 0<=now-stamp<=timeout:
        raise ValueError("Stale, future or invalid IPC timestamp")
    return stamp

def decode_command(data,now,timeout,max_duty,last_stamp=None,last_seq=None):
    stamp=fresh_stamp(data,now,timeout)
    seq=data.get("sequence")
    if type(seq) is not int or not 0<=seq<=65535 or (last_stamp is not None and stamp<=last_stamp):
        raise ValueError("Invalid or replayed command")
    if last_seq is not None and not 0<(seq-last_seq)%65536<32768:
        raise ValueError("Non-increasing command sequence")
    d=ThreeFanDuty(*(data[k] for k in ("f1","f2","f3")))
    if type(data.get("force_off")) is not bool or data["force_off"]!=(d==THREE_OFF) or max(d.values())>max_duty:
        raise ValueError("Invalid command duty or force_off")
    return d,stamp,seq


def latest(s,limit=32):
    """Drain bounded backlog; timestamps are still validated by the consumer."""
    data=None
    for _ in range(limit):
        item=receive(s)
        if item is None:
            break
        data=item
    return data
