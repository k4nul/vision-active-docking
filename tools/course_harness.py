"""Evidence workflow. Never executes hardware, fabricates approvals, or pushes."""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from tools.check_log import inspect

ROOT = Path(__file__).resolve().parents[1]
SESS = "docs/workflow/sessions"
EXP = "logs/experiments"
LOCAL = ".workflow-local"
PHASES = ("plan", "plan-approval", "result", "result-approval")
PLAN_FIELDS = ("hypothesis", "baseline", "comparison", "matched_inputs",
               "common_config", "metric", "acceptance", "stop", "stage")
ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,100}$")
NOTE = re.compile(r"^\d{4}-\d{2}-\d{2}-\d{4}-[a-z0-9-]+$")
SECRET = re.compile(r"(?i)(?:-----BEGIN [A-Z ]*PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|(?:api[_-]?key|password|token)\s*[:=]\s*['\"]?[A-Za-z0-9_/-]{16,})")

def now():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")

def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()

def path(rel):
    p = (ROOT / rel).resolve()
    if not p.is_relative_to(ROOT.resolve()):
        raise ValueError("path escapes repository")
    return p

def load(rel):
    return json.loads(path(rel).read_text(encoding="utf-8"))

def save(rel, obj):
    p = path(rel)
    p.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(obj, ensure_ascii=False, indent=2) + "\n"
    if SECRET.search(data):
        raise ValueError("possible secret: review/redact before recording")
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(data, encoding="utf-8")
    tmp.replace(p)

def write(rel, s):
    if SECRET.search(s):
        raise ValueError("possible secret: review/redact before recording")
    p = path(rel)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf-8")

def read_file(name):
    s = Path(name).read_text(encoding="utf-8")
    if not s.strip() or SECRET.search(s):
        raise ValueError("empty input or suspected secret")
    return s

def slug(value):
    if not ID.fullmatch(value):
        raise ValueError("use a lowercase hyphenated identifier")
    return value

def session_path(sid):
    if not NOTE.fullmatch(sid):
        raise ValueError("invalid session id")
    return f"{SESS}/{sid}.json"

def experiment_path(eid):
    return f"{EXP}/{slug(eid)}.json"

def human(question):
    if not sys.stdin.isatty():
        raise ValueError("student must approve in an interactive terminal")
    print(question)
    answer = input("Type APPROVE only after personal review: ")
    if answer != "APPROVE":
        raise ValueError("not approved")
    return input("Student decision / conditions (verbatim): ").strip() or "APPROVE"

def event(s, kind, body, actor="agent", original_at=None):
    if s.get("closed_at"):
        raise ValueError("session already closed")
    s["events"].append({"kind":kind, "actor":actor, "at":now(),
                        "original_at":original_at, "body":body})

def state(s):
    return [e["kind"] for e in s["events"] if e["kind"] in PHASES]

def validate_session(s, closed=False):
    if not NOTE.fullmatch(s.get("id","")) or not s.get("tool") or not s.get("model"):
        raise ValueError("missing session identity")
    seq = state(s)
    if seq != list(PHASES)[:len(seq)]:
        raise ValueError("invalid plan/result approval order")
    for e in s["events"]:
        if not e.get("body") or not e.get("at"):
            raise ValueError("empty event")
        if e["kind"].endswith("-approval") and e["actor"] != "student":
            raise ValueError("approval must be attributed to student")
    if closed and (seq != list(PHASES) or not s.get("closed_at") or
                   not any(e["kind"] == "prompt" for e in s["events"])):
        raise ValueError("closure requires both approvals and prompt records")

def hh(t):
    return t[11:16] if t else "미확보"

def cell(s):
    return s.replace("\\", "\\\\").replace("|", "\\|").replace("\r","\\r").replace("\n","\\n")

