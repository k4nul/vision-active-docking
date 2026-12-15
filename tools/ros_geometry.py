"""Geometry rows to ROS FrameGeometry messages, shared by the replay and IPC nodes.

ROS message types are imported only when a message is built, so this module can
be imported where ROS is not installed.
"""


def to_message(sequence, stamp, blobs, tags):
    from active_docking_interfaces.msg import BlobGeometry, FrameGeometry, TagGeometry
    msg = FrameGeometry()
    msg.sequence = sequence
    msg.stamp_s = float(stamp)
    msg.header.stamp.sec = int(stamp)
    msg.header.stamp.nanosec = int(round((stamp - int(stamp)) * 1e9)) % 1000000000
    for cx, cy, area, bbox, contour in blobs:
        b = BlobGeometry()
        b.cx, b.cy, b.area = float(cx), float(cy), float(area)
        b.bbox = [int(v) for v in bbox]
        b.contour = [int(v) for point in contour for v in point]
        msg.blobs.append(b)
    for marker_id, cx, cy, corners in tags:
        t = TagGeometry()
        t.marker_id, t.cx, t.cy = int(marker_id), float(cx), float(cy)
        t.corners = [float(v) for corner in corners for v in corner]
        msg.tags.append(t)
    return msg


def command_packet(msg):
    """FourFanCommand as the dict sent to the host and written to command records."""
    return {"sequence": int(msg.sequence), "north": int(msg.north), "south": int(msg.south),
            "east": int(msg.east), "west": int(msg.west), "force_off": bool(msg.force_off),
            "state": msg.state, "frame_s": float(msg.frame_s),
            "received_s": float(msg.received_s)}
