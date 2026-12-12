"""Deterministic mathematical diagnostic, not a physical or timing experiment.

CSV t is a logical simulation tick, not a clock reading. Both continuous and
quantized vectors are reconstructed on each identical input.
"""
import argparse
import csv
import json
import math
from pathlib import Path
from core.hw_config import load
from core.three_fan import allocate,reconstruct,angle_error

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",required=True)
    p.add_argument("--applied",required=True)
    args=p.parse_args(argv)
    cfg=load().control
    out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True)
    applied={"model":"candidate linear force, not physical","logical_time":"one virtual tick per case; not elapsed seconds",
             "geometry":[g.__dict__ for g in cfg.geometry],"max_duty":cfg.max_duty,"angles_deg":[0,359,1],"magnitudes":[20,50,85,120]}
    Path(args.applied).write_text(json.dumps(applied,ensure_ascii=False),encoding="utf-8")
    tick=0;maxc=maxq=0.;saturated=multi=0
    with out.open("w",encoding="utf-8",newline="") as fh:
        w=csv.writer(fh,lineterminator="\n")
        w.writerow(["tick","t","angle_deg","magnitude","f1","f2","f3","continuous_error_deg","integer_error_deg","saturated"])
        for mag in (20,50,85,120):
            for angle in range(360):
                t=(mag*math.cos(math.radians(angle)),mag*math.sin(math.radians(angle)))
                a=allocate(*t,cfg)
                d=a.fans.values()
                c=angle_error(t,reconstruct(cfg.geometry,a.continuous))
                q=angle_error(t,reconstruct(cfg.geometry,d))
                w.writerow([tick,tick,angle,mag,*d,format(c,".12g"),format(q,".12g"),int(a.scale<1)])
                if not(any(d) and all(0<=v<=cfg.max_duty for v in d) and c<=1e-6 and q<=3):
                    raise RuntimeError(f"Diagnostic failure: {angle}, {mag}, {d}, {c}, {q}")
                tick+=1;maxc=max(maxc,c);maxq=max(maxq,q);saturated+=a.scale<1;multi+=sum(v>0 for v in d)>1
    if tick!=1440 or not saturated or not multi:
        raise RuntimeError("Incomplete diagnostic coverage")
    print(json.dumps({"n":tick,"continuous_max_deg":maxc,"integer_max_deg":maxq,"saturated":saturated,"multi":multi}))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
