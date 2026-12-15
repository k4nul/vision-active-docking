import pytest
from core.ipc import decode_command
from core.protocol import ThreeFanDuty

def test_command_validation():
    base=dict(t=10.,sequence=12,f1=50,f2=25,f3=0,force_off=False)
    assert decode_command(base,10.1,.3,85)[0]==ThreeFanDuty(50,25,0)
    for edit in (dict(t=9),dict(t=11),dict(t=float("nan")),dict(f1=86),dict(f3=-1),dict(force_off=True),dict(sequence=True)):
        with pytest.raises(ValueError):
            decode_command({**base,**edit},10.1,.3,85)
    with pytest.raises(ValueError):
        decode_command(base,10.1,.3,85,10.,12)
    with pytest.raises(ValueError):
        decode_command(base,10.1,.3,85,9.9,12)


def test_local_socket_delivery(tmp_path):
    import socket
    from core.ipc import directory,receiver,close_receiver,send,receive
    p=directory(str(tmp_path/"ipc"))/"test.sock"
    rx=receiver(p)
    try:
        with socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM) as tx:
            assert send(tx,p,{"f1":20,"f2":0,"f3":0})
            assert receive(rx)=={"f1":20,"f2":0,"f3":0}
            assert receive(rx) is None
    finally:
        close_receiver(rx,p)
    assert not p.exists()
