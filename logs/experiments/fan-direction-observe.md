# 실험: fan-direction-observe

## 1. 사전등재 (실행 전)
세션: 2026-12-14-1022-fan-direction-observe
- hypothesis: 단일 팬 100%에서 각 팬은 낙하산을 일정한 한 방위로 밀며, 그 방위는 팬마다 다름.
- baseline: 팬 OFF 학생 육안 관찰(2026-12-14 오전 fan-direction-confirm r2–r7: W, N, 중앙, 중앙, 중앙, E–S 사이).
- comparison: pca_fan_sweep --config config/hardware-rpi-pca9685-4fan.yaml --channel N/S/E/W 각 3회, --levels 0 100 0 --seconds 4 --allow-full-duty --capture-camera --camera-exposure-us 3000 --camera-gain 8 --enable-output, 100% 구간 중 놓음.
- matched_inputs: 같은 물체·캐노피, 같은 카메라·팬 배치(학생 2026-12-14 조준), 카메라 위 근처 손으로 놓음(출발 위치 비고정, 학생 결정), 팬당 3회, 런 사이 착지 물체 제거.
- common_config: config/hardware-rpi-pca9685-4fan.yaml(N0/S1/E2/W3, PWM 200 Hz, timeout 300 ms, readback ON), 벤치 전용 max 100(--allow-full-duty, 단일 팬, 단계 4 s), 카메라 320x240 20 Hz 3 ms·게인 8.
- metric: 학생 육안 낙하 방위(8방위 또는 중앙), 대상 readback·비대상 0%·fault·watchdog·종료 OFF, check_log. 영상은 보존만 함.
- acceptance: diagnostic 팬당 n=3. 런 유효: 스윕 로그 PASS, 대상 100% ±0.05%p, 비대상 0%, watchdog·fault 없음, 종료 OFF, 100% 구간 중 놓음(학생 보고). 방향 결정: 유효 3회 중 2회 이상 같은 방위(중앙 제외). 미충족 팬은 방향 미정.
- stop: 비대상 팬 회전, 이상 소음·진동·냄새·연기, readback 이상 시 Ctrl+C 후 플러그 분리, 다음 팬 진행 전 보고함.
- stage: diagnostic
- replicates: 3

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| n1-sweep | N-100-student-invalid | logs/raw/20261214-103302-dirobs-N1-sweep.jsonl | pca_fan_sweep N 0/100/0 각 4 s, --allow-full-duty, 100% 단계 readback N 100%·나머지 0%, watchdog·fault 없음, close 전 채널 OFF. 학생 판정 무효.\n | PASS |
| n1-camera | N-100-student-invalid | logs/raw/20261214-103302-dirobs-N1-camera.jsonl | 연계 camera_check 3 ms·게인 8, 보존만 함. 학생 판정 무효.\n | PASS |
| n2-sweep | N-100-student-invalid | logs/raw/20261214-103403-dirobs-N2-sweep.jsonl | pca_fan_sweep N 0/100/0 각 4 s, --allow-full-duty, 100% 단계 readback N 100%·나머지 0%, watchdog·fault 없음, close 전 채널 OFF. 학생 판정 무효.\n | PASS |
| n2-camera | N-100-student-invalid | logs/raw/20261214-103403-dirobs-N2-camera.jsonl | 연계 camera_check 3 ms·게인 8, 보존만 함. 학생 판정 무효.\n | PASS |
| n3-sweep | N-100-direction-unrecorded | logs/raw/20261214-103654-dirobs-N3-sweep.jsonl | pca_fan_sweep N 0/100/0 각 4 s, --allow-full-duty, 100% 단계 readback N 100%·나머지 0%, watchdog·fault 없음, close 전 채널 OFF. 낙하 방위 미기록.\n | PASS |
| n3-camera | N-100-direction-unrecorded | logs/raw/20261214-103654-dirobs-N3-camera.jsonl | 연계 camera_check 3 ms·게인 8, 보존만 함. 낙하 방위 미기록.\n | PASS |
| n4-sweep | N-100-direction-unrecorded | logs/raw/20261214-103751-dirobs-N4-sweep.jsonl | pca_fan_sweep N 0/100/0 각 4 s, --allow-full-duty, 100% 단계 readback N 100%·나머지 0%, watchdog·fault 없음, close 전 채널 OFF. 낙하 방위 미기록.\n | PASS |
| n4-camera | N-100-direction-unrecorded | logs/raw/20261214-103751-dirobs-N4-camera.jsonl | 연계 camera_check 3 ms·게인 8, 보존만 함. 낙하 방위 미기록.\n | PASS |
| n5-sweep | N-100-direction-unrecorded | logs/raw/20261214-103955-dirobs-N5-sweep.jsonl | pca_fan_sweep N 0/100/0 각 4 s, --allow-full-duty, 100% 단계 readback N 100%·나머지 0%, watchdog·fault 없음, close 전 채널 OFF. 낙하 방위 미기록.\n | PASS |
| n5-camera | N-100-direction-unrecorded | logs/raw/20261214-103955-dirobs-N5-camera.jsonl | 연계 camera_check 3 ms·게인 8, 보존만 함. 낙하 방위 미기록.\n | PASS |
| s6-sweep | S-100-direction-unrecorded | logs/raw/20261214-104111-dirobs-S6-sweep.jsonl | pca_fan_sweep S 0/100/0 각 4 s, --allow-full-duty, 100% 단계 readback S 100%·나머지 0%, watchdog·fault 없음, close 전 채널 OFF. 낙하 방위 미기록.\n | PASS |
| s6-camera | S-100-direction-unrecorded | logs/raw/20261214-104111-dirobs-S6-camera.jsonl | 연계 camera_check 3 ms·게인 8, 보존만 함. 낙하 방위 미기록.\n | PASS |
| s7-sweep | S-100-direction-unrecorded | logs/raw/20261214-104228-dirobs-S7-sweep.jsonl | pca_fan_sweep S 0/100/0 각 4 s, --allow-full-duty, 100% 단계 readback S 100%·나머지 0%, watchdog·fault 없음, close 전 채널 OFF. 낙하 방위 미기록.\n | PASS |
| s7-camera | S-100-direction-unrecorded | logs/raw/20261214-104228-dirobs-S7-camera.jsonl | 연계 camera_check 3 ms·게인 8, 보존만 함. 낙하 방위 미기록.\n | PASS |
| s8-sweep | S-100-direction-unrecorded | logs/raw/20261214-104333-dirobs-S8-sweep.jsonl | pca_fan_sweep S 0/100/0 각 4 s, --allow-full-duty, 100% 단계 readback S 100%·나머지 0%, watchdog·fault 없음, close 전 채널 OFF. 낙하 방위 미기록.\n | PASS |
| s8-camera | S-100-direction-unrecorded | logs/raw/20261214-104333-dirobs-S8-camera.jsonl | 연계 camera_check 3 ms·게인 8, 보존만 함. 낙하 방위 미기록.\n | PASS |
| e9-sweep | E-100-direction-unrecorded | logs/raw/20261214-104504-dirobs-E9-sweep.jsonl | pca_fan_sweep E 0/100/0 각 4 s, --allow-full-duty, 100% 단계 readback E 100%·나머지 0%, watchdog·fault 없음, close 전 채널 OFF. 낙하 방위 미기록.\n | PASS |
| e9-camera | E-100-direction-unrecorded | logs/raw/20261214-104504-dirobs-E9-camera.jsonl | 연계 camera_check 3 ms·게인 8, 보존만 함. 낙하 방위 미기록.\n | PASS |
| e10-sweep | E-100-direction-unrecorded | logs/raw/20261214-104623-dirobs-E10-sweep.jsonl | pca_fan_sweep E 0/100/0 각 4 s, --allow-full-duty, 100% 단계 readback E 100%·나머지 0%, watchdog·fault 없음, close 전 채널 OFF. 낙하 방위 미기록.\n | PASS |
| e10-camera | E-100-direction-unrecorded | logs/raw/20261214-104623-dirobs-E10-camera.jsonl | 연계 camera_check 3 ms·게인 8, 보존만 함. 낙하 방위 미기록.\n | PASS |
| e11-sweep | E-100-direction-unrecorded | logs/raw/20261214-104726-dirobs-E11-sweep.jsonl | pca_fan_sweep E 0/100/0 각 4 s, --allow-full-duty, 100% 단계 readback E 100%·나머지 0%, watchdog·fault 없음, close 전 채널 OFF. 낙하 방위 미기록.\n | PASS |
| e11-camera | E-100-direction-unrecorded | logs/raw/20261214-104726-dirobs-E11-camera.jsonl | 연계 camera_check 3 ms·게인 8, 보존만 함. 낙하 방위 미기록.\n | PASS |
| w12-sweep | W-100-direction-unrecorded | logs/raw/20261214-104836-dirobs-W12-sweep.jsonl | pca_fan_sweep W 0/100/0 각 4 s, --allow-full-duty, 100% 단계 readback W 100%·나머지 0%, watchdog·fault 없음, close 전 채널 OFF. 낙하 방위 미기록.\n | PASS |
| w12-camera | W-100-direction-unrecorded | logs/raw/20261214-104836-dirobs-W12-camera.jsonl | 연계 camera_check 3 ms·게인 8, 보존만 함. 낙하 방위 미기록.\n | PASS |
| w13-sweep | W-100-direction-unrecorded | logs/raw/20261214-105009-dirobs-W13-sweep.jsonl | pca_fan_sweep W 0/100/0 각 4 s, --allow-full-duty, 100% 단계 readback W 100%·나머지 0%, watchdog·fault 없음, close 전 채널 OFF. 낙하 방위 미기록.\n | PASS |
| w13-camera | W-100-direction-unrecorded | logs/raw/20261214-105009-dirobs-W13-camera.jsonl | 연계 camera_check 3 ms·게인 8, 보존만 함. 낙하 방위 미기록.\n | PASS |
| w14-sweep | W-100-direction-unrecorded | logs/raw/20261214-105104-dirobs-W14-sweep.jsonl | pca_fan_sweep W 0/100/0 각 4 s, --allow-full-duty, 100% 단계 readback W 100%·나머지 0%, watchdog·fault 없음, close 전 채널 OFF. 낙하 방위 미기록.\n | PASS |
| w14-camera | W-100-direction-unrecorded | logs/raw/20261214-105104-dirobs-W14-camera.jsonl | 연계 camera_check 3 ms·게인 8, 보존만 함. 낙하 방위 미기록.\n | PASS |

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
