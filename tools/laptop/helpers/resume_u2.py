"""Reviewed U2 timing VOID. Only U2R is authorized as a replacement."""
import argparse
import fcntl
import json
import subprocess
import sys
from pathlib import Path

from tools import course_harness as harness, final_check as base
from tools.final_check import LOW, HIGH, LOCAL, PENDING, CAPTURES, arguments, collect, analyse
from tools.check_log import inspect

ORDER = base.ORDER[:4] + [(LOW, "u2r")] + base.ORDER[4:]
ORIGINAL = "faa666c80b834f68fe31f0b1780d03836d5a3d3b3cd123a0b3575853881cd707"


def progress(exps):
    records = exps[LOW]["runs"]
    if len(records) < 4:
        raise SystemExit("기존 U2 기록 없음. 검토 필요")
    old = records[3]
    path = Path(old["log"])
    if (old["id"] != "u2" or old["condition"] != "U" or old["rate"] != 20
            or old["integrity"] != "VOID" or old["sha256"] != ORIGINAL
            or old["problems"] != ["maximum gap exceeds limit"]
            or harness.digest(path) != ORIGINAL or inspect(path, 20)[0] != old["problems"]
            or analyse([json.loads(line) for line in path.read_text().splitlines()], "u2")["problems"]):
        raise SystemExit("검토한 U2 무효 기록과 불일치. 중단")
    # Reuse the original scoring and sequence checks on a view of effective trials.
    # Preserve both U2 and U2R on disk, and keep all other failures blocking.
    effective = records[:3] + records[4:]
    if len(effective) > 3:
        retry = effective[3]
        if (retry["id"] != "u2r" or retry["condition"] != "U"
                or retry["log"] != "logs/raw/final-1m-mu-u2r.jsonl"
                or retry["sha256"] in {r["sha256"] for r in records[:4]}):
            raise SystemExit("U2R 기록 불일치. 중단")
        effective[3] = dict(retry, id="u2")
    view = {**exps, LOW: dict(exps[LOW], runs=effective)}
    n, stopped, table = base.progress(view)
    lines = table.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("|u2|"):
            lines[i] = line.replace("|u2|", "|u2r|", 1)
    lines.insert(3, "U2 원본 VOID · 프레임 간격 98.75 ms (기준 75 ms 미만). 관찰 ‘안 W’. 집계 제외. U2R 1회만 허용.")
    if len(records) == 4:
        lines.append("다음 시험 U2R · 마커 덮기 · 약 1 m · 팬 ON")
    return n+1, stopped, "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    LOCAL.mkdir(exist_ok=True)
    with (LOCAL / "final.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        while True:
            exps = {e: harness.load(harness.experiment_path(e)) for e in (LOW, HIGH)}
            i, stopped, report = progress(exps)
            print(report)
            (LOCAL / "HW-P5.md").write_text(report + "\n")
            if stopped or PENDING.exists():
                raise SystemExit("중단. 이전 기록과 captures/hw 원본 검토 필요")
            if not args.run or i == len(ORDER):
                return
            eid, label = ORDER[i]
            exp = exps[eid]
            receipt = harness.load(LOCAL / (eid + ".json"))
            if (receipt["registration"] != harness.git("rev-parse", "HEAD")
                    or receipt["plan"] != exp["plan"]
                    or harness.git("status", "--porcelain", "--", "tools", "core", "config")
                    or harness.main(["require-plan", exp["session"]])):
                raise SystemExit("등록·코드 확인 필요")
            print(exp["plan"]["stop"])
            print("빈 배경에서 시작. background learned 이후 한 번만 놓고 종료까지 줍지 마세요.")
            print(label.upper(), "약 1 m 팬 ON" if eid == LOW else "2 m 이상 팬 전원 물리 분리 필수",
                  "마커 덮기" if label.startswith("u") else "마커 노출")
            if not sys.stdin.isatty() or input("해당 조건 확인 후 런 이름 입력 (Enter 휴식) > ").lower() != label:
                return
            before = set(CAPTURES.glob("*-live-dock.jsonl"))
            PENDING.write_text(label)
            code = subprocess.call([sys.executable, "-u", "-m", "tools.live_dock", *arguments(label)])
            files = set(CAPTURES.glob("*-live-dock.jsonl")) - before
            if not files and code == 1:
                print("새 로그 없음. 시작 전 취소 또는 초기화 실패, 장치 확인 후 재개")
                PENDING.unlink()
                return
            if len(files) != 1:
                raise SystemExit("로그 확인 필요")
            collect(eid, label, files.pop(), code, exp)


if __name__ == "__main__":
    main()
