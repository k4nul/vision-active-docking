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
| n0-sweep | N-100-fan-power-off-invalid | logs/raw/20261213-175213-full-duty-n0-sweep.jsonl | pca_fan_sweep N 0/100/0 각 4 s, --allow-full-duty, 헤더 max 100, readback N 100.0%·나머지 0%, watchdog·fault 없음, close 전 채널 OFF. 학생 관찰: N 팬만 회전. 학생 보고: 팬 전원(플러그) OFF 상태에서 실행한 런으로 바람 없음. 연계 카메라가 종료되지 않아 'Camera capture did not finish' fault 기록. 측정 무효.\n | VOID |
| n0-camera | N-100-fan-power-off-invalid | logs/raw/20261213-175216-full-duty-n0-camera.jsonl | 연계 camera_check: 정상 요약·PNG 없음, 측정 무효(팬 전원 OFF 런).\n | VOID |
| n-sweep | N-100 | logs/raw/20261213-175256-full-duty-n-sweep.jsonl | pca_fan_sweep N 0/100/0 각 4 s, --allow-full-duty, 헤더 max 100, readback N 100.0%·나머지 0%, watchdog·fault 없음, close 전 채널 OFF. 학생 관찰: N 팬만 회전. 학생 관찰: 정중앙으로 낙하.\n | PASS |
| n-camera | N-100-marker-out-of-view | logs/raw/20261213-175259-full-duty-n-camera.jsonl | 연계 camera_check 3 ms·게인 8. 손 분리 약 106~108(육안), N 100% 구간 안. 마커가 들고 있는 동안 화면 아래 가장자리에 걸려 놓은 뒤 검출 없음, 정량 불가.\n | PASS |
| s-sweep | S-100 | logs/raw/20261213-175425-full-duty-s-sweep.jsonl | pca_fan_sweep S 0/100/0 각 4 s, --allow-full-duty, 헤더 max 100, readback S 100.0%·나머지 0%, watchdog·fault 없음, close 전 채널 OFF. 학생 관찰: S 팬만 회전. 학생 관찰: E 방향으로 낙하.\n | PASS |
| s-camera | S-100-marker-out-of-view | logs/raw/20261213-175428-full-duty-s-camera.jsonl | 연계 camera_check 3 ms·게인 8. 손 분리 약 105~108(육안), S 100% 구간 안. 마커가 화면 아래 가장자리에 걸려 놓은 뒤 검출 없음, 정량 불가.\n | PASS |
| e-sweep | E-100 | logs/raw/20261213-175521-full-duty-e-sweep.jsonl | pca_fan_sweep E 0/100/0 각 4 s, --allow-full-duty, 헤더 max 100, readback E 100.0%·나머지 0%, watchdog·fault 없음, close 전 채널 OFF. 학생 관찰: E 팬만 회전. 학생 관찰: 물체는 그대로 낙하하다가 낙하산만 W 방향으로 이동.\n | PASS |
| e-camera | E-100-marker-out-of-view | logs/raw/20261213-175524-full-duty-e-camera.jsonl | 연계 camera_check 3 ms·게인 8. 손 분리 약 105(육안), E 100% 구간 안. 마커 마지막 검출 105, 놓은 뒤 0프레임, 정량 불가.\n | PASS |
| w-sweep | W-100 | logs/raw/20261213-175615-full-duty-w-sweep.jsonl | pca_fan_sweep W 0/100/0 각 4 s, --allow-full-duty, 헤더 max 100, readback W 100.0%·나머지 0%, watchdog·fault 없음, close 전 채널 OFF. 학생 관찰: W 팬만 회전. 학생 관찰: N 방향으로 상자(낙하 영역) 밖까지 이동.\n | PASS |
| w-camera | W-100-marker-out-of-view | logs/raw/20261213-175618-full-duty-w-camera.jsonl | 연계 camera_check 3 ms·게인 8. 손 분리 약 112(육안), W 100% 구간 안. 마커 112 (164.2,220.0) → 113 (165.8,218.8)까지 1프레임, 정량 불가.\n | PASS |

## 3. 결과
N/S/E/W 단독 100%(벤치 전용, 단계 4 s) 각 1회. 모든 유효 스윕에서 대상 readback 100.0%, 비대상 0%, watchdog·fault 없음, 종료 전 채널 OFF, 스윕·카메라 로그 PASS. 학생이 매 런 대상 팬만 회전함을 확인함. N 첫 런은 학생 보고상 팬 전원 OFF 상태였고 카메라가 종료되지 않아 무효(fault 기록). 팬 OFF 기준 camera_check 런은 이번 세션에 없음.

| 팬 | 학생 현장 관찰 | 영상 정량 |
|---|---|---|
| N | 정중앙으로 낙하 | 마커 화면 아래 가장자리, 놓은 뒤 검출 0 |
| S | E 방향으로 낙하 | 마커 화면 아래 가장자리, 놓은 뒤 검출 0 |
| E | 물체는 그대로, 낙하산만 W 방향 | 놓은 뒤 검출 0 |
| W | N 방향으로 상자 밖까지 이동 | 놓은 뒤 1프레임 |

판정(scout n=1): 사전등재 방향 후보 기준(놓은 뒤 마커 3프레임)은 모든 런에서 미충족으로 정량 판정 불가. 학생 관찰상 100%에서는 팬에 따라 낙하 방향이 달라졌고(50%에서는 전 런 같은 방향), 바람 영향이 생긴 것으로 보임. 관찰된 방향은 팬 이름 방향의 반대(밀어내는 방향)와 일치하지 않음: S→E, E→W(낙하산만), W→N, N→변화 없음. 팬이 낙하 지점을 정면으로 향하지 않은 배치(학생 보고)와 관련될 수 있으나 미검증. 이번 런들은 손이 캐노피 가장자리를 잡아 상자가 화면 아래 가장자리에 매달린 상태로 시작해 놓은 뒤 바로 화면을 벗어났음.


## 4. 다음
실패/VOID를 삭제하지 않음.