def note_text(s):
    rows = [f"# 회의록: {s['id']}", "",
            f"**Date**: {s['started_at'][:10]} · **세션**: [{hh(s['started_at'])}]–[{hh(s['closed_at'])}]",
            f"**Status**: {'검토 완료' if s.get('review') else 'Draft / 학생 검토 대기'}",
            f"**작성**: {s['tool']} · {s['model']}", f"**시작 커밋**: {s['base']}",
            "", "## 진행"]
    for e in s["events"]:
        if e["kind"] != "prompt":
            rows += [f"### [{hh(e['at'])}] {e['kind']} ({e['actor']})", e["body"], ""]
    rows += ["## 결정 / 미결", "계획·결과 승인과 별도 결정은 위 학생 기록을 참조함. 에이전트 가정은 승인으로 간주하지 않음.",
             "", "## 프롬프트 기록", "| # | 시각 | 프롬프트 (원문) |", "|---|---|---|"]
    prompts = [e for e in s["events"] if e["kind"] == "prompt"]
    for i,e in enumerate(prompts,1):
        t = "["+hh(e["original_at"])+"]" if e["original_at"] else "미확보"
        rows.append(f"| P{i} | {t} | {cell(e['body'])} |")
    rows += ["", "원문은 대응 JSON의 body에 보존함. 표에서는 줄바꿈·파이프를 이스케이프함.",
             "누락/compaction 여부: "+s["coverage"], "", "## 논의 흐름", s["discussion"],
             "", "## 규칙 개정 후보", s["rule_candidates"], "", "## 다음 할 일 · 관련 커밋",
             s["next"], "", "## 학생 검토", json.dumps(s.get("review"), ensure_ascii=False)]
    return "\n".join(rows)+"\n"

def usage_row(s):
    review = s.get("review")
    return "| "+ " | ".join(cell(x) for x in (s["started_at"][:10],
        s["tool"]+" · "+s["model"],s["work"],review["scope"] if review else "검토 대기",
        f"[{s['id']}](meeting-notes/{s['id']}.md)"))+" |"

def render(s):
    validate_session(s, True)
    write(f"docs/meeting-notes/{s['id']}.md", note_text(s))
    rel = "docs/ai-usage.md"
    old = path(rel).read_text(encoding="utf-8").splitlines()
    marker = f"(meeting-notes/{s['id']}.md)"
    old = [line for line in old if marker not in line]
    write(rel, "\n".join(old+[usage_row(s)])+"\n")

def valid_handoff(text):
    if len(text.splitlines()) > 50 or "TBD" in text:
        raise ValueError("handoff must be <=50 lines, no TBD")
    for part in ("다음 작업 시퀀스", "확정 (재론 불요)", "미결 (결정할 사람)"):
        if part not in text:
            raise ValueError("handoff missing "+part)

def validate_plan(p):
    for k in PLAN_FIELDS:
        if not isinstance(p.get(k),str) or not p[k].strip():
            raise ValueError("experiment plan missing "+k)
    if p["stage"] not in ("scout", "confirm", "diagnostic"):
        raise ValueError("stage must be scout, confirm or diagnostic")
    if type(p.get("replicates")) is not int or p["replicates"] < 1:
        raise ValueError("replicates must be a positive integer")
    if p["stage"] == "confirm" and p["replicates"] < 3:
        raise ValueError("confirmation requires >=3 replicates")

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def experiment_md(e):
    lines = ["# 실험: "+e["id"], "", "## 1. 사전등재 (실행 전)", "세션: "+e["session"]]
    lines += [f"- {k}: {v}" for k,v in e["plan"].items()]
    lines += ["", "## 2. 실행 기록", "| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |",
              "|---|---|---|---|---|"]
    for r in e["runs"]:
        lines.append("| "+" | ".join(cell(str(x)) for x in (r["id"],r["condition"],r["log"],r["applied"],r["integrity"]))+" |")
    lines += ["", "## 3. 결과", e.get("conclusion") or "미판정 — 결과 승인 전", "",
              "## 4. 다음", "실패/VOID를 삭제하지 않음."]
    return "\n".join(lines)+"\n"

def save_exp(e):
    save(experiment_path(e["id"]),e)
    write(f"{EXP}/{e['id']}.md",experiment_md(e))

