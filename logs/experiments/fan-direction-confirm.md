# 실험: fan-direction-confirm

## 1. 사전등재 (실행 전)
세션: 2026-12-14-0912-fan-direction-confirm
- hypothesis: 팬 조준 후 단일 팬 100%에서 N/S/E/W 각 팬은 팬 OFF 대비 놓은 직후 마커를 화면에서 서로 다른 일정한 방향으로 이동시킴.
- baseline: 같은 세션의 팬 OFF 낙하 3회(camera_check --config config/hardware-rpi-pca9685-4fan.yaml --seconds 25 --save 500 --defer-save --exposure-us 3000 --gain 8).
- comparison: pca_fan_sweep --config config/hardware-rpi-pca9685-4fan.yaml --channel N/S/E/W 각 3회, --levels 0 100 0 --seconds 4 --allow-full-duty --capture-camera --camera-exposure-us 3000 --camera-gain 8 --enable-output. 100% 구간 중에 놓음.
- matched_inputs: 같은 물체·캐노피·ID 1 마커, 같은 카메라 위치, 학생이 2026-12-14 조준한 같은 팬 배치, 출발 위치 확인 3회차와 같은 손 위치·높이(마커 한 변 약 43 px, 중심 약 (150,202)), 조건당 3회 낙하, 런 사이 착지 물체 제거, 같은 노출 3 ms·게인 8.
- common_config: config/hardware-rpi-pca9685-4fan.yaml(N0/S1/E2/W3, PWM 200 Hz, timeout 300 ms, readback ON), 벤치 전용 max 100(--allow-full-duty, 단일 팬, 단계 4 s), 카메라 320x240 20 Hz, 25초 500 PNG 후저장.
- metric: PNG 육안 놓기 프레임, 놓은 뒤 마커 중심 3프레임 변위 Δ(px), ΔON−mean(ΔOFF), 조건별 mean ± sd, 놓기가 100% 구간 안인지, 학생 현장 관찰(낙하 방향), 대상 readback·비대상 0%·fault·watchdog·종료 OFF, check_log.
- acceptance: confirm 조건당 n=3. 런 유효: 로그 PASS, 대상 readback 100% ±0.05%p, 비대상 0%, watchdog·fault 없음, 종료 전 채널 OFF, 놓은 뒤 마커 3프레임 이상 검출, 놓기가 100% 구간 안(팬 조건). 방향 확정: 유효 3런 모두에서 ΔON−mean(ΔOFF)의 같은 주축 성분 부호가 같고, 주축 평균 절대값 3 px 이상이며 직교 성분 평균 절대값 이상. 미충족 팬은 방향 미확정으로 보고함.
- stop: 비대상 팬 회전, 이상 소음·진동·냄새·연기, readback 이상 시 Ctrl+C 후 플러그 분리. 같은 조건에서 무효 런 2회 연속이면 그 조건을 멈추고 보고함.
- stage: confirm
- replicates: 3

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| r1-off | OFF-interrupted-invalid | logs/raw/20261214-093007-dirconfirm-r1-off.jsonl | 팬 OFF camera_check 25 s(--announce-ready 없음). 98프레임 저장 후 요약 없이 중단, 학생 관찰 없음. 측정 무효.\n | VOID |
| r2-off | OFF-release-before-capture-invalid | logs/raw/20261214-093046-dirconfirm-r2-off.jsonl | 팬 OFF camera_check 25 s 3 ms·게인 8, 500 PNG. 학생 보고: 명령 실행 약 2 s 뒤 놓음, W쪽 낙하. 카메라 첫 프레임은 실행 후 약 3.3–3.4 s(에이전트 실측 2회)라 낙하가 촬영 전에 끝남. 25 s 내내 천장만 보임, 마커 검출 0. 측정 무효.\n | PASS |
| r3-off | OFF-release-before-capture-invalid | logs/raw/20261214-093145-dirconfirm-r3-off.jsonl | 팬 OFF camera_check 25 s 3 ms·게인 8, 500 PNG. 학생 보고: N쪽 낙하. 25 s 내내 천장만 보임, 마커 검출 0. 측정 무효(촬영 전 낙하).\n | PASS |
| r4-off | OFF-release-before-capture-invalid | logs/raw/20261214-093242-dirconfirm-r4-off.jsonl | 팬 OFF camera_check 25 s 3 ms·게인 8, 500 PNG. 학생 보고: 중앙 낙하. 프레임 21–50에 손·팔과 캐노피 일부만 보임, 마커 검출 0. 측정 무효.\n | PASS |
| r5-off | OFF-side-hold | logs/raw/20261214-094516-dirconfirm-r5-off.jsonl | 팬 OFF camera_check 25 s 3 ms·게인 8 --announce-ready, 500 PNG. 한 손으로 상자 옆을 잡음. 육안 놓기 프레임 122, 놓기 전 마커 (193,196) 한 변 약 28 px, 놓은 뒤 8프레임 검출, 3프레임 변위 (−14.4,−24.0) px. 학생 보고: 중앙. 다른 두 런과 드는 방법이 달라 기준에서 제외 권고.\n | PASS |
| r6-off | OFF-marker-left-frame-invalid | logs/raw/20261214-094702-dirconfirm-r6-off.jsonl | 팬 OFF camera_check 25 s 3 ms·게인 8 --announce-ready, 500 PNG. 두 손으로 캐노피·상자를 잡음. 육안 놓기 약 100–101, 놓기 전 마커 (153,211), 놓은 뒤 0–1프레임 검출(아래 가장자리 이탈). 학생 보고: 중앙. 측정 무효.\n | PASS |
| r7-off | OFF-marker-left-frame-invalid | logs/raw/20261214-094758-dirconfirm-r7-off.jsonl | 팬 OFF camera_check 25 s 3 ms·게인 8 --announce-ready, 500 PNG. 두 손으로 캐노피·상자를 잡음. 육안 놓기 약 91–92, 놓기 전 마커 (147,209), 놓은 뒤 0–1프레임 검출. 학생 보고: E와 S 사이. 측정 무효.\n | PASS |

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
