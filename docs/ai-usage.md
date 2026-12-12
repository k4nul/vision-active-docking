# AI 사용 기록

세션별 한 줄을 추가하고 학생이 검토한 실제 범위를 직접 확정함. 과거 기록은 원본이 확인되는 범위만 소급 복구하며, 미확보를 명시함.

| 날짜 | 도구 · 모델 | 한 일 | 학생이 검토한 범위 | 회의록 |
|---|---|---|---|---|
| 2026-12-10 | ChatGPT · GPT-6.2 | 저장소 감사 및 과목 워크플로 이식, 복구 지침 작성 | 검토 대기 (학생 검토 완료로 간주하지 않음) | [이식 회의록](meeting-notes/2026-12-10-1323-workflow-migration.md) |
| 2026-12-11 | ChatGPT · GPT-6.2 | Harness 구성 및 초기 CI 검증 | 검토 대기 | [Harness 도입](meeting-notes/2026-12-11-1108-harness-setup.md) |
| 2026-12-11 | Codex · GPT-6 | PC 및 Pi의 소프트웨어 기준선을 확인하고, 합성 ROS 2 경로와 회귀·CI 검사를 추가함. 작업 커밋 9509b5d, c45978b, 77e54e2를 검증함. | APPROVE | [2026-12-11-1230-offline-software](meeting-notes/2026-12-11-1230-offline-software.md) |
| 2026-12-11 | Codex · GPT-6 | Pi 빌드 로그 2건, 카메라 JPEG 1건과 설계 문서 3건을 Git 이력과 대조하여 증거 목록을 작성함. | 검토 대기 | [2026-12-11-1539-historical-evidence](meeting-notes/2026-12-11-1539-historical-evidence.md) |
| 2026-12-12 | Codex · GPT-6 | 3팬 HW-P0 환경과 사전등재를 준비하고, PCA9685 조회·펄스 시험·FAN 1의 20% 기동 관찰을 보존함. 읽기 전용 진단, 유지 Duty용 연속 출력, Watchdog 첫 실패 중단 및 Windows 증거 감사를 보완함. Pi 소프트웨어 검사 96개를 확인함. | 검토 대기 | [2026-12-12-1524-hw-p0-three-fan](meeting-notes/2026-12-12-1524-hw-p0-three-fan.md) |
| 2026-12-12 | Claude Code · claude-opus-5-5 | Pi 보드 교체·OS 재설치 후 의존성 설치와 무구동 검증(pytest 97, dry run, PCA9685 read-only, camera_check)을 수행함. 새 세션에서 단독 팬 50% 1초 시험을 사전등재하고, 학생이 F1/F2/F3를 순서대로 실행함. 3런 모두 선택 채널만 50% readback, 종료 후 16채널 0%, 학생 보고상 선택 팬만 회전·전체 정지를 확인함. raw 로그 7개를 보존하고 런을 VOID 무결성으로 등록함. | APPROVE | [2026-12-12-2310-hwp0-single-fan](meeting-notes/2026-12-12-2310-hwp0-single-fan.md) |
| 2026-12-13 | Claude Code · claude-opus-5-5 | 학생 결정에 따라 core/actuator.py 3팬 검증의 85% 상한 거부를 복원하고 테스트를 교체함(양성 대조 포함, 노트북·Pi 99 passed). F2/F3 기동 진단을 사전등재하고 학생이 실행함. 두 팬 모두 20%에서 기동했고 레지스터는 일치함. F3 85% 구간에서 재가속 없이 감속 중으로 관찰되어 첫 이상으로 중단하고 유지 진단을 보류함. raw 로그 5개를 보존하고 런 2개를 VOID 무결성으로 등록함. | APPROVE | [2026-12-13-0007-hwp0-duty-guard](meeting-notes/2026-12-13-0007-hwp0-duty-guard.md) |
| 2026-12-13 | Claude Code · claude-opus-5-5 | F3 85% 정지 기동 진단을 사전등재하고 학생이 F3·F2를 실행함. F3는 정지 상태 85%에서 기동하여 이전 이상을 관찰 타이밍으로 정리함. F2 반전 보고를 계기로 학생 관찰이 observation 위의 직전 구간 줄에 대응되어 있었음을 확인함. 하드웨어 이상은 발견하지 않음. 채팅 보고 없던 F3 추가 런을 로그에서 발견해 등록함. raw 로그 5개 보존, 런 4개 VOID 등록, incident 기록. | APPROVE | [2026-12-13-0036-f3-85-stopstart](meeting-notes/2026-12-13-0036-f3-85-stopstart.md) |
| 2026-12-13 | Claude Code · claude-opus-5-5 | 학생 결정 A에 따라 F1–F3 기동 최저 Duty 재측정(정지 분리 격자 0 10 0 20 0 30 0 40 0 50 0)을 계획·사전등재함. 학생이 F1을 실행했으나 런 도중 F1 빨간선이 회전하는 팬에 걸려 팬 쪽 커넥터에서 이탈함. 레지스터는 PASS, 물리 판정은 NOT VERIFIED로 등록하고 첫 이상으로 F2/F3를 실행하지 않음. incident 기록, raw 로그 2개 보존. | APPROVE | [2026-12-13-0059-start-duty-remeasure](meeting-notes/2026-12-13-0059-start-duty-remeasure.md) |
| 2026-12-13 | Claude Code · claude-opus-5-5 | 학생 결정에 따라 F1 복구 대기 중 HW-P3 카메라 진단을 계획·사전등재함. 학생이 camera_check --seconds 10 --save 40을 실행함. 320x240, 19.3 FPS, 오류 0이나 프레임 1→2 간격 426.8 ms(센서 399.9 ms)로 사전 기준 최대 간격 FAIL. live_dock은 실행하지 않음. 로그, PNG 3장, 40장 해시 목록을 보존하고 런 1개를 VOID 무결성으로 등록함. | APPROVE | [2026-12-13-0132-hwp3-camera-check](meeting-notes/2026-12-13-0132-hwp3-camera-check.md) |
