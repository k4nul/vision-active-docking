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

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
