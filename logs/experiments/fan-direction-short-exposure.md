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
| off-1 | fan-off-invalid-no-drop | logs/raw/20261213-172627-fan-direction-off-1.jsonl | camera_check --seconds 25 --save 500 --defer-save --exposure-us 3000 --gain 8, 실측 20.1 Hz, 실제 노출 2983~2992 us. 팬 출력 없음. 측정 무효: 1프레임에 캐노피가 화면 가장자리로 빠지는 중이며 이후 빈 화면, 녹화 시작 전에 낙하한 것으로 보임(PNG 육안). 마커 검출 0.\n | PASS |
| n-sweep-1 | N-50 | logs/raw/20261213-172846-fan-direction-n-sweep-1.jsonl | pca_fan_sweep N 0/50/0 각 4 s, 실제 readback N 50.0%·S/E/W 0%, 50% 구간 host 18557.644~18561.604 s(카메라 프레임 약 84~164), release_cue 18557.668 s, watchdog·fault 없음, close 전 채널 OFF. 학생 관찰: N 팬 회전.\n | PASS |
| n-camera-1 | N-50-marker-out-of-view | logs/raw/20261213-172849-fan-direction-n-camera-1.jsonl | pca_fan_sweep 연계 camera_check --exposure-us 3000 --gain 8, 실측 약 20 Hz, 실제 노출 2983~2992 us. 손 분리 약 101~102(육안), 팬 50% 구간 안. 마커가 놓기 전후 내내 화면 아래 가장자리에 걸려 검출 0으로 방향 정량 불가. 육안상 캐노피는 106~114에서 화면 왼쪽 위로 이동해 이탈.\n | PASS |
| off-2 | fan-off | logs/raw/20261213-173250-fan-direction-off-2.jsonl | camera_check --seconds 25 --save 500 --defer-save --exposure-us 3000 --gain 8, 실측 약 20 Hz, 팬 출력 없음. 마커 1~89 연속 검출. 손 분리 86(85 접촉, 육안 ±1). 마커 중심 86 (103.0,204.5) → 89 (79.0,204.2), 3프레임 Δ=(-24.0,-0.3) px. 89 이후 상자가 화면 왼쪽 아래로 이탈.\n | PASS |
| n-sweep-2 | N-50 | logs/raw/20261213-173358-fan-direction-n-sweep-2.jsonl | pca_fan_sweep N 0/50/0 각 4 s, readback N 50.0%·S/E/W 0%, 50% 구간 host 18870.114~18874.072 s(카메라 프레임 약 82~162), release_cue 18870.137 s, watchdog·fault 없음, close 전 채널 OFF.\n | PASS |
| n-camera-2 | N-50 | logs/raw/20261213-173401-fan-direction-n-camera-2.jsonl | pca_fan_sweep 연계 camera_check --exposure-us 3000 --gain 8, 실측 약 20 Hz. 마커 1~127 연속 검출. 손 분리 124(123 접촉, 육안 ±1), N 50% 구간 안. 마커 중심 124 (116.0,194.2) → 127 (83.2,162.5), 3프레임 Δ=(-32.8,-31.7) px.\n | PASS |
| s-sweep-1 | S-50 | logs/raw/20261213-173707-fan-direction-s-sweep-1.jsonl | pca_fan_sweep S 0/50/0 각 4 s, readback S 50.0%·나머지 0%, watchdog·fault 없음, close 전 채널 OFF, 카메라 프레임 약 82~162가 50% 구간. 학생 관찰: S 팬만 회전.\n | PASS |
| s-camera-1 | S-50 | logs/raw/20261213-173710-fan-direction-s-camera-1.jsonl | 연계 camera_check 3 ms·게인 8, 실제 노출 2983~2992 us. 손 분리 103(102 접촉, 육안 ±1), S 50% 구간 안. 마커 103 (159.8,216.0) → 106 (157.2,197.0), 3프레임 Δ=(-2.6,-19.0) px. 110까지 검출.\n | PASS |
| e-sweep-1 | E-50 | logs/raw/20261213-173808-fan-direction-e-sweep-1.jsonl | pca_fan_sweep E 0/50/0 각 4 s, readback E 50.0%·나머지 0%, watchdog·fault 없음, close 전 채널 OFF, 카메라 프레임 약 82~162가 50% 구간. 학생 관찰: E 팬만 회전.\n | PASS |
| e-camera-1 | E-50-marker-out-of-view | logs/raw/20261213-173811-fan-direction-e-camera-1.jsonl | 연계 camera_check 3 ms·게인 8, 실제 노출 2983~2992 us. 마커가 88 이후 화면 아래 가장자리에 걸려 놓기(약 97, 육안) 전후 검출 없음, 방향 정량 불가. 육안상 캐노피는 놓은 뒤 화면 왼쪽으로 이탈.\n | PASS |
| w-sweep-1 | W-50 | logs/raw/20261213-173911-fan-direction-w-sweep-1.jsonl | pca_fan_sweep W 0/50/0 각 4 s, readback W 50.0%·나머지 0%, watchdog·fault 없음, close 전 채널 OFF, 카메라 프레임 약 82~162가 50% 구간. 학생 관찰: W 팬만 회전.\n | PASS |
| w-camera-1 | W-50 | logs/raw/20261213-173914-fan-direction-w-camera-1.jsonl | 연계 camera_check 3 ms·게인 8, 실제 노출 2983~2992 us. 손 분리 102(101 접촉, 육안 ±1), W 50% 구간 안. 마커 102 (147.0,189.5) → 105 (174.2,200.2), 3프레임 Δ=(27.2,10.7) px. 105까지 검출.\n | PASS |

## 3. 결과
팬 OFF 기준 off-2와 N/S/E/W 각 1회(50%, 3 ms·게인 8). off-1·n-1은 무효(녹화 전 낙하, 마커 화면 밖). 모든 스윕 로그·카메라 로그 PASS, 대상 50.0%·비대상 0%, watchdog·fault 없음, 종료 OFF, 학생이 대상 팬만 회전함을 확인함. 놓기 프레임은 PNG 육안(±1).

| 조건 | 놓기 프레임 | 놓기 후 3프레임 Δ (px) | ΔON−ΔOFF (px) | 기대(사전등재) | 판정 |
|---|---|---|---|---|---|
| OFF (off-2) | 86 | (-24.0, -0.3) | - | - | 기준 |
| N | 124 | (-32.8, -31.7) | (-8.8, -31.4) | +y | 축은 y, 부호 반대 |
| S | 103 | (-2.6, -19.0) | (+21.4, -18.7) | -y | 직교 성분이 더 커서 후보 아님 |
| E | 약 97 | 마커 화면 밖 | - | -x | 정량 불가 |
| W | 102 | (+27.2, +10.7) | (+51.2, +11.0) | +x | 기대 방향 후보 |

판정(scout, n=1): W만 기대 방향 후보, N은 y축이지만 기대와 반대, S는 축 불분명, E 미측정. 방향 매핑은 확정하지 않음. 한계: OFF 기준이 1회이며 자체 x 이동 -24 px로 크고, 놓기 프레임 ±1에 따라 Δ가 크게 변함(N 123 기준 시 차이 약 (-20,-13)). 놓기 후 추적이 3~7프레임으로 짧음. 사전 기대 부호는 이전 계획의 가정이었음. 확증은 OFF 포함 조건별 n≥3과 마커 중앙 배치가 필요함.


## 4. 다음
실패/VOID를 삭제하지 않음.
