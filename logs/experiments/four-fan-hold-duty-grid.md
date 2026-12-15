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
| hw-n-130622 | N 단독 연속 하강 | logs/raw/20261213-130622-four-fan-hold-duty-N.jsonl | N 단독 CH0, 실제 PWM 196.88760080645162 Hz, readback ON, max 85%, timeout 300 ms. 0 20 10 8 6 4 2 0%, 각 4초, 갱신 20 Hz, 연속 하강.\n | PASS |
| hw-s-130830 | S 단독 연속 하강 | logs/raw/20261213-130830-four-fan-hold-duty-S.jsonl | S 단독, N0/S1/E2/W3 설정, 실제 PWM 196.88760080645162 Hz, readback ON, max 85%, timeout 300 ms. 0 20 10 8 6 4 2 0%, 각 4초, 갱신 20 Hz, 연속 하강.\n | PASS |
| hw-e-130911 | E 단독 연속 하강 | logs/raw/20261213-130911-four-fan-hold-duty-E.jsonl | E 단독, N0/S1/E2/W3 설정, 실제 PWM 196.88760080645162 Hz, readback ON, max 85%, timeout 300 ms. 0 20 10 8 6 4 2 0%, 각 4초, 갱신 20 Hz, 연속 하강.\n | PASS |
| hw-w-131009 | W 단독 연속 하강 | logs/raw/20261213-131009-four-fan-hold-duty-W.jsonl | W 단독, N0/S1/E2/W3 설정, 실제 PWM 196.88760080645162 Hz, readback ON, max 85%, timeout 300 ms. 0 20 10 8 6 4 2 0%, 각 4초, 갱신 20 Hz, 연속 하강.\n | PASS |

## 3. 결과
HW-P0 유지 Duty 탐색, 팬별 n=1. 단독 0/20/10/8/6/4/2/0%, 단계당 4초, 명령 20 Hz, 실제 PWM 196.89 Hz.

| 팬 | 기동 관찰 | 최저 시험 유지 격자 | 정지 관찰 | 최대 읽기값 오차 | 무결성 |
|---|---:|---:|---:|---:|---|
| N | 20% | 2% | 0% | 0.01%p | PASS |
| S | 20% | 2% | 0% | 0.01%p | PASS |
| E | 20% | 2% | 0% | 0.01%p | PASS |
| W | 20% | 2% | 0% | 0.01%p | PASS |

회전 관찰은 학생 채팅에 근거함. 팬마다 8단계/640 tick, 전체 최대 단계 내 간격 50.26 ms. 비대상 채널 출력 0%, fault·watchdog 만료 없음, 각 종료에서 전체 OFF. 사전등재 기준 통과. 2%는 시험한 최저 비영 격자이며 0–2% 사이 정확한 유지 한계는 미측정임. S/E/W 로그 헤더의 +dirty 표기를 보존함. 작업 트리 대조에서 실험 기록 변경을 확인했으며 도구·코드·설정은 커밋과 일치함.


## 4. 다음
실패/VOID를 삭제하지 않음.
