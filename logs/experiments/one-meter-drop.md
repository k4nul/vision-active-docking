# 실험: one-meter-drop

## 1. 사전등재 (실행 전)
세션: 2026-12-14-1212-one-meter-drop
- hypothesis: 약 1 m에서 막대·고리로 든 마커 상자는 들고 있는 동안 blob 1개와 마커 검출로 ACCEPT 판정을 받아 live_dock이 팬을 구동하며, 밀어내기(마커 가림)는 REJECT로 팬을 구동함.
- baseline: 팬 OFF 학생 육안 관찰(2026-12-14 fan-direction-confirm r2–r7) 및 1212 카메라 전용 1 m 낙하(팬 없음, 화면 왼쪽 위로 이탈).
- comparison: live_dock --config config/hardware-rpi-pca9685-4fan.yaml --actuator pca9685 --enable-output --seconds 40 --exposure-us 3000 --gain 8, 약 1 m 낙하, 받기 3회·밀어내기 3회(받기 1회 먼저, 팬 동작 확인 후 진행).
- matched_inputs: 같은 물체·캐노피, 같은 카메라·팬 배치, 약 1 m(학생 실측), 막대·고리로 들고 손은 캐노피 위, background learned 전 화면 비움, 런 사이 착지 물체 제거, 같은 노출·게인.
- common_config: config/hardware-rpi-pca9685-4fan.yaml(fan_geometry N90/S0/E180/W270, PWM 200 Hz, timeout 300 ms, readback ON, max 85, accept (160,120), reject (290,120)), 3 ms·게인 8.
- metric: 모드별 프레임 수(특히 ACCEPT_GUIDE·REJECT_GUIDE), 팬 applied, 마커 검출 프레임, blob 수, fault·watchdog, 종료 OFF, 학생 런별 낙하 방위.
- acceptance: scout. 런 유효: fault·watchdog 없음, 종료 OFF, 해당 모드 1프레임 이상. 받기 1회에서 팬 출력이 0이면 진행하지 않고 보고함. 방향 후보: 받기 중앙, 밀어내기 화면 오른쪽(가정상 E) 낙하가 3회 중 2회 이상. 결론 근거로 쓰지 않음.
- stop: 상자 없이 팬 지속 회전, 이상 소음·진동·냄새·연기, ACTUATOR FAULT·ALL-OFF FAILED 시 Ctrl+C 후 플러그 분리. 같은 조건에서 팬 미동작 런 2회 연속이면 중단 후 보고.
- stage: scout
- replicates: 3

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
