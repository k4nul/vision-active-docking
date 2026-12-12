# 실험: hwp0-single-fan-50-20261212

## 1. 사전등재 (실행 전)
세션: 2026-12-12-2310-hwp0-single-fan
- hypothesis: 시작 전 16채널 0%와 현장 준비 확인 후, 각 50% 명령이 선택한 팬 하나에만 적용되고 OFF 명령과 프로그램 종료 후 모든 팬이 실제로 정지함.
- baseline: 각 명령 시작 전에 pca9685_check --read-only로 16채널 duty=0을 읽고, 학생이 모든 팬의 실제 정지를 확인함. 비영점이면 실행하지 않음.
- comparison: F1_50→OFF, F2_50→OFF, F3_50→OFF 순서로 별도 명령을 학생이 실행하고 각 명령 후 관찰을 전달함. 동시 구동 명령은 실행하지 않음.
- matched_inputs: 동일 5V3A 외부 공급, DFR0457 V1.0 세 개, 5V0.2A 팬 세 개, CH0=F1/CH1=F2/CH2=F3 매핑, 교체된 Pi 3 보드(재설치 Bookworm)의 ~/vision-active-docking-hwp0 사전등재 commit 리비전을 사용함.
- common_config: 각 명령 --levels 0 50 0 --seconds 1 --ask --enable-output, config/hardware-rpi-pca9685.yaml 기본값(PWM 후보 200Hz, 최대 85%, command timeout 300ms, readback 검증)을 유지함. --config/--freq 재정의 없음. 학생이 ENABLE을 직접 입력함.
- metric: 선택 채널 duty/readback, 나머지 15채널 0%, 종료 후 16채널 0%, 학생의 팬1/2/3 회전·무동작·정지 관찰, 교차구동·소음·열·냄새, 명령과 종료 로그를 기록함.
- acceptance: 선택 채널 50% readback과 나머지 15채널 0%, 종료 16채널 0%를 충족한 항목만 레지스터 PASS임. 해당 팬만 회전하고 OFF/종료 후 모든 팬 정지를 학생이 확인한 항목만 물리 PASS이며, 관찰하지 않은 항목은 NOT VERIFIED임. 50% 미기동은 원인 미확정으로 표시함. n=1 진단이며 성능 확증으로 확대하지 않음.
- stop: 첫 예상 외 현상에서 다음 팬으로 넘어가지 않음. 출력 불일치·I2C 오류·timeout에서 도구가 전체 OFF를 시도함. 합선·열·냄새·예상 외 회전·정지 실패 시 학생이 즉시 외부 팬 전원을 차단함. 현장 준비(차단 스위치·고정·배선) 미확인 시 실행을 보류함.
- stage: diagnostic
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
