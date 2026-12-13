# 실험: four-fan-hold-duty-grid

## 1. 사전등재 (실행 전)
세션: 2026-12-13-1304-four-fan-hold-duty-grid
- hypothesis: 20%에서 기동한 각 팬에서 하강 격자로 마지막 회전 유지와 첫 정지 격자를 관찰할 수 있음.
- baseline: 팬별 첫 0% 정지 및 20% 기동
- comparison: 단일 팬 연속 하강 10/8/6/4/2%, 마지막 0%
- matched_inputs: N/S/E/W 각각 별도 실행, 0 20 10 8 6 4 2 0%, 단계당 4초, 갱신 20 Hz, --continuous, 같은 장착·전원·배선.
- common_config: config/hardware-rpi-pca9685-4fan.yaml, N0/S1/E2/W3, PWM 설정 200 Hz, max Duty 85%, timeout 300 ms, readback ON. 실제 PWM 주파수는 로그에 보존함.
- metric: 단계 끝 회전/정지, 마지막 유지 및 첫 정지 격자, readback 오차, fault/watchdog, tick 및 종료 출력.
- acceptance: 각 팬 8단계에서 로그 무결성 PASS, 읽기값 오차 ≤0.05%p, 비대상 출력 0, fault·watchdog 만료 없음, 최종 OFF. 20% 기동 후 각 단계 관찰 확보. 2%까지 회전 시 관찰 한계를 명시함.
- stop: 20% 기동 실패, 비대상 팬 움직임, 이상 소음·진동, readback 이상, fault 또는 watchdog 만료 시 중단함. 수동 차단 스위치를 손 닿는 곳에 둠.
- stage: scout
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
