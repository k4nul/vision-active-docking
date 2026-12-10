# Handoff: 형상관리 이식 및 과거 기록 복구

**상태**: workflow migration; historical evidence pending; physical hardware NOT VERIFIED.
**기준 커밋**: `84aa894a4c36eacce2c25bbf267f8d43dbc1b686` (이식 직전 main). 이식 커밋은 git log에서 확인함.
**마지막 종료**: 2026-12-10 이식 세션; 정확한 종료 시각 및 학생 검토는 미확인함.

## 세션 시작
1. git status → 안전한 git pull --ff-only → 기준 커밋 이후 git log 전체 확인 → 이 문서 정독 → 계획 보고 → 학생 승인.

## 다음 작업 시퀀스
1. 하드웨어·소프트웨어 과거 대화 원본을 확보하고, 중복 없는 세션별 복구 계획을 보고함.
2. 학생 승인 후 회의록·AI 사용 기록·기존 증거를 복구함. 사전등재를 소급 작성하지 않음.
3. 복구 결과를 학생이 검토하고, 별도 세션에서 적재 및 기록 정합성을 검증함.
4. 학생 승인 후 Pi 기준선 확인 및 HW-P0부터 실물 검증 계획을 보고함.

## 핵심 진입점
- docs/PROJECT_MAP.md, docs/HARDWARE_DESIGN.md, docs/RPI_TESTING.md, docs/PROTOTYPES.md.
- 기존 handoff 근거: `84aa894a4c36eacce2c25bbf267f8d43dbc1b686:docs/HANDOFF.md`.
- 2026-11-26 기록: Python 72 tests 및 synthetic dry run 통과; Pi ROS 메시지 smoke 기록 존재; 실제 팬/closed loop 미검증; Pi SSH timeout 기록 존재.
- PCA9685/vision/runtime 구현은 시뮬레이션 기반이며 ROS node/launch 미완료임.

## 확정 (재론 불요)
- 학생의 2026-12-10 지시: 기존 저장소에 과목 형상관리 구조를 적용하고 HW/SW 대화 복구용 프롬프트를 분리함 (정확한 입력 시각 미확보; 이식 회의록 참조).
- 이전 기술 결정의 결정자·시각은 원본 복구 후 확정함.

## 미결 (결정할 사람)
- 학생: 실제 BOM/드라이버, 허용 마커 ID, 실험 판정 기준, 과거 대화 누락, 최종 일정 및 AI trailer.
- 학생: 이식 결과 검토 및 다음 작업 승인. 에이전트가 승인으로 간주하지 않음.

## 환경 유의
- Pi는 SSH alias 사용. 실물 구동은 학생만 실행함. 독립 cutoff/watchdog 검증 전 무인 구동 금지.
