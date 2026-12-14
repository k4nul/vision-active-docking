"""Operator-run HW-P5 series. Default only prints the evidence table."""
import argparse
import collections
import fcntl
import json
from pathlib import Path
import subprocess
import sys

from tools import course_harness as harness
from tools._hw import CAPTURES

LOW = "final-1m-mu"
HIGH = "final-high-m"
ORDER = [(LOW, k + str(i)) for i in range(1, 4) for k in "mu"] + [
    (HIGH, f"h{i}") for i in range(1, 6)]
CONFIG = "config/hardware-rpi-pca9685-4fan.yaml"
LOCAL = Path(harness.LOCAL)
PENDING = LOCAL / "final-pending"
OFF = dict.fromkeys("NSEW", 0)


def arguments(label):
    args = ["--config", CONFIG, "--actuator"]
    args += ["none"] if label.startswith("h") else ["pca9685", "--enable-output"]
    args += ["--seconds", "20", "--exposure-us", "3000", "--gain", "8", "--stop-on-warning"]
    if not label.startswith("u"):
        args.append("--stop-on-reject")
    return args


def analyse(rows, label):
    live = not label.startswith("h")
    head = rows[0]
    problems = []
    source = head["source"]
    if (head["actuator"] != ("pca9685" if live else "none")
            or head["tool"] != "live-dock" or head["argv"] != arguments(label)
            or head["live"] is not live or head["fake"] or head["force_target"]
            or head["config"] != CONFIG or source["camera"] != "imx708"
            or source["fps_request"] != 20 or source["size"] != [320, 240]
            or source["exposure_request_us"] != 3000 or source["gain_request"] != 8):
        problems.append("설정 불일치")
    frames = [r for r in rows if r["type"] == "frame"]
    closes = [r["outputs"] for r in rows if r["type"] == "close"]
    if any(r["type"] in ("warning", "fault", "error") for r in rows):
        problems.append("경고 또는 오류")
    if live and closes != [OFF]:
        problems.append("종료 OFF 미확인")
    if len(frames) < 360:
        problems.append("20초 취득 구간 부족")
    if not any(r["object_count"] for r in frames):
        problems.append("물체 미검출")
    modes = collections.Counter(r["mode"] for r in frames)
    rejected = [r for r in frames if r["mode"] == "REJECT_GUIDE"]
    pushes = sum(r["target"] == [290, 120] and any(r["applied"].values()) for r in rejected)
    if label.startswith("u"):
        if not pushes or any(r["target"] != [290, 120] for r in rejected):
            problems.append("U 목표 또는 출력 미달")
    elif rejected:
        problems.append("M REJECT 발생")
    if any(r["applied"] != (r["command"] if live else OFF) for r in frames):
        problems.append("출력 불일치")
    if modes["FAIL_SAFE"] or any(r["frame_filling"] for r in rejected):
        problems.append("FAIL_SAFE 또는 화면 덮음 중 REJECT")
    return dict(modes=dict(modes), pushes=pushes, close=closes, problems=problems,
                source=source, actuator=head["actuator"], revision=head["revision"],
                first_s={k: round(next(r["t"] for r in frames if r["mode"] == k)
                                  - head["t_mono"], 3) for k in modes},
                targets=[list(t) for t in sorted({tuple(r["target"] or []) for r in rejected})],
                multi=sum(r["object_count"] > 1 for r in frames),
                filling=sum(r["frame_filling"] for r in frames),
                markers=sum(bool(r["marker_valid"]) for r in frames))


def progress(exps):
    runs = [(e, r) for e in (LOW, HIGH) for r in exps[e]["runs"]]
    table = ["# HW-P5 실물 판정 초안", "",
             "M 마커 노출 · U 마커 덮음 · H 높은 낙하 M 팬 전원 분리. 수치는 프레임 수.",
             "HW-P1·P4 기류 부족으로 착지 개선 미확인. 화면 이탈은 성공으로 계산하지 않음.", "",
             "|런|ACCEPT|REJECT|SAFE_ACCEPT|목표 REJECT 출력|마커|관찰|판정|",
             "|---|---:|---:|---:|---:|---:|---|---|"]
    counts = collections.Counter()
    stopped = False
    for i, (eid, run) in enumerate(runs):
        d = json.loads(run["applied"])
        m = collections.Counter(d["modes"])
        a, r, s = (m[x] for x in ("ACCEPT_GUIDE", "REJECT_GUIDE", "SAFE_ACCEPT"))
        label = run["id"]
        bad = (run["integrity"] != "PASS" or d["problems"] or (eid, label) != ORDER[i]
               or harness.digest(Path(run["log"])) != run["sha256"])
        stopped |= bool(bad)
        verdict = "중단" if bad else "충족"
        if not bad:
            counts[label[0], "R" if r else "A" if a else "S" if s else "?"] += 1
        table.append(f"|{label}|{a}|{r}|{s}|{d['pushes']}|{d['markers']}|{d['observation']}|{verdict}|")
    table += ["", "유효 런별 집계 (R → A → S → 미판정 순으로 한 번만 집계)",
              "|조건|R|A|S|미판정|", "|---|---:|---:|---:|---:|"]
    for k in "muh":
        table.append("|" + k.upper() + "|" + "|".join(str(counts[k, c]) for c in "RAS?") + "|")
    return len(runs), stopped, "\n".join(table)


def collect(eid, label, capture, code, exp):
    text = harness.read_file(capture)
    rows = [json.loads(line) for line in text.splitlines()]
    data = analyse(rows, label)
    if code:
        data["problems"].append(f"exit {code}")
    print(json.dumps(data, ensure_ascii=False))
    obs = input("착지 안/밖·방위와 팬 관찰 입력 (정상 1회면 OK 뒤에 기록, 그 외 중단) > ").strip()
    if not obs.startswith("OK ") or not obs[3:].strip():
        data["problems"].append("학생 관찰 확인 필요")
    data["observation"] = obs.replace("|", "/")
    applied = LOCAL / f"final-{label}.json"
    applied.write_text(json.dumps(data, ensure_ascii=False))
    harness.read_file(applied)
    dest = Path("logs/raw") / f"{eid}-{label}.jsonl"
    with dest.open("x") as out:
        out.write(text)
    condition = exp["plan"]["comparison" if label.startswith("u") else "baseline"]
    result = harness.main(["record-run", eid, "--run", label, "--condition", condition,
                           "--log", str(dest), "--rate", "20", "--applied", str(applied)])
    if result and not any(r["id"] == label for r in harness.load(harness.experiment_path(eid))["runs"]):
        raise SystemExit("기록 실패, 원본 보존. 검토 필요")
    PENDING.unlink()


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
