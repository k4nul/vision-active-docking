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
| supply-off-131923 | 팬 전원 차단, 실물 PCA9685와 W(CH3) 20% 출력 읽기 | logs/raw/20261213-131923-four-fan-watchdog-supply-off.jsonl | 학생이 팬 전원 차단 단계 실행을 보고함. 실물 PCA9685 W(CH3) 20%, 20 Hz 10회, timeout 300 ms, watchdog 스레드 10 ms, 실제 PWM 196.88760080645162 Hz, N/S/E 0%, expiry-only.\n | PASS |
| supply-on-132016 | 차단 조건 통과 후 팬 전원 연결 상태의 W(CH3) 20% 단독 탐색 | logs/raw/20261213-132016-four-fan-watchdog-supply-on.jsonl | 학생이 팬 전원 연결 조건의 W 회전을 보고함. W(CH3) 20%, 20 Hz 10회, timeout 300 ms, 검사 스레드 10 ms, 실제 PWM 196.88760080645162 Hz, N/S/E 0%, expiry-only. 헤더 +dirty 보존, 코드·설정이 커밋과 일치함을 후속 확인함.\n | PASS |

## 3. 결과
4팬 실물 PCA9685 소프트웨어 watchdog 탐색. W(CH3) 단독 20%, 20 Hz 명령 10회, 스레드 검사 10 ms, timeout 300 ms, 실제 PWM 196.89 Hz. 프로그램이 실행 중인 상태에서 명령 갱신을 중단함.

| 조건 | W 읽기값 | N/S/E 읽기값 | 마지막 명령부터 첫 전 채널 OFF | 재활성화 전 후속 명령/종료 | 로그 무결성 |
|---|---:|---:|---:|---|---|
| 팬 전원 차단 | 20.00% | 0% | 361.8 ms | OFF / OFF | PASS |
| 팬 전원 연결 | 20.00% | 0% | 334.3 ms | OFF / OFF | PASS |

조건마다 n=1. 두 런 모두 watchdog_expired 표시와 300–400 ms 판정 구간 충족. 학생이 팬 전원 연결 단계에서 W 회전과 물리적 정지를 관찰함. 보고한 지연은 PCA9685 첫 OFF 읽기까지의 시간이며 팬 정지 시각은 계측하지 않음. 공급 전원 연결 로그에 +dirty 표기가 있고 후속 확인에서 코드·설정은 커밋과 일치함. 두 조건 모두 사전등재 기준 PASS. Pi 전원 손실, 프로세스 강제 종료 및 독립 차단은 미검증임.


## 4. 다음
실패/VOID를 삭제하지 않음.
