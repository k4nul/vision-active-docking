# 실험: four-fan-physical-watchdog

## 1. 사전등재 (실행 전)
세션: 2026-12-13-1315-four-fan-physical-watchdog
- hypothesis: 프로세스 실행 중 명령 갱신이 중단되면 Pi/PCA9685 4팬 설정의 소프트웨어 watchdog이 마지막 유효 명령 후 400 ms 이내 전 채널 OFF로 만든다.
- baseline: 팬 전원 차단, 실물 PCA9685와 W(CH3) 20% 출력 읽기
- comparison: 차단 조건 통과 후 팬 전원 연결 상태의 W(CH3) 20% 단독 탐색
- matched_inputs: 동일 4팬 설정과 배선, W(CH3) 20%, 20 Hz 명령 10회, 갱신 중단, watchdog 검사 주기 10 ms. --expiry-only 사용.
- common_config: config/hardware-rpi-pca9685-4fan.yaml, N0/S1/E2/W3, 설정 PWM 200 Hz, max Duty 85%, timeout 300 ms, readback ON. 실제 PWM 기록.
- metric: 마지막 유효 명령부터 첫 all-OFF 읽기까지의 지연, watchdog_expired, 갱신 중 W/기타 읽기값, 재활성화 전 command 및 종료 all-OFF, 로그 무결성, 전원 연결 조건에서는 학생의 회전과 정지 관찰.
- acceptance: 팬 전원 차단 조건 우선. 각 런 10 refresh tick PASS, enable 전 OFF, 갱신 중 W=20% 오차 0.05%p 미만 및 비대상 0%, watchdog 만료 표시와 첫 OFF 읽기가 300–400 ms, 재활성화 없는 후속 명령과 종료에서 전체 OFF.
- stop: 시간 초과, 비대상 출력, 이상 동작 또는 fault에서 즉시 중단함. 학생이 현장에서 실행하고 수동 차단을 손 닿는 곳에 둠. 차단 조건 실패 시 팬 전원을 연결한 시험에 착수하지 않음.
- stage: scout
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
