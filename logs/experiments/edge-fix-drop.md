# 실험: edge-fix-drop

## 1. 사전등재 (실행 전)
세션: 2026-12-14-1251-ambiguity-edge-fix
- hypothesis: cc9fc3e(모호성 뒤 마커 누적, 가장자리 blob 제외)와 상자를 카메라 바로 위(화면 가운데)에 드는 방법으로, 1 m 폐루프는 1212보다 많은 런에서 받기·밀어내기 팬을 구동함.
- baseline: 1212 one-meter-drop: 받기 2/3, 밀어내기 1/3 팬 구동(같은 높이·막대, 변경 전 코드).
- comparison: live_dock --config config/hardware-rpi-pca9685-4fan.yaml --actuator pca9685 --enable-output --seconds 40 --exposure-us 3000 --gain 8, 약 1 m·막대, 상자를 카메라 바로 위에 듦, 받기 3회·밀어내기 3회.
- matched_inputs: 1212와 같은 물체·캐노피·막대·높이·노출, background learned 전 화면 비움, 런 사이 착지 물체 제거. 다른 점: 코드 cc9fc3e, 상자를 화면 가운데에 듦.
- common_config: config/hardware-rpi-pca9685-4fan.yaml(fan_geometry N90/S0/E180/W270, max 85, accept (160,120), reject (290,120)), 3 ms·게인 8.
- metric: 모드별 프레임 수, 팬 ON 프레임, edge_ignored 프레임, 2물체 SAFE·Identity continuity uncertain 프레임, fault·watchdog, 종료 OFF, 학생 낙하 방위.
- acceptance: scout 조건당 n=3. 런 유효: fault·watchdog 없음, 종료 OFF, 해당 모드 1프레임 이상. 1212 대비 팬 구동 런 수와 팬 ON 프레임을 비교 보고함. 결론 근거로 쓰지 않음.
- stop: 상자 없이 팬 지속 회전, 이상 소음·진동·냄새·연기, ACTUATOR FAULT·ALL-OFF FAILED 시 Ctrl+C 후 플러그 분리. 같은 조건 팬 미동작 2회 연속이면 중단 후 보고.
- stage: scout
- replicates: 3

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| a1 | ACCEPT | logs/raw/20261214-130344-edgefix-a1-live-dock.jsonl | live_dock 4팬 --enable-output 40 s 3 ms·게인 8 약 1 m, 코드 cc9fc3e. 받기, 상자를 화면 가운데(190,129)에서 들고 ACCEPT_GUIDE 48프레임(2.4 s) E 43–80%·W 14–73%. 2물체 1프레임, edge_ignored 0, 화면 오른쪽 이탈로 종료. 학생: 상자 W.\n | PASS |
| a2 | ACCEPT | logs/raw/20261214-130703-edgefix-a2-live-dock.jsonl | live_dock 4팬 --enable-output 40 s 3 ms·게인 8 약 1 m, 코드 cc9fc3e. 받기, ACCEPT_GUIDE 47프레임(2.35 s) E 43–51%·W 40–49%, 마커 44프레임. 2물체 1프레임, edge_ignored 0. 학생 A2 첫 보고(13:05)는 Pi에 로그 없음, 재실행분. 학생: 방위 미보고.\n | PASS |
| a3 | ACCEPT | logs/raw/20261214-130845-edgefix-a3-live-dock.jsonl | live_dock 4팬 --enable-output 40 s 3 ms·게인 8 약 1 m, 코드 cc9fc3e. 받기, ACCEPT_GUIDE 42프레임(2.1 s) E 51–58%·W 62–68%. 2물체 2프레임, edge_ignored 0. 학생: 상자 W.\n | PASS |
| r1 | REJECT-no-fan | logs/raw/20261214-131312-edgefix-r1-live-dock.jsonl | live_dock 4팬 --enable-output 40 s 3 ms·게인 8 약 1 m, 코드 cc9fc3e. 밀어내기, 팬 출력 0. 배경 학습 직후부터 (303,105) 근처 정지 물체로 2물체 635프레임, evaluable 0.\n | PASS |
| r2 | REJECT-no-fan | logs/raw/20261214-131701-edgefix-r2-live-dock.jsonl | live_dock 4팬 --enable-output 40 s 3 ms·게인 8 약 1 m, 코드 cc9fc3e. 밀어내기, 팬 출력 0. 1물체지만 evaluable 0으로 Insufficient negative evidence 314프레임, 2물체 5프레임 뒤 Identity continuity uncertain 267프레임.\n | PASS |

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
