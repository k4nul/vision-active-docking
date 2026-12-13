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

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
