# 실험: fan-full-duty-direction

## 1. 사전등재 (실행 전)
세션: 2026-12-13-1746-fan-full-duty-direction
- hypothesis: 단일 팬 100%에서는 놓은 물체의 낙하 방향이 팬마다 달라지며, 팬 OFF 기준 대비 각 팬의 축 방향 변위가 50%(1720)보다 커짐.
- baseline: 같은 세션의 팬 OFF 낙하 1회(camera_check --seconds 25 --save 500 --defer-save --exposure-us 3000 --gain 8). 참고: 1720의 50% 결과와 학생 관찰(전 런 같은 방향).
- comparison: pca_fan_sweep --channel N/S/E/W 각 1회, --levels 0 100 0 --seconds 4 --allow-full-duty --capture-camera --camera-exposure-us 3000 --camera-gain 8 --enable-output.
- matched_inputs: 같은 물체·캐노피·ID 1 마커, 같은 카메라 위치, 학생이 조준한 같은 팬 배치, 같은 높이 근처에서 놓음, 런당 1회 낙하, 런 사이 착지 물체 제거, 같은 노출·게인.
- common_config: config/hardware-rpi-pca9685-4fan.yaml(N0/S1/E2/W3, PWM 200 Hz, timeout 300 ms, readback ON), 벤치 전용 max 100(--allow-full-duty, 단일 팬, 단계 4 s), 카메라 320×240 20 Hz, 25초 500 PNG 후저장.
- metric: PNG 육안 놓기 프레임, 놓기 후 마커 중심 3프레임 Δ와 ΔON−ΔOFF(px), 놓기 시점의 100% 구간 포함 여부, 학생 현장 관찰(낙하 방향), 대상 readback·비대상 0%·fault·watchdog·종료 OFF, check_log.
- acceptance: scout n=1. 런 유효: 로그 PASS, 대상 100% ±0.05%p, 비대상 0%, 종료 OFF, 놓기 후 마커 3프레임 이상. 방향 후보: ΔON−ΔOFF 한 축 성분이 3 px 이상이며 직교 성분 절대값 이상. 팬마다 서로 다른 축·부호가 나오는지와 학생 관찰을 함께 보고함. 결론 근거로 쓰지 않음.
- stop: 비대상 팬 회전, 이상 소음·진동·냄새·연기, readback 이상 시 Ctrl+C 후 플러그 분리, 다음 조건 진행 전 보고함.
- stage: scout
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
