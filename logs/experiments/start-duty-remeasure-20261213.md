# 실험: start-duty-remeasure-20261213

## 1. 사전등재 (실행 전)
세션: 2026-12-13-0059-start-duty-remeasure
- hypothesis: 이전 채팅 기반 기동 관찰은 관찰-구간 대응이 한 구간 밀렸을 수 있으며, 정지 상태에서 각 Duty를 단독 인가하고 해당 구간을 직접 관찰하면 F1–F3 각각의 기동 최저 관찰 Duty를 10%p 해상도로 다시 얻을 수 있음.
- baseline: 시험 전 pca9685_check --read-only로 16채널 0%를 읽고 학생이 모든 팬 정지를 확인함. 비영점이면 실행하지 않음. 이전 기록: F1 20% 기동, F2/F3 20% 이하(대응 오류 가능).
- comparison: F1→F2→F3 순서로 각 팬 단독 `--levels 0 10 0 20 0 30 0 40 0 50 0 --seconds 2 --ask` 실행. 각 비영 Duty 사이에 0% 구간을 두어 정지 상태 기동을 비교함. 동시 구동은 하지 않음.
- matched_inputs: 동일 5V3A 외부 공급, DFR0457 V1.0 세 개, 5V0.2A 팬 세 개, CH0=F1/CH1=F2/CH2=F3, 팬 방향·고정·부하를 유지하고 사전등재 commit 리비전을 Pi에서 사용함.
- common_config: config/hardware-rpi-pca9685.yaml 기본값(PWM 후보 200Hz, 최대 85%, command timeout 300ms, readback 검증), --config/--freq 재정의 없음, 구간 2초, --ask로 각 구간 후 OFF. 학생이 ENABLE을 직접 입력함.
- metric: 구간별 readback, 학생 operator 입력(방금 끝난 구간 2초 동안 spun/no spin/hum), 구간 간 t_mono 간격, 다른 팬 동작, 이상 소음·열·냄새, close 출력과 종료 후 16채널 0%. 런 후 captures/hw 목록을 대조해 보고되지 않은 런을 확인함.
- acceptance: 기동 최저 관찰 Duty는 정지 상태에서 spun이 기록된 최저 격자값이며 그보다 높은 모든 격자값도 spun이어야 함. 0% 구간은 모두 no spin이어야 하며 아니면 해당 런 물리 판정 NOT VERIFIED. 앞 구간 종료 후 다음 비영 구간 시작까지 3 s 미만이면 해당 구간 NOT VERIFIED. 레지스터는 readback 일치, 다른 팬 채널 0%, 종료 16채널 0%일 때만 PASS. operator 입력이 비면 채팅 보고로 보충하고 출처를 구분함. n=1 진단이며 확증으로 확대하지 않음.
- stop: 선택 외 팬 회전·정지 실패·과열·냄새·합선·공급 이상의 첫 건에서 학생이 즉시 외부 팬 전원을 차단하고 다음 명령으로 넘어가지 않음. FAULT/ALL-OFF FAILED 출력 시 즉시 차단함. 50%에서 미기동 등 이전 결과와 모순되는 첫 이상에서 다음 팬으로 넘어가지 않고 보고함.
- stage: diagnostic
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
