# 실험: four-fan-adjacent-combos

## 1. 사전등재 (실행 전)
세션: 2026-12-13-1323-four-fan-adjacent-combos
- hypothesis: 인접 팬 두 채널을 각각 20%로 명령하면 두 팬이 회전하고 비대상 두 채널은 OFF를 유지함.
- baseline: 각 조합의 전원 출력 OFF 단계, 및 이전 단독 기동 관찰.
- comparison: N+E, N+W, S+E, S+W 각각 대상 팬 두 개에 20%, 비대상 0%.
- matched_inputs: 동일 장착, 전원, 4팬 설정, 2초/단계, 20 Hz 명령, 조합별 별도 --combo --ask 실행 및 뒤따르는 전 채널 0% 단계.
- common_config: config/hardware-rpi-pca9685-4fan.yaml, N0/S1/E2/W3, PWM 설정 200 Hz, max Duty 85%, timeout 300 ms, readback ON. 실제 PWM 로그 보존.
- metric: 두 팬의 동시 회전 및 OFF 뒤 정지, 대상/비대상 읽기값, 단계 tick, fault·watchdog, 종료 출력.
- acceptance: 대상 읽기값 오차 ≤0.05%p, 비대상 0%, 두 대상 팬 회전 및 OFF 뒤 정지 관찰, fault·watchdog 만료 없음, 두 단계의 로그 무결성 PASS, 종료 시 전 채널 OFF.
- stop: 한 팬만 회전, 비대상 팬 움직임, 이상 소음·진동, 읽기값 이상, fault·watchdog 만료 시 즉시 중단함. 수동 차단 스위치를 손 닿는 곳에 두고 현장 학생만 실행함.
- stage: scout
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
