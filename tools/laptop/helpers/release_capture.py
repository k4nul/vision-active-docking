"""Fan-free preview: log contour coordinates and decoded marker geometry only."""
from tools import continuous_demo as app
from core.vision import VisionPipeline
import fcntl,json,time
from contextlib import closing
import sys
cfg=app.hw_config.load(app.CONFIG)
base=app.ROOT/'.workflow-local'

class Capture(VisionPipeline):
    def process(self,frame,t):
        r=super().process(frame,t)
        if r is not None:
            row=[round(t-start,5),[[b.cx,b.cy,b.area,b.bbox,b.contour.reshape(-1,2).tolist()] for b in r.blobs],[[m.marker_id,m.cx,m.cy,m.corners] for m in r.markers]]
            if out.tell()<12000000: out.write(json.dumps(row,separators=(',',':'))+'\n')
        if t-start>25: raise StopIteration
        return r

with (base/'continuous.lock').open('a') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    app.VisionPipeline=Capture
    with closing(app.open_source("picamera",320,240,20,exposure_us=3000,gain=8)) as source, (base/'last-release.jsonl').open('w') as out:
        start=time.monotonic()
        try:app.run(cfg,source,release=True,direct=True)
        except StopIteration:pass
