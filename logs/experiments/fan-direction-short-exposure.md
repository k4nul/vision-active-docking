# 실험: fan-direction-short-exposure

## 1. 사전등재 (실행 전)
세션: 2026-12-13-1720-fan-direction-short-exposure
- hypothesis: 3 ms·게인 8 노출에서 단일 팬 50%를 켠 상태로 놓은 물체는 팬 OFF 기준보다 각 팬의 PUSH 방향으로 화면 변위가 생김(기대: 4팬 설정 문서의 N/S/E/W 축 부호, 이전 scout 기준 N +y, S -y, E -x, W +x).
- baseline: 같은 세션의 팬 OFF 낙하 1회(camera_check --seconds 25 --save 500 --defer-save --exposure-us 3000 --gain 8).
- comparison: pca_fan_sweep --channel N/S/E/W 각 1회, --levels 0 50 0 --seconds 4 --capture-camera --camera-exposure-us 3000 --camera-gain 8 --enable-output, 'Release the object now.' 뒤 놓기.
- matched_inputs: 같은 물체·캐노피·ID 1 마커, 같은 카메라 위치, 같은 높이 근처에서 학생이 놓음, 런당 1회 낙하, 런 사이 착지 물체 제거, 같은 노출·게인·해상도.
- common_config: config/hardware-rpi-pca9685-4fan.yaml(N0/S1/E2/W3, PWM 200 Hz, max 85%, timeout 300 ms, readback ON), 카메라 320×240 20 Hz, 25초, 500 PNG 후저장, 노출 3000 us·게인 8.
- metric: PNG 육안 놓기 프레임, 놓기 후 마커 중심 열(최소 3프레임), 놓기 프레임 대비 Δ와 ΔON−ΔOFF(px), 놓기~마지막 검출이 실제 50% 구간에 포함되는지, 대상 readback·비대상 0%·fault·watchdog·종료 OFF, check_log, 실제 노출.
- acceptance: scout n=1. 방향 후보: 놓기 후 3프레임 이상이 실제 50% 구간에 있고 ΔON−ΔOFF의 기대 축 성분이 기대 부호로 3 px 이상이며 직교 성분 절대값 이상. 런 유효: 로그 PASS, 대상 50% ±0.05%p, 비대상 0%, 종료 OFF. 결론 근거로 쓰지 않음.
- stop: 비대상 팬 회전, 이상 소음·진동·냄새, readback 이상, 카메라 오류 시 Ctrl+C 후 팬 플러그 분리, 다음 조건 진행 전 보고함.
- stage: scout
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
