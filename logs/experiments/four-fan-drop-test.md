# 실험: four-fan-drop-test

## 1. 사전등재 (실행 전)
세션: 2026-12-14-1100-four-fan-drop-test
- hypothesis: 4팬 설정(fan_geometry N 90·S 0·E 180·W 270, 화면 위 = N 가정)으로 live_dock 폐루프는 마커 상자를 중앙 쪽으로, 마커 없는 상자를 바깥(화면 오른쪽, reject_target) 쪽으로 미는 바람을 냄.
- baseline: 팬 OFF 학생 육안 관찰(2026-12-14 fan-direction-confirm r2–r7: W, N, 중앙, 중앙, 중앙, E–S 사이).
- comparison: live_dock --config config/hardware-rpi-pca9685-4fan.yaml --actuator pca9685 --enable-output --seconds 20, ACCEPT 조건(마커 상자) 3회와 REJECT 조건(마커 가린 상자) 3회.
- matched_inputs: 같은 물체·캐노피, 같은 카메라·팬 배치, 카메라 위 근처 손으로 놓음(출발 위치 비고정), 조건당 3회, 런 사이 착지 물체 제거, 카메라 설정은 live_dock 기본(설정 파일).
- common_config: config/hardware-rpi-pca9685-4fan.yaml(N0/S1/E2/W3, PWM 200 Hz, timeout 300 ms, readback ON, max 85, accept_target (160,120), reject_target (290,120)), 커밋 4b28883.
- metric: 학생 런별 즉시 보고(낙하 방위 8방위/중앙, 바람이 중앙 쪽/바깥 쪽/모름), 로그 모드(ACCEPT_GUIDE/REJECT_GUIDE) 프레임 수, 팬 명령·readback, fault·watchdog, 종료 OFF, check_log.
- acceptance: scout 조건당 n=3. 런 유효: 로그 PASS, fault·watchdog 없음, 종료 OFF, 해당 모드 1프레임 이상. 방향 후보: ACCEPT에서 중앙 쪽, REJECT에서 바깥 쪽 보고가 3회 중 2회 이상. 결론 근거로 쓰지 않음.
- stop: 상자 없이 팬 지속 회전, 이상 소음·진동·냄새·연기, FAULT·ALL-OFF FAILED 출력 시 Ctrl+C 후 플러그 분리, 다음 조건 진행 전 보고함.
- stage: scout
- replicates: 3

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| a1 | ACCEPT-auto-exposure-no-fan | logs/raw/20261214-110428-drop-a1-live-dock.jsonl | live_dock 4팬 --enable-output 20 s, 자동 노출(exposure·gain 요청 없음). 모드 IDLE 291·SAFE_ACCEPT 43프레임, 팬 출력 내내 0. SAFE_ACCEPT 사유 Overlapping or multiple objects(손·팔과 상자 2물체), 마커 검출 0. 학생 보고: 캐노피 S쪽 낙하(팬 동작 없음). 조건 시험 무효.\n | VOID |

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
