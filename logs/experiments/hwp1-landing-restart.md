# 실험: hwp1-landing-restart

## 1. 사전등재 (실행 전)
세션: 2026-12-14-1447-hwp1-landing-restart
- hypothesis: 받기용 마커 상자 낙하에서 팬 ON이 팬 OFF보다 착지를 프레임 안(카메라 쪽)으로 더 자주 들여보냄, 낙하 높이 약 1 m와 최대 높이 모두에서(1425 중단분 재시작).
- baseline: OFF: live_dock --actuator none(같은 판정·로그, 팬 구동 없음).
- comparison: ON: live_dock --config config/hardware-rpi-pca9685-4fan.yaml --actuator pca9685 --enable-output --seconds 40 --exposure-us 3000 --gain 8. OFF는 같은 명령에서 --actuator none, --enable-output 없음.
- matched_inputs: 같은 마커 상자·캐노피·막대·노출·설정, 높이별 OFF·ON 교대(OFF, ON, OFF, ON, OFF, ON), 배경 학습 동안 화면 비움, 마커가 카메라를 향하게 막대로 듦, 위치는 카메라 위 중앙(학생 체감 위치에서 E쪽 30–40 cm), ON은 팬이 돌고 1–2 s 뒤, OFF는 상자를 든 뒤 약 3 s 뒤 놓음.
- common_config: config/hardware-rpi-pca9685-4fan.yaml(fan_geometry N90·S180·E0·W270, max 85, accept (160,120), ambiguity_clear_frames 20), 코드 02ac58b 이후.
- metric: 학생 보고 착지 프레임 안·밖과 방위, 조건·높이별 프레임 안 비율, ON 런 ACCEPT_GUIDE·팬 ON 프레임·팬 ON 구간 목표 거리 변화, 로그 fault·watchdog·종료 OFF. ON 런 학생 팬 구동 보고, REJECT_GUIDE 프레임.
- acceptance: scout 조건·높이당 n=3. 런 유효: 로그 20 Hz 기준 충족, fault·watchdog 없음, 종료 OFF, 학생 착지 보고 있음, ON은 ACCEPT_GUIDE 1프레임 이상(아니면 팬 미동작 런으로 따로 보고). OFF 대비 ON 프레임 안 비율 차이를 보고하되 결론 근거로 쓰지 않음.
- stop: 상자 없이 팬 지속 회전, 이상 소음·진동·냄새·연기, ACTUATOR FAULT·ALL-OFF FAILED 시 Ctrl+C 후 플러그 분리. ON에서 팬 명령이 있는데 팬이 안 돌면 즉시 중단. 높은 높이에서 학생이 불안정하면 그 높이 중단.
- stage: scout
- replicates: 3

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| excluded-eoffset | OFF-low-excluded | logs/raw/20261214-144906-hwp1r-excluded-eoffset-live-dock.jsonl | 안 E (E쪽 30–40 cm에서 놓음, 놓는 위치 변경 전)\n | PASS |
| l-off1 | OFF-low | logs/raw/20261214-145139-hwp1r-l-off1-live-dock.jsonl | 안 NE\n | PASS |
| l-on1-nofan | ON-low-invalid | logs/raw/20261214-145400-hwp1r-l-on1-nofan-live-dock.jsonl | 안 중앙, 학생: 팬 자체가 안 돎\n | PASS |
| l-off2 | OFF-low | logs/raw/20261214-145602-hwp1r-l-off2-live-dock.jsonl | 안 중앙\n | PASS |

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
