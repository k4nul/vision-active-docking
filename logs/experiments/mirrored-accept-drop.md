# 실험: mirrored-accept-drop

## 1. 사전등재 (실행 전)
세션: 2026-12-14-1322-image-orientation-check
- hypothesis: 좌우 반전을 반영한 fan_geometry(N90·S180·E0·W270)로 1 m 받기에서 팬이 상자를 화면 중앙(목표 160,120) 쪽으로 옮김.
- baseline: 1251 edge-fix-drop 받기 a1–a3: 구 설정(S0·E180), 팬 구동 3/3, 3회 모두 화면 오른쪽 이탈, 학생 W 낙하.
- comparison: live_dock --config config/hardware-rpi-pca9685-4fan.yaml --actuator pca9685 --enable-output --seconds 40 --exposure-us 3000 --gain 8, 약 1 m·막대, 상자를 카메라 위에 듦, 받기 3회.
- matched_inputs: 1251과 같은 물체·캐노피·막대·높이·노출·코드(cc9fc3e). 다른 점: fan_geometry S·E 값.
- common_config: config/hardware-rpi-pca9685-4fan.yaml(max 85, accept (160,120)), 3 ms·게인 8.
- metric: ACCEPT_GUIDE·팬 ON 프레임, 팬별 출력, 팬 ON 구간 첫·마지막 화면 좌표와 목표까지 거리 변화, 이탈 방향, fault·watchdog, 종료 OFF, 학생 낙하 방위.
- acceptance: scout n=3. 런 유효: fault·watchdog 없음, 종료 OFF, ACCEPT_GUIDE 1프레임 이상. 목표까지 거리 변화와 낙하 방위를 1251과 비교 보고함. 결론 근거로 쓰지 않음.
- stop: 상자 없이 팬 지속 회전, 이상 소음·진동·냄새·연기, ACTUATOR FAULT·ALL-OFF FAILED 시 Ctrl+C 후 플러그 분리. 팬 미동작 2회 연속이면 중단 후 보고.
- stage: scout
- replicates: 3

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
