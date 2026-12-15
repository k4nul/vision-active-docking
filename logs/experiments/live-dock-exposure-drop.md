# 실험: live-dock-exposure-drop

## 1. 사전등재 (실행 전)
세션: 2026-12-14-1107-live-dock-exposure-drop
- hypothesis: 3 ms·게인 8의 live_dock 4팬 폐루프는 놓은 뒤 마커 상자에서 ACCEPT_GUIDE, 마커 가린 상자에서 REJECT_GUIDE로 팬을 구동하며, 받기는 카메라 위(중앙) 쪽, 밀어내기는 화면 오른쪽(가정상 E) 쪽으로 낙하를 옮김.
- baseline: 팬 OFF 학생 육안 관찰(2026-12-14 fan-direction-confirm r2–r7: W, N, 중앙, 중앙, 중앙, E–S 사이).
- comparison: live_dock --config config/hardware-rpi-pca9685-4fan.yaml --actuator pca9685 --enable-output --seconds 20 --exposure-us 3000 --gain 8, 받기(마커 상자) 3회, 밀어내기(마커 가린 상자) 3회.
- matched_inputs: 같은 물체·캐노피, 같은 카메라·팬 배치, background learned 전 화면 비우기, 카메라 위 근처 손으로 놓고 즉시 손·팔 빼기, 조건당 3회, 런 사이 착지 물체 제거, 같은 노출·게인.
- common_config: config/hardware-rpi-pca9685-4fan.yaml(N0/S1/E2/W3, fan_geometry N90/S0/E180/W270, PWM 200 Hz, timeout 300 ms, readback ON, max 85, accept (160,120), reject (290,120)), 3 ms·게인 8.
- metric: 학생 런별 낙하 방위(8방위/중앙), 모드별 프레임 수, 팬 명령·applied, 마커 검출 프레임, fault·watchdog, 종료 OFF, 실제 루프 주기와 check_log.
- acceptance: scout 조건당 n=3. 런 유효: fault·watchdog 없음, 종료 OFF, 해당 모드(ACCEPT_GUIDE/REJECT_GUIDE) 1프레임 이상. 방향 후보: 받기 중앙, 밀어내기 E쪽 낙하가 3회 중 2회 이상. 결론 근거로 쓰지 않음.
- stop: 상자 없이 팬 지속 회전, 이상 소음·진동·냄새·연기, ACTUATOR FAULT·ALL-OFF FAILED 시 Ctrl+C 후 플러그 분리. 같은 조건에서 팬이 한 번도 안 켜진 런 2회 연속이면 그 조건 중단 후 보고.
- stage: scout
- replicates: 3

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| a1 | ACCEPT-no-fan | logs/raw/20261214-111236-expdrop-a1-live-dock.jsonl | live_dock 4팬 3 ms·게인 8 --enable-output 20 s, 약 20 Hz, fault·watchdog 없음, 종료 OFF. 마커 검출 22프레임, 팬 출력 0, SAFE 사유 Overlapping or multiple objects 35프레임 등. 학생 보고 낙하 방위 E(바람 없음).\n | PASS |
| a2 | ACCEPT-no-fan | logs/raw/20261214-111353-expdrop-a2-live-dock.jsonl | live_dock 4팬 3 ms·게인 8 --enable-output 20 s, 약 20 Hz, fault·watchdog 없음, 종료 OFF. 마커 검출 24프레임, 팬 출력 0, SAFE 사유 Overlapping or multiple objects 44프레임 등. 학생 보고 낙하 방위 W(바람 없음).\n | PASS |
| a3 | ACCEPT-no-fan | logs/raw/20261214-111511-expdrop-a3-live-dock.jsonl | live_dock 4팬 3 ms·게인 8 --enable-output 20 s, 약 20 Hz, fault·watchdog 없음, 종료 OFF. 마커 검출 5프레임, 팬 출력 0, SAFE 사유 Overlapping or multiple objects 20프레임 등. 학생 보고 낙하 방위 S(바람 없음).\n | VOID |
| r1 | REJECT-no-fan | logs/raw/20261214-111554-expdrop-r1-live-dock.jsonl | live_dock 4팬 3 ms·게인 8 --enable-output 20 s, 약 20 Hz, fault·watchdog 없음, 종료 OFF. 마커 검출 0프레임, 팬 출력 0, SAFE 사유 Overlapping or multiple objects 23프레임 등. 학생 보고 낙하 방위 NW(바람 없음).\n | PASS |
| r2 | REJECT-no-fan | logs/raw/20261214-111628-expdrop-r2-live-dock.jsonl | live_dock 4팬 3 ms·게인 8 --enable-output 20 s, 약 20 Hz, fault·watchdog 없음, 종료 OFF. 마커 검출 0프레임, 팬 출력 0, SAFE 사유 Overlapping or multiple objects 31프레임 등. 학생 보고 낙하 방위 SW(바람 없음).\n | PASS |
| r3 | REJECT-no-fan | logs/raw/20261214-111702-expdrop-r3-live-dock.jsonl | live_dock 4팬 3 ms·게인 8 --enable-output 20 s, 약 20 Hz, fault·watchdog 없음, 종료 OFF. 마커 검출 0프레임, 팬 출력 0, SAFE 사유 Overlapping or multiple objects 23프레임 등. 학생 보고 낙하 방위 NE(바람 없음).\n | PASS |

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
