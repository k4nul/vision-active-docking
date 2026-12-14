# 실험: vstick-reject-drop

## 1. 사전등재 (실행 전)
세션: 2026-12-14-1408-ambiguity-clear-rule
- hypothesis: 모호성 1 s 해제 규칙(ambiguity_clear_frames 20)과 세로 막대·중앙 들기로 마커 없는 상자에서 REJECT 판정과 밀어내기 팬 구동이 실물로 재현됨.
- baseline: 1212 밀어내기 1/3(2프레임), 1251 밀어내기 0/2, 1351 세로 막대 확인 REJECT 0(진입 순간 모호성으로 차단).
- comparison: 단계 3: live_dock --actuator none 30 s 1회. 단계 4: live_dock --config config/hardware-rpi-pca9685-4fan.yaml --actuator pca9685 --enable-output --seconds 40 --exposure-us 3000 --gain 8, 마커 가린 상자를 세로 막대로 약 1 m·화면 중앙에 듦, 밀어내기 3회.
- matched_inputs: 1351과 같은 상자·캐노피·막대·높이·노출·들기 위치. 다른 점: decision.py 모호성 해제 규칙.
- common_config: config/hardware-rpi-pca9685-4fan.yaml(fan_geometry N90·S180·E0·W270, max 85, reject (290,120), ambiguity_clear_frames 20), 3 ms·게인 8.
- metric: REJECT_GUIDE·팬 ON 프레임, 팬별 출력, 팬 ON 구간 목표(290,120)까지 거리 변화, 모호성·해제 이유 프레임, fault·watchdog, 종료 OFF, 학생 낙하 방위.
- acceptance: scout n=3(단계 4). 런 유효: fault·watchdog 없음, 종료 OFF, REJECT_GUIDE 1프레임 이상. 결론 근거로 쓰지 않음.
- stop: 상자 없이 팬 지속 회전, 이상 소음·진동·냄새·연기, ACTUATOR FAULT·ALL-OFF FAILED 시 Ctrl+C 후 플러그 분리. 팬 미동작 2회 연속이면 중단 후 보고. 단계 3에서 REJECT가 없으면 단계 4를 하지 않음.
- stage: scout
- replicates: 3

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
