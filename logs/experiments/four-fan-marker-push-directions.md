# 실험: four-fan-marker-push-directions

## 1. 사전등재 (실행 전)
세션: 2026-12-13-1440-four-fan-marker-push-directions
- hypothesis: 촬영 후 PNG 저장으로 로그 무결성이 보존되고 ArUco ID 1의 중심으로 각 팬의 PUSH 방향을 구분할 수 있음.
- baseline: 팬 OFF 기준 낙하 1회, 카메라 고정. 기존 즉시 저장 진단은 손 분리 뒤 ID 1 7프레임이었으나 host 최대 90.83 ms로 VOID였음.
- comparison: 기준 통과 뒤 N/S/E/W 단독 각각 20%에서 같은 낙하, 학생이 팬을 0→20→0%로 구동. 팬 ON 비교 프레임 전체를 Pi monotonic의 실제 20% 정상 기록 구간에 포함함.
- matched_inputs: 물체·마커·캐노피·놓는 위치와 높이, 카메라 위치·시야·조명을 고정함. 각 카메라 run에서 같은 조건으로 처음 15초 전후에 놓고 영상으로 손 분리 시점을 확인함. 물체를 밀지 않고 놓음.
- common_config: config/hardware-rpi-pca9685-4fan.yaml 카메라 320×240 20 Hz, camera_check --seconds 25 --save 500 --startup-window 1 --defer-save, DICT_4X4_50 ID 1. 팬 N0/S1/E2/W3, 대상 20%, 비대상 0%, PWM/명령 실제 값 기록.
- metric: 영상에서 손과 물체 분리 뒤 첫 5개 연속 유효 ID 1 중심과 타임스탬프를 비교함. Δ=다섯째 중심−첫 중심, 차이=ΔON−ΔOFF. 호스트·센서 로그 무결성, 팬 출력 및 종료 OFF도 기록함.
- acceptance: 카메라 로그 무결성 PASS, 기준과 비교 모두 ID 1 연속 5프레임, 시작 위치 차이 축별 ≤10 px. 팬 비교는 예상 방향 N +y, S -y, E -x, W +x 성분 ≥3 px 및 직교 성분 절대값 이상. 대상 readback 오차 ≤0.05%p, 비대상 OFF, fault·watchdog 만료 없음, 종료 OFF. 각 조건 n=1 탐색.
- stop: 기준 무효, 마커 추적 불가, 방향 불일치·미확인, 비대상 팬 작동, 비정상 출력, 카메라 이동 또는 통제되지 않는 낙하의 첫 건에서 다음 조건 진행 전 중지함. 실제 팬은 현장 학생만 대화형 단일 스윕으로 실행함.
- stage: scout
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
