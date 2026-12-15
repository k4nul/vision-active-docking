# 실험: hwp1-landing-third

## 1. 사전등재 (실행 전)
세션: 2026-12-14-1738-hwp1-landing-third-start
- hypothesis: 받기용 마커 상자 낙하에서 팬 ON이 팬 OFF보다 착지를 프레임 안(카메라 쪽)으로 더 자주 들여보냄, 낙하 높이 약 1 m와 최대 높이 모두에서(1447 중단분 재시작).
- baseline: OFF: live_dock --actuator none(같은 판정·로그, 팬 구동 없음).
- comparison: ON: live_dock --config config/hardware-rpi-pca9685-4fan.yaml --actuator pca9685 --enable-output --seconds 40 --exposure-us 3000 --gain 8. OFF는 같은 명령에서 --actuator none, --enable-output 없음.
- matched_inputs: 같은 마커 상자·캐노피·막대·노출·설정, 높이별 OFF·ON 교대(OFF, ON, OFF, ON, OFF, ON), 실행 직후 화면 비움, 프레임 출력 시작 뒤 마커가 카메라를 향하게 막대로 듦, 위치는 학생 체감 카메라 바로 위, OFF는 든 뒤 약 3 s, ON은 학생이 팬 구동을 본 뒤 1–2 s에 놓음(5 s 안에 안 보이면 놓지 않음).
- common_config: config/hardware-rpi-pca9685-4fan.yaml(fan_geometry N90·S180·E0·W270, max 85, accept (160,120), ambiguity_clear_frames 20), 코드 02ac58b 이후.
- metric: 학생 보고 착지 프레임 안·밖과 방위, 조건·높이별 프레임 안 비율, ON 런 놓기 전 팬 구동 학생 보고, ACCEPT_GUIDE·REJECT_GUIDE·팬 ON 프레임·팬 ON 구간 목표 거리 변화, 로그 fault·watchdog·종료 OFF.
- acceptance: scout 조건·높이당 n=3. 런 유효: 로그 20 Hz 기준 충족, fault·watchdog 없음, 종료 OFF, 학생 착지 보고 있음, ON은 놓기 전 팬 구동 학생 확인과 ACCEPT_GUIDE 1프레임 이상(아니면 팬 미동작 런으로 따로 보고). OFF 대비 ON 프레임 안 비율 차이를 보고하되 결론 근거로 쓰지 않음.
- stop: 상자 없이 팬 지속 회전, 이상 소음·진동·냄새·연기, ACTUATOR FAULT·ALL-OFF FAILED 시 Ctrl+C 후 플러그 분리. ON에서 팬 명령이 있는데 학생이 팬 미구동을 보면 낙하 중단, 배선을 건드리지 않고 pca_fan_sweep --combo S=50,W=50 --seconds 3 1회로 전원 경로 확인. 높은 높이에서 학생이 불안정하면 그 높이 중단.
- stage: scout
- replicates: 3

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| l-off1 | OFF-low | logs/raw/20261214-174125-hwp1t-l-off1-live-dock.jsonl | 안 NW (배경 학습 중 상자가 화면에 있었음, 착지 뒤 유령 물체 34 s ACCEPT_GUIDE, 높이 약 1 m)\n | PASS |
| l-on1 | ON-low | logs/raw/20261214-174447-hwp1t-l-on1-live-dock.jsonl | 밖 N, 놓기 전 팬 돎(학생), 높이 약 1 m\n | PASS |
| l-off2 | OFF-low | logs/raw/20261214-174713-hwp1t-l-off2-live-dock.jsonl | 안 중앙, 높이 약 1 m\n | PASS |
| l-on2 | ON-low | logs/raw/20261214-174921-hwp1t-l-on2-live-dock.jsonl | 안 NW, 놓기 전 S 팬 돎(학생), 높이 약 1 m\n | PASS |
| l-off3 | OFF-low | logs/raw/20261214-175131-hwp1t-l-off3-live-dock.jsonl | 안 중앙(튕겨 이동, 첫 착지 기준), 착지 뒤 모서리 정지 물체가 받기 판정 승계 약 30 s, 높이 약 1 m\n | PASS |
| l-on3 | ON-low | logs/raw/20261214-175550-hwp1t-l-on3-live-dock.jsonl | 중앙쪽(안/밖 미보고, 중앙이므로 안으로 해석, 가정), 놓기 전 팬 확인 미보고, 높이 약 1 m\n | PASS |
| x-unrep1 | OFF-high-excluded | logs/raw/20261214-175803-hwp1t-excluded-h-off-unreported-live-dock.jsonl | 제외: 착지 미보고\n | PASS |
| x-unrep2 | OFF-high-excluded | logs/raw/20261214-175914-hwp1t-excluded-h-off-unreported-live-dock.jsonl | 제외: 착지 미보고\n | PASS |
| x-unrep3 | OFF-high-excluded | logs/raw/20261214-180011-hwp1t-excluded-h-off-unreported-live-dock.jsonl | 제외: 착지 미보고\n | PASS |
| h-off1 | OFF-high | logs/raw/20261214-180139-hwp1t-h-off1-live-dock.jsonl | NE, 안/밖 미확보(학생: OFF 6회에 안·밖 모두 있었음), 높이 약 2 m\n | PASS |
| h-off2 | OFF-high | logs/raw/20261214-180248-hwp1t-h-off2-live-dock.jsonl | S, 안/밖 미확보, 높이 약 2 m\n | PASS |
| h-off3 | OFF-high | logs/raw/20261214-180346-hwp1t-h-off3-live-dock.jsonl | W, 안/밖 미확보, 높이 약 2 m\n | PASS |
| h-off-x1 | OFF-high-extra | logs/raw/20261214-180450-hwp1t-h-off-extra1-live-dock.jsonl | W, 안/밖 미확보, 높이 약 2 m, 계획 외 추가 OFF\n | PASS |
| h-off-x2 | OFF-high-extra | logs/raw/20261214-180551-hwp1t-h-off-extra2-live-dock.jsonl | N, 안/밖 미확보, 높이 약 2 m, 계획 외 추가 OFF\n | PASS |
| h-off-x3 | OFF-high-extra | logs/raw/20261214-180654-hwp1t-h-off-extra3-live-dock.jsonl | N, 안/밖 미확보, 높이 약 2 m, 계획 외 추가 OFF\n | PASS |
| h-on1 | ON-high | logs/raw/20261214-180922-hwp1t-h-on1-live-dock.jsonl | 밖 W, 놓기 전 팬 확인 미보고, 높이 약 2 m\n | PASS |
| h-on2 | ON-high | logs/raw/20261214-181028-hwp1t-h-on2-live-dock.jsonl | 안 N, 놓기 전 팬 확인 미보고, 높이 약 2 m\n | PASS |
| h-on3 | ON-high | logs/raw/20261214-181132-hwp1t-h-on3-live-dock.jsonl | 안 중앙, 놓기 전 팬 확인 미보고, 높이 약 2 m\n | PASS |

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
