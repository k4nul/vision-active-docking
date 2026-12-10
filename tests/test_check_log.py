import json
from tools.check_log import main

def test_csv_valid_and_missing(tmp_path):
    p=tmp_path/"run.csv"
    p.write_text("t,tick\n0,1\n0.05,2\n0.10,3\n",encoding="utf-8")
    assert main([str(p),"--rate","20"])==0
    p.write_text("t,tick\n0,1\n0.10,3\n",encoding="utf-8")
    assert main([str(p),"--rate","20"])==1

def test_jsonl_valid_and_truncated(tmp_path):
    p=tmp_path/"run.jsonl"
    r=[{"type":"header","revision":"abc1234"},{"type":"frame","i":16,"t":1.0},{"type":"frame","i":17,"t":1.05},{"type":"frame","i":18,"t":1.1},{"type":"summary","frames":18,"exit_code":0}]
    def write(rows):
        p.write_text("\n".join(json.dumps(x) for x in rows)+"\n",encoding="utf-8")
    write(r)
    assert main([str(p),"--rate","20"])==0
    write(r[:-1])
    assert main([str(p),"--rate","20"])==1
    write([r[0],r[1],r[3],r[4]])
    assert main([str(p),"--rate","20"])==1
    write(r[:-1]+[{"type":"summary","frames":19,"exit_code":0}])
    assert main([str(p),"--rate","20"])==1
    assert main([str(p),"--rate","0"])==1
