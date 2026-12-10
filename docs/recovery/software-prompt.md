# 소프트웨어 대화 복구 프롬프트

저장소는 https://github.com/k4nul/vision-active-docking 이고 수업 형상관리 기준은 https://yongsoojoo.github.io/esd2026-agent-workflow/index.html 이다. 최신 main의 AGENTS.md §0~§9, handoff.md, docs/WORKFLOW_MIGRATION.md, docs/meeting-notes/TEMPLATE.md, docs/ai-usage.md, logs/experiments/TEMPLATE.md를 먼저 읽어라.

현재 대화 및 접근 가능한 과거 대화 원본을 바탕으로 기존 개발 의사결정과 검증 증거를 복구하는 것이 목적이다. 새 개발이나 실험이 아니다. 먼저 원본 확보 범위, 세션 분할, 출처, 작성/수정 예정 파일, 충돌 및 누락, 검증 방법을 계획으로 보고하고 내 승인 전에는 수정·커밋하지 마라. 저장소 변경 전에 git status, git pull --ff-only, 기준 이후 git log를 확인하라. 로컬 작업이 있거나 충돌하면 멈추고 보고하라.

학생 입력은 짧은 승인까지 전부 원문 그대로 보존하고, 원본 날짜·시각·도구·모델·출처를 기록하라. 시각이나 대화가 누락되면 미확보로 표시하라. 복구 날짜와 원래 세션 날짜를 구분하고 추정 시각으로 파일명을 만들지 마라. 세션 시작 시각을 모르면 별도 복구 대기 문서로 분리하고 원본 확인 후 정식 회의록으로 옮겨라. 비밀값·IP·개인정보는 표시하여 가리고 원문은 안전한 곳에 보존하라. 학생 결정·승인, 교수 지시, 에이전트 제안·가정, 실제 실험 및 미검증을 구분하라. 요약 또는 Git 커밋만 근거인 정보는 원문으로 꾸미지 마라. 다른 분야와 동일한 세션은 회의록 하나만 작성하고 링크하라.

승인 이후 회의록, AI 사용 기록, 관련 설계 문서의 불일치 목록, 원본 로그 인덱스를 작성하라. 실험 사전등재는 당시 실행 전 커밋이 있는 경우만 인정하고 기존 실험을 소급 사전등재하지 마라. 검증 명령·revision·실제 로그·CI의 존재와 결과를 구분하고 학생 검토 범위를 지어내지 마라. 결과를 먼저 보고하고 승인 후 확정·commit·push하라. handoff는 하나만 유지하고 다른 분야의 상태를 덮어쓰지 마라. 기존 구현·안전 한계·Git 이력은 변경하지 마라.

소프트웨어 범위: 카메라 감지·배경 차분·tracking, ArUco 마커 ID와 인증 조건, ACCEPT/REJECT/SAFE_ACCEPT/FAIL_SAFE, PCA9685 제어, PWM 방향·duty·watchdog, Raspberry Pi/ROS2 메시지 및 노드, Arduino legacy에서 Pi로 이전한 과정, 테스트·CI·실험·튜닝 결정을 조사하라. 단일 마커 요구와 기존 config의 ID 목록 등 불일치는 학생이 결정할 문제로 분리하라.

core/, tools/, tests/, interfaces/, firmware/, config/, docs/ARCHITECTURE.md, 기존 Git 커밋·CI를 대조하라. 구현됨/합성 검증/실제 Pi 검증/물리 폐루프 검증을 구분하라. ROS 메시지 빌드와 ROS 전체 통합을 혼동하지 마라. 기록 복구 중 코드 수정이나 테스트 결과 생성은 하지 말고, 새 테스트가 필요하면 별도 계획으로 보고하라. 실제 제어 코드, 설정 및 하드웨어 구동은 변경하거나 실행하지 마라.