def audit(base=None, strict=False, allow_open=False):
    errors = []
    for rel in ("AGENTS.md","handoff.md","docs/ai-usage.md","docs/meeting-notes/TEMPLATE.md",
                "logs/experiments/TEMPLATE.md","tools/check_log.py"):
        if not path(rel).is_file():
            errors.append("missing "+rel)
    try:
        valid_handoff(path("handoff.md").read_text(encoding="utf-8"))
    except (ValueError,OSError) as ex:
        errors.append(str(ex))
    sessions = {}
    for p in sorted(path(SESS).glob("*.json")):
        try:
            s = load(p.relative_to(ROOT))
            validate_session(s)
            if p.stem != s["id"]:
                raise ValueError("session filename mismatch")
            if not s.get("closed_at"):
                if not allow_open or strict or state(s) not in (list(PHASES[:2]),list(PHASES[:3]),list(PHASES)) or not any(e["kind"]=="prompt" for e in s["events"]):
                    raise ValueError("open session without approved plan or not permitted")
                sessions[s["id"]] = s
                continue
            validate_session(s,True)
            if path(f"docs/meeting-notes/{s['id']}.md").read_text(encoding="utf-8") != note_text(s):
                raise ValueError("meeting note differs from evidence")
            if usage_row(s) not in path("docs/ai-usage.md").read_text(encoding="utf-8").splitlines():
                raise ValueError("AI usage row missing or inconsistent")
            if strict and (not s.get("review") or s["coverage"] != "complete" or any(
                not e.get("original_at") for e in s["events"] if e["kind"]=="prompt")):
                errors.append("review/coverage/timestamps incomplete: "+s["id"])
            sessions[s["id"]] = s
        except (ValueError,OSError,KeyError,TypeError) as ex:
            errors.append(str(p.name)+": "+str(ex))
    experiments = []
    for p in sorted(path(EXP).glob("*.json")):
        try:
            e = load(p.relative_to(ROOT))
            validate_plan(e["plan"])
            if p.stem != e["id"] or path(f"{EXP}/{e['id']}.md").read_text(encoding="utf-8") != experiment_md(e):
                raise ValueError("experiment markdown differs")
            for r in e["runs"]:
                if not r["log"].startswith("logs/raw/") or digest(path(r["log"])) != r["sha256"]:
                    raise ValueError("raw log missing or changed")
                try:
                    problems,summary = inspect(path(r["log"]),r["rate"])
                except (ValueError,OSError,KeyError,TypeError,OverflowError) as ex:
                    problems,summary = [str(ex)],{}
                if ("VOID" if problems or not summary.get("tick_checked") else "PASS") != r["integrity"]:
                    raise ValueError("log integrity differs")
                committed = json.loads(git("show",r["registration"]+":"+p.relative_to(ROOT).as_posix()))
                if committed["plan"] != e["plan"]:
                    raise ValueError("preregistration changed after run")
            if strict and (not e["runs"] or not e.get("conclusion") or e["session"] not in sessions):
                errors.append("experiment unfinished: "+e["id"])
            experiments.append(e)
        except (ValueError,OSError,KeyError,TypeError,subprocess.CalledProcessError) as ex:
            errors.append(str(p.name)+": "+str(ex))
    if base:
        changed = git("diff","--name-only",base,"HEAD").splitlines()
        for rel in changed:
            if not rel.endswith(".json") or not rel.startswith((SESS+"/",EXP+"/")):
                continue
            try:
                old = json.loads(git("show",base+":"+rel))
            except subprocess.CalledProcessError:
                continue
            if not path(rel).exists():
                errors.append("evidence deletion: "+rel)
                continue
            new = load(rel)
            if rel.startswith(SESS+"/") and new.get("events",[])[:len(old["events"])] != old["events"]:
                errors.append("prior session events rewritten: "+rel)
            if rel.startswith(EXP+"/") and (new.get("plan")!=old["plan"] or new.get("runs",[])[:len(old["runs"])]!=old["runs"]):
                errors.append("prior registration or runs rewritten: "+rel)
        technical = [x for x in changed if x.startswith(("core/","firmware/","interfaces/","config/","ros/","src/","launch/","tests/","tools/")) and x not in ("tools/course_harness.py","tests/test_course_harness.py")]
        if technical and not any(f"{SESS}/{sid}.json" in changed for sid in sessions):
            errors.append("technical changes lack an approved session in this change range")
        for rel in changed:
            if rel.startswith((SESS+"/",EXP+"/","logs/raw/")) and path(rel).is_file():
                if path(rel).stat().st_size < 2_000_000 and SECRET.search(path(rel).read_text(encoding="utf-8",errors="ignore")):
                    errors.append("possible secret: "+rel)
    if strict:
        if not sessions: errors.append("no harness sessions")
        if not experiments: errors.append("no registered experiment results")
        retro = path("docs/retrospective.md").read_text(encoding="utf-8")
        if "미완료" in retro: errors.append("retrospective incomplete")
        usage = path("docs/ai-usage.md").read_text(encoding="utf-8")
        if "검토 대기" in usage: errors.append("AI usage review pending")
        print("Manual submission checks still required: report numbers, historical prompt recovery, Git history secrets, physical safety, reproducibility.")
    for err in errors:
        print("BLOCK:",err)
    print(f"{'BLOCKED' if errors else 'PASS'}: {len(sessions)} eligible harness sessions, {len(experiments)} experiments")
    return bool(errors)

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("start"); a.add_argument("slug"); a.add_argument("--tool",required=True); a.add_argument("--model",required=True)
    a=sub.add_parser("record"); a.add_argument("session"); a.add_argument("kind",choices=["prompt","plan","result","decision","incident","assumption"]); a.add_argument("--file",required=True); a.add_argument("--original-at",help="actual source ISO timestamp; omit if unavailable")
    a=sub.add_parser("approve"); a.add_argument("session"); a.add_argument("phase",choices=["plan","result"])
    a=sub.add_parser("require-plan"); a.add_argument("session")
    a=sub.add_parser("close"); a.add_argument("session"); a.add_argument("--summary",required=True,help="JSON: work, coverage, discussion, rule_candidates, next"); a.add_argument("--handoff",required=True)
    a=sub.add_parser("review"); a.add_argument("session")
    a=sub.add_parser("preregister"); a.add_argument("id"); a.add_argument("--session",required=True); a.add_argument("--plan",required=True)
    a=sub.add_parser("ready"); a.add_argument("id")
    a=sub.add_parser("record-run"); a.add_argument("id"); a.add_argument("--run",required=True); a.add_argument("--condition",required=True); a.add_argument("--log",required=True); a.add_argument("--rate",required=True,type=float); a.add_argument("--applied",required=True,help="file containing observed actual settings")
    a=sub.add_parser("conclude"); a.add_argument("id"); a.add_argument("--file",required=True)
    a=sub.add_parser("audit"); a.add_argument("--base"); a.add_argument("--submission",action="store_true"); a.add_argument("--allow-open",action="store_true")
    a=p.parse_args(argv)
    try:
        if a.cmd=="audit":
            return int(audit(a.base,a.submission,a.allow_open))
        if a.cmd=="start":
            if git("status","--porcelain"):
                raise ValueError("dirty tree: preserve existing work, resolve before starting")
            subprocess.check_call(["git","pull","--ff-only"],cwd=ROOT)
            print(git("log","--oneline"))
            print(path("AGENTS.md").read_text(encoding="utf-8"))
            print(path("handoff.md").read_text(encoding="utf-8"))
            t=now(); sid=t[:10]+"-"+t[11:16].replace(":","")+"-"+slug(a.slug)
            rel=session_path(sid)
            if path(rel).exists(): raise ValueError("session already exists")
            save(rel,{"id":sid,"started_at":t,"base":git("rev-parse","HEAD"),"tool":a.tool,"model":a.model,"events":[]})
            print("Session:",sid,"— record plan; await student's approval")
        elif a.cmd in ("record","approve","require-plan","close","review"):
            rel=session_path(a.session); s=load(rel); validate_session(s)
            if a.cmd=="record":
                if a.kind=="plan" and state(s): raise ValueError("plan already recorded; open new session for changed scope")
                if a.kind=="result" and state(s)!=list(PHASES[:2]): raise ValueError("result requires approved plan")
                if a.original_at:
                    stamp=dt.datetime.fromisoformat(a.original_at)
                    if stamp.tzinfo is None: raise ValueError("timestamp must include timezone")
                event(s,a.kind,read_file(a.file),"student" if a.kind=="prompt" else "agent",a.original_at)
                save(rel,s)
            elif a.cmd=="approve":
                expected=list(PHASES[:1 if a.phase=="plan" else 3])
                if state(s)!=expected: raise ValueError("approval out of order")
                print(next(e["body"] for e in s["events"] if e["kind"]==a.phase))
                event(s,a.phase+"-approval",human("Student: review "+a.phase),"student")
                save(rel,s)
            elif a.cmd=="require-plan":
                if state(s)!=list(PHASES[:2]) or s.get("closed_at"): raise ValueError("no active approved plan")
                print("Approved plan recorded; student remains responsible for hardware execution.")
            elif a.cmd=="close":
                if s.get("closed_at"): raise ValueError("already closed")
                summary=json.loads(read_file(a.summary))
                for k in ("work","coverage","discussion","rule_candidates","next"):
                    if not isinstance(summary.get(k),str) or not summary[k].strip(): raise ValueError("missing "+k)
                h=read_file(a.handoff); valid_handoff(h)
                s.update({k:summary[k] for k in ("work","coverage","discussion","rule_candidates","next")})
                s["closed_at"]=now(); validate_session(s,True)
                render(s); write("handoff.md",h); save(rel,s)
                print("Close records generated. Review diff, commit and push explicitly.")
            elif a.cmd=="review":
                validate_session(s,True)
                s["review"]={"at":now(),"scope":human("Student: review prompts, times, decisions, numbers and sources")}
                render(s);save(rel,s)
        elif a.cmd=="preregister":
            rel=experiment_path(a.id)
            if path(rel).exists(): raise ValueError("existing registration cannot be overwritten")
            s=load(session_path(a.session));validate_session(s)
            if state(s)!=list(PHASES[:2]): raise ValueError("approved active session required")
            plan=json.loads(read_file(a.plan));validate_plan(plan)
            save_exp({"id":a.id,"session":a.session,"plan":plan,"runs":[]})
            print("Commit the JSON and markdown before any experiment. Do not execute hardware automatically.")
        elif a.cmd=="ready":
            rel=experiment_path(a.id);e=load(rel);validate_plan(e["plan"])
            s=load(session_path(e["session"]))
            if state(s)!=list(PHASES[:2]): raise ValueError("approved active session required")
            if git("status","--porcelain","--",rel,f"{EXP}/{a.id}.md"):
                raise ValueError("preregistration must be committed")
            head=git("rev-parse","HEAD")
            if json.loads(git("show",head+":"+rel))["plan"]!=e["plan"]: raise ValueError("plan not committed")
            save(f"{LOCAL}/{a.id}.json",{"registration":head,"at":now(),"plan":e["plan"]})
            print("Registration verified. Student alone executes after checking stop criteria:",e["plan"]["stop"])
        elif a.cmd=="record-run":
            e=load(experiment_path(a.id)); receipt=load(f"{LOCAL}/{a.id}.json")
            if receipt["plan"]!=e["plan"]: raise ValueError("registration changed")
            if state(load(session_path(e["session"])))!=list(PHASES[:2]): raise ValueError("approved active session required")
            if any(r["id"]==a.run for r in e["runs"]): raise ValueError("duplicate run")
            if not a.log.startswith("logs/raw/"): raise ValueError("review/sanitize log into logs/raw/ first")
            raw=path(a.log); applied=read_file(a.applied)
            try:
                problems,summary=inspect(raw,a.rate)
            except (ValueError,OSError,KeyError,TypeError) as ex:
                problems,summary=[str(ex)],{}
            if not summary.get("tick_checked"): problems.append("tick not checked")
            e["runs"].append({"id":slug(a.run),"condition":a.condition,"log":a.log,"sha256":digest(raw),
                "rate":a.rate,"applied":applied,"registration":receipt["registration"],"at":now(),
                "integrity":"VOID" if problems else "PASS","problems":problems,"summary":summary})
            save_exp(e)
            print(e["runs"][-1]["integrity"],problems)
            return int(bool(problems))
        elif a.cmd=="conclude":
            e=load(experiment_path(a.id));s=load(session_path(e["session"]))
            if state(s)!=list(PHASES): raise ValueError("student result approval required")
            if e.get("conclusion"): raise ValueError("conclusion already exists")
            if not e["runs"]: raise ValueError("no run evidence")
            if e["plan"]["stage"] == "confirm":
                for condition in (e["plan"]["baseline"],e["plan"]["comparison"]):
                    valid = sum(r["condition"]==condition and r["integrity"]=="PASS" for r in e["runs"])
                    if valid < e["plan"]["replicates"]:
                        raise ValueError("insufficient valid confirmation runs; retain records and register a new experiment or report no conclusion")
            e["conclusion"]=read_file(a.file);save_exp(e)
        return 0
    except (ValueError,OSError,KeyError,TypeError,subprocess.CalledProcessError) as ex:
        print("BLOCK:",ex,file=sys.stderr);return 1

if __name__=="__main__":
    raise SystemExit(main())
