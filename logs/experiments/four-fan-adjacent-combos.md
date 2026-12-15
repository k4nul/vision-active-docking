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
| hw-ne-132512 | N+E 20% 단독 조합 | logs/raw/20261213-132512-four-fan-combo-ne.jsonl | 4팬 설정, N+E 대상 각각 20%, 비대상 0%, 뒤따르는 전 채널 0%. 2초/단계, 20 Hz 갱신, 실제 PWM 196.88760080645162 Hz, readback ON, --ask. 채팅 관찰 별도 기록.\n | PASS |
| hw-sw-132548 | S+W 20% 단독 조합 | logs/raw/20261213-132548-four-fan-combo-sw.jsonl | 4팬 설정, S+W 대상 각각 20%, 비대상 0%, 뒤따르는 전 채널 0%. 2초/단계, 20 Hz 갱신, 실제 PWM 196.88760080645162 Hz, readback ON, --ask. 채팅 관찰 별도 기록.\n | PASS |
| hw-nw-132745 | N+W 20% 단독 조합 | logs/raw/20261213-132745-four-fan-combo-nw.jsonl | 4팬 설정, N+W 대상 각각 20%, 비대상 0%, 뒤따르는 전 채널 0%. 2초/단계, 20 Hz 갱신, 실제 PWM 196.88760080645162 Hz, readback ON, --ask. 회전과 정지 관찰은 학생 채팅에 보존함.\n | PASS |
| hw-se-132804 | S+E 20% 단독 조합 | logs/raw/20261213-132804-four-fan-combo-se.jsonl | 4팬 설정, S+E 대상 각각 20%, 비대상 0%, 뒤따르는 전 채널 0%. 2초/단계, 20 Hz 갱신, 실제 PWM 196.88760080645162 Hz, readback ON, --ask. 회전과 정지 관찰은 학생 채팅에 보존함.\n | PASS |

## 3. 결과
인접 팬 조합 탐색, 조합별 n=1. 대상 두 채널 각각 20% 2초 뒤 전 채널 0% 2초, 명령 20 Hz, 실제 PWM 196.89 Hz.

| 조합 | 두 대상 읽기값 | 비대상 읽기값 | 동시 회전 | OFF 뒤 물리 정지 | 로그 |
|---|---|---:|---|---|---|
| N+E | 20.00%씩 | 0% | 확인 | 확인 | PASS |
| N+W | 20.00%씩 | 0% | 확인 | 확인 | PASS |
| S+E | 20.00%씩 | 0% | 확인 | 확인 | PASS |
| S+W | 20.00%씩 | 0% | 확인 | 확인 | PASS |

조합별 2단계·80 tick, 전체 최대 단계 내 간격 50.29 ms. 읽기값 최대 오차 0.00%p(로그 정밀도 0.01%p), fault·Watchdog 만료 없음, 종료 출력 전부 OFF. 회전·정지는 학생 채팅에 근거함. observation 입력은 공란 또는 터미널 제어문자였고 원본에 보존함. 네 조합 모두 사전등재 기준 PASS. 실물 풍향과 폐루프 성능은 미측정임.


## 4. 다음
실패/VOID를 삭제하지 않음.
