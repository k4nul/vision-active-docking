# 실험: four-fan-closed-loop-virtual

## 1. 사전등재 (실행 전)
세션: 2026-12-13-1241-four-fan-closed-loop
- hypothesis: 4팬 벡터 제어가 후보 PUSH 방향에 맞는 채널을 선택하고 가상 PCA에서 안전 한계를 지킴.
- baseline: 기존 3팬 설정 회귀 검사
- comparison: 4팬 설정 및 가상 PCA9685
- matched_inputs: 동일한 합성 영상 및 고정 제어 입력, 설정별 방향 계약을 적용함.
- common_config: 320×240, 최대 duty 85%, 명령 타임아웃 300 ms, readback 사용.
- metric: 방향별 채널, 재구성 방향 오차, 비영 명령 및 적용, OFF 상태, watchdog 지연, pytest 결과.
- acceptance: 축 4개와 대각 4개 정상 할당, 비영 제어 및 적용, 각 duty ≤85%, stale·fault·watchdog 후 OFF, CH4–15 OFF 검증, watchdog 도구 허용 지연 400 ms 이내, 전체 회귀 통과.
- stop: 물리 장치 접근 금지. 첫 실패에서 진단하고 결과를 보고함.
- stage: diagnostic
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| virtual-3fan | 기존 3팬 설정 회귀 검사 | logs/raw/20261213-124501-virtual-closed-loop-3fan.jsonl | 합성 영상 320×240, 20 Hz, 마커 ID 1, 60 frames, 배경 15 frames. 가상 PCA9685 F1=0,F2=1,F3=2, max duty 85%, watchdog 300 ms, readback ON.\n | PASS |
| virtual-4fan | 4팬 설정 및 가상 PCA9685 | logs/raw/20261213-124510-virtual-closed-loop-4fan.jsonl | 합성 영상 320×240, 20 Hz, 마커 ID 1, 60 frames, 배경 15 frames. 가상 PCA9685 N=0,S=1,E=2,W=3, max duty 85%, watchdog 300 ms, readback ON.\n | PASS |

## 3. 결과
가상 폐루프 진단 n=1씩, 동일 합성 영상(320×240, 20 Hz, ID 1, 60 프레임), 최대 duty 85%, timeout 300 ms, readback ON.

| 조건 | 기록 프레임 | 비영 명령 및 적용 | 최대 적용 duty | 최대 프레임 간격 | 종료 |
|---|---:|---:|---:|---:|---|
| 기존 3팬 | 45 | 36 및 36 | 85% | 50.01 ms | 전부 OFF |
| 4팬 | 45 | 36 및 36 | 73% | 50.01 ms | 전부 OFF |

두 로그 무결성 PASS. 가상 축 4개, 대각 4개에서 채널/방향/한계 검사 PASS. Stale 프레임 FAIL_SAFE, 86% 초과 명령 fault, CH5 이상 출력 양성 대조에서 OFF 확인. CH4–15의 정상 출력 OFF 확인. 가상 W(CH3) 50% readback 일치, watchdog 측정 252.9 ms(마지막 명령 후 50 ms 대기 뒤 측정 시작, 도구 기준 400 ms), 재활성화 전 OFF 유지. 전체 pytest 106 passed. 사전등재한 가상 검증 통과. 실물의 방향·기동·유지 Duty와 실물 watchdog은 미검증.


## 4. 다음
실패/VOID를 삭제하지 않음.
