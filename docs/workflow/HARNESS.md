# 과목 형상관리 Harness (초안)

이 도구는 AGENTS.md를 대체하지 않음. 학생 승인·실제 장치 관찰·과거 대화 원문은 자동 생성하지 않음. 초기 이식 이전 기록은 별도 복구 대상으로 유지함. 설치 자체가 교수님 요구사항 충족을 증명하지 않음.

## 사용 흐름 (노트북 저장소 루트)

Python 3.10+, git 필요. 모든 명령은 python -m tools.course_harness 로 시작함. 입력 파일은 저장소 밖에서 작성하고 비밀값은 제거함.

1. start <slug> --tool <tool> --model <model> : clean tree 확인, ff-only pull, 전체 git log, AGENTS.md, handoff 출력, 세션 ID 생성.
2. record <session> prompt --file <원문파일> --original-at <실제 ISO 시각> : 모든 학생 프롬프트를 입력 순서대로 기록. 실제 시각이 없으면 옵션을 생략하고 미확보로 남김. 기록 시각과 원래 시각은 별도. 웹 채팅의 전체 대화에 자동 접근할 수 없음.
3. record <session> plan --file <계획파일> : 목표 / 단계 / 검증 방법 / 범위 밖 / 학생 실행 단계를 적음.
4. 학생이 자기 터미널에서 approve <session> plan 실행. 에이전트는 대신 입력하지 않음. require-plan <session> 통과 후에만 승인된 작업을 실행함. 범위 변경은 새 세션으로 분리함.
5. 개발·테스트, 사고·가정·결정은 record 명령의 incident / assumption / decision으로 남김. 실물은 학생만 실행함.
6. record <session> result --file <결과보고파일> : 수치 표, 판정, 정합 축, 실제 적용값, 로그 PASS/VOID를 포함함.
7. 학생이 approve <session> result 실행. 이후 close <session> --summary <JSON> --handoff <Markdown> : 회의록·AI 사용 기록·handoff를 생성/갱신함. summary 필수 키는 work, coverage, discussion, rule_candidates, next. coverage는 전체 원문 확인 시 complete, 아니면 누락 범위와 이유를 적음. discussion에는 방향을 바꾼 P번호/제안자/응답 요지/반사실을 적음. handoff는 50행 이내, 결정자/시각/단일 시퀀스 포함.
8. git diff를 확인하고 실제 변경과 세션 JSON, 회의록, handoff, AI 기록을 commit/push함. 학생은 review <session>으로 검토 범위를 직접 기록하고 별도 commit/push함.

## 실험

- preregister <id> --session <session> --plan <JSON> : 가설(hypothesis), baseline, comparison, matched_inputs, common_config, metric, acceptance, stop, stage(scout/confirm/diagnostic), replicates를 제공함.
- 생성된 logs/experiments의 JSON/MD를 **실행 전에** commit/push함. Pi에서 코드를 검증하기 위한 중간 push에는 학생의 계획 승인까지 기록된 세션 JSON도 함께 커밋함. push CI는 승인된 진행 중 세션을 허용하지만 PR CI는 종료된 세션만 허용함.
- ready <id> : Git에 있는 사전등재 확인. 학생만 장치 옆에서 중단 기준을 확인하고 명령을 실행함. 전원 차단 장치, 독립 watchdog, 전기 안전을 대체하지 않음.
- 실제 raw 로그를 검토/비밀 제거 후 logs/raw/에 저장함. record-run <id> --run <run-id> --condition <조건> --log logs/raw/<file> --rate <실제 Hz> --applied <실제 설정 파일> 실행. check_log를 실행하고 로그 hash/등록 commit/무효 이유를 남김. VOID도 유지함. CSV/JSONL의 tick이 없으면 VOID. malformed 로그는 수동 검토 필요.
- 결과 보고와 학생 승인 후 conclude <id> --file <결과파일>. 조건별 raw 표 및 mean ± sd, n, baseline 대비, 사전 판정 기준을 포함함. confirm에서는 baseline/comparison의 조건 이름을 정확히 일치시키고 각각 사전 지정된 반복 횟수 이상의 유효 런이 필요함. scout는 결론의 근거로 사용하지 않음.
- 세션 종료 전에 실험 결과를 등록함.

## 로컬 Git hook (권장)

노트북과 Pi의 각 clone에서 git config core.hooksPath .githooks 실행. pre-push hook은 승인 없는 기술 변경과 기록 훼손을 차단함. 원격 CI와 달리 로컬 설치 후에만 동작하며 --no-verify 등으로 우회 가능함. 중간 push는 승인된 세션을 허용하며 PR에서는 종료 필수임.

## 검사

- audit : 기록 연결·형식·로그 무결성 검사.
- audit --base <SHA> : 변경된 기술 코드에 같은 변경 범위의 종료 세션 기록이 존재하는지 검사. --allow-open은 학생 계획 승인 후 중간 push에만 사용함.
- audit --submission : 현재 확인 가능한 제출 차단 항목 점검. 보고서 수치 일치, 실제 승인 진위, 전체 과거 Git 비밀 정보, 원문 누락, 실험 통계, 실제 장치 동작은 사람이 독립 검증해야 함.
- GitHub Actions는 push/PR 검사 및 수동 submission 검사 제공. CI 실패 자체는 브랜치 보호가 설정되지 않으면 push/merge를 막지 못함.
- 이 도구는 승인 문자열을 기록할 뿐 인증 또는 신원 증명 도구가 아님. 직접 파일 수정·다른 실행 경로까지 물리적으로 차단하지 않음.
- 로컬 임시 receipt는 .workflow-local/에 보존되며 장비를 바꾸면 ready를 다시 실행함.

가이드: https://yongsoojoo.github.io/esd2026-agent-workflow/index.html
