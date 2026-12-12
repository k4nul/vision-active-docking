# 실험: hwp0-start-hold-duty-20261213

## 1. 사전등재 (실행 전)
세션: 2026-12-13-0007-hwp0-duty-guard
- hypothesis: 각 팬이 정지 상태에서 기동하는 Duty와 이미 회전 중에 유지되는 Duty가 다를 수 있으며, 지정 격자에서 기동 최저값과 유지 최저값 후보를 관찰할 수 있음.
- baseline: 시험 전 pca9685_check --read-only로 16채널 0%를 읽고 학생이 모든 팬 정지를 확인함. 비영점이면 실행하지 않음. F1은 이전 세션에서 20% 기동 관찰(n=1)이 있음.
- comparison: 기동 진단: F2→F3 순서로 --levels 0 20 30 40 50 60 70 85 0 --seconds 1 --ask를 별도 명령으로 실행하고, 각 구간 후 OFF와 완전 정지 확인 뒤 관찰을 입력함. 유지 진단: F1→F2→F3 순서로 --levels 50 40 30 20 0 --seconds 2 --continuous를 별도 명령으로 실행함. 동시 구동은 하지 않음.
- matched_inputs: 동일 5V3A 외부 공급, DFR0457 V1.0 세 개, 5V0.2A 팬 세 개, CH0=F1/CH1=F2/CH2=F3, 팬 방향·고정·부하를 유지하고 사전등재 commit 리비전(fafadcf 이후)을 Pi에서 사용함.
- common_config: config/hardware-rpi-pca9685.yaml 기본값(PWM 후보 200Hz, 최대 85%, command timeout 300ms, readback 검증), --config/--freq 재정의 없음, CH3–CH15 항상 OFF, 기동 구간 1초, 유지 구간 2초, 유지 진단은 --continuous로 단계 사이 재enable/OFF 없음. 학생이 ENABLE을 직접 입력함.
- metric: 각 Duty의 readback, 기동/미기동(기동 진단 operator 입력), 유지 진단에서 회전이 멈춘 Duty(학생 채팅 원문), 다른 팬 동작, 이상 소음·열·냄새, close 출력과 종료 후 16채널 0%를 기록함.
- acceptance: 기동 격자 20–85%에서 정지 상태로부터 시작한 최저 관찰 Duty와 유지 격자 20–50%에서 계속 회전한 최저 관찰 Duty를 후보로만 보고함. 20%에서 작동하면 20% 이하라는 범위만 주장함. 관찰하지 않은 항목은 NOT VERIFIED이며 n=1 진단을 성능 확증으로 확대하지 않음.
- stop: 이상 회전·정지 실패·과열·냄새·합선·공급 이상의 첫 건에서 학생이 즉시 외부 팬 전원을 차단하고 다음 명령으로 넘어가지 않음. FAULT/ALL-OFF FAILED 출력 시 즉시 차단함. 낮은 Duty 미기동은 고장 확정이 아님. 기동 진단은 팬이 완전히 멈춘 뒤에 관찰을 입력하여 다음 구간을 진행함.
- stage: diagnostic
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
