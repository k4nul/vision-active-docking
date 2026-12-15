# 실험: four-fan-rotation-recheck

## 1. 사전등재 (실행 전)
세션: 2026-12-15-1002-fan-rotation-check
- hypothesis: 현재 배선·외부 5 V 전원에서 N/S/E/W 네 팬이 각각 단독 30%와 85% 2초 출력 시 회전함. 회전하지 않는 팬이 있으면 해당 채널의 드라이버·배선 이상(H3) 후보로 남김.
- baseline: 각 팬의 앞뒤 0% 정지 구간
- comparison: N/S/E/W 단독, 각 30%, 85%
- matched_inputs: 동일 장착·전원·배선에서 팬별 0 30 0 85 0% 순서, 단계마다 2초, 20 Hz 갱신, --ask 응답 전에 출력 OFF. 2026-12-13 four-fan-start-duty-grid와 같은 절차.
- common_config: config/hardware-rpi-pca9685-4fan.yaml, N0/S1/E2/W3, 설정 PWM 200 Hz, 벤치 상한 85%, timeout 300 ms, readback ON. 로그에 실제 PWM 주파수 보존.
- metric: 팬별 단계별 회전/정지/이상 관찰, 명령-readback 차이, fault/watchdog, 종료 출력과 tick 무결성.
- acceptance: 20단계와 최종 close 기록, 로그 무결성 PASS, 비대상 팬 출력 0, readback 오차 ≤0.05%p, fault·watchdog 만료 없음, 0% 구간 완전 정지 및 종료 모두 OFF. 네 팬 모두 30%·85%에서 회전 관찰 시 회전 확인으로 판정함.
- stop: 완전 정지 미확인, 비대상 팬 움직임, 회전하지 않는 팬 발견, 이상 소음·진동·발열·냄새, readback 이상, fault 또는 watchdog 만료에서 즉시 중단함. 현장의 학생만 실행하며 수동 전원 차단을 손 닿는 곳에 둠.
- stage: diagnostic
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
