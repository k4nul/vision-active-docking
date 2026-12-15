# 실험: four-fan-drop-marker-frames

## 1. 사전등재 (실행 전)
세션: 2026-12-13-1410-four-fan-physical-push-directions
- hypothesis: 원본에서 ArUco ID 1의 코너와 중심을 독립적으로 추적하면 낙하 물체를 주변 물체 후보와 구분할 수 있음.
- baseline: 앞선 20초 근처 팬 OFF live_dock에서 ID 1은 검출됐으나 비모호한 연속 단일 후보는 4프레임이었음.
- comparison: 팬 OFF로 camera_check 25초, 최대 500 PNG 저장, 실행 시작 약 15초 뒤 같은 표시 위치에서 물체를 1회 놓음. 저장 후 낙하 전후 영상을 보고 ArUco ID 1 중심의 연속 위치를 계산함.
- matched_inputs: 4팬 설정의 카메라 320×240, 목표 20 Hz, 같은 고정 카메라·물체·높이·시작 위치. 팬 전원 OFF, 낙하 시각 학생 보고. 최초 1초는 별도 보고함.
- common_config: config/hardware-rpi-pca9685-4fan.yaml, camera_check --seconds 25 --save 500 --startup-window 1, DICT_4X4_50 ID 1. 현장 학생이 캡처 실행 및 낙하시킴.
- metric: 저장 PNG 개수, 낙하 전·중 ID 1 검출 수, 서로 연속된 ID 1 코너/중심 좌표 수, 사람이 잡히는 위치와 마커가 보이는지 영상 대조.
- acceptance: 낙하 시점에 ID 1이 연속 5프레임 이상에서 같은 물체로 영상 대조 가능하면 마커 기반 추적 후보로 기록함. 그보다 적거나 가린 경우 미확인으로 보고함. 기존 방향 판정 방식은 별도 승인 여부를 검토함.
- stop: 카메라 이동·캡처 오류·팬 움직임 또는 통제되지 않는 낙하에서 중단함. 팬 ON 비교는 이 진단에서 실행하지 않음.
- stage: diagnostic
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| diagnostic-143732 | 팬 OFF 원본 저장 마커 가시성 진단 | logs/raw/20261213-143732-drop-marker-frames.jsonl | 팬 전원 OFF, 현장 학생이 노트북 촬영 UI에서 실행 및 낙하시킴. IMX708 320×240 20 Hz, camera_check 25초 저장 최대 500 PNG, 시작 1초 별도 집계. PNG 500장 중 ID 1 단독 검출 14개 연속, 프레임 177–190. 육안으로 184에서 손과 물체 분리 후 ID 1 검출을 확인함. host 최대 간격 90.83 ms로 VOID, sensor 최대 49.99 ms. 원본 PNG는 Pi에 보존함.\n | VOID |

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
