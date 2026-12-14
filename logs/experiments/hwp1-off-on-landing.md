# 실험: hwp1-off-on-landing

## 1. 사전등재 (실행 전)
세션: 2026-12-14-1425-hwp1-off-on-landing
- hypothesis: 받기용 마커 상자 낙하에서 팬 ON이 팬 OFF보다 착지를 프레임 안(카메라 쪽)으로 더 자주 들여보냄, 낙하 높이 약 1 m와 최대 높이 모두에서.
- baseline: OFF: live_dock --actuator none(같은 판정·로그, 팬 구동 없음).
- comparison: ON: live_dock --config config/hardware-rpi-pca9685-4fan.yaml --actuator pca9685 --enable-output --seconds 40 --exposure-us 3000 --gain 8. OFF는 같은 명령에서 --actuator none, --enable-output 없음.
- matched_inputs: 같은 마커 상자·캐노피·막대·노출·설정, 높이별 OFF·ON 교대(OFF, ON, OFF, ON, OFF, ON), 들기 위치는 카메라 위 중앙(학생 체감 위치에서 E쪽 30–40 cm), ON은 팬이 돌고 1–2 s 뒤, OFF는 background learned 뒤 상자를 들고 약 3 s 뒤 놓음.
- common_config: config/hardware-rpi-pca9685-4fan.yaml(fan_geometry N90·S180·E0·W270, max 85, accept (160,120), ambiguity_clear_frames 20), 코드 02ac58b 이후.
- metric: 학생 보고 착지 프레임 안·밖과 방위, 조건·높이별 프레임 안 비율, ON 런 ACCEPT_GUIDE·팬 ON 프레임·팬 ON 구간 목표 거리 변화, 로그 fault·watchdog·종료 OFF.
- acceptance: scout 조건·높이당 n=3. 런 유효: 로그 20 Hz 기준 충족, fault·watchdog 없음, 종료 OFF, 학생 착지 보고 있음, ON은 ACCEPT_GUIDE 1프레임 이상(아니면 팬 미동작 런으로 따로 보고). OFF 대비 ON 프레임 안 비율 차이를 보고하되 결론 근거로 쓰지 않음.
- stop: 상자 없이 팬 지속 회전, 이상 소음·진동·냄새·연기, ACTUATOR FAULT·ALL-OFF FAILED 시 Ctrl+C 후 플러그 분리. ON 팬 미동작 2회 연속이면 중단 후 보고. 높은 높이에서 학생이 불안정하면 그 높이 중단.
- stage: scout
- replicates: 3

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| l-off1 | OFF-low | logs/raw/20261214-143103-hwp1-l-off1-live-dock.jsonl | OFF 낮음(약 1 m). 20 Hz, ACCEPT_GUIDE 140프레임, 팬 출력 없음(actuator none). 학생: 프레임 안 SE.\n | PASS |
| l-on1-nofan | ON-low-invalid | logs/raw/20261214-143352-hwp1-l-on1-nofan-live-dock.jsonl | ON 낮음. ACCEPT_GUIDE 233, 팬 명령 211프레임(E 최대 62%, N·S·W 최대 약 50%), 종료 OFF, fault 없음. 학생: 팬 안 돎(전원 플러그 확인 전). 2물체 442프레임. 팬 미구동으로 무효.\n | PASS |
| l-on1-retry-nofan | ON-low-invalid | logs/raw/20261214-143745-hwp1-l-on1-retry-nofan-live-dock.jsonl | ON 낮음 재시도(학생 전원 플러그 연결 후). 첫 프레임부터 물체 추적(배경 학습 중 화면에 물체 추정), REJECT_GUIDE 24프레임(마커 읽기 전 받기 상자에 REJECT 판정), ACCEPT_GUIDE 39, 팬 명령 61프레임, 2물체 560프레임, 종료 OFF, fault 없음. 학생: 팬 안 돎. 무효.\n | PASS |

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
