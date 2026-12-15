# 실험: four-fan-synchronized-push

## 1. 사전등재 (실행 전)
세션: 2026-12-13-1514-four-fan-synchronized-push
- hypothesis: 카메라가 첫 유효 프레임을 확보한 뒤 시작한 단일 팬 스윕에서 20% 실제 구간 안의 낙하 마커 5프레임으로 후보 PUSH 방향을 확인할 수 있음.
- baseline: 팬 OFF 기준 20261213-144446 172–176프레임, ID 1 Δ=(-12.50,+31.25) px, 최초 (130.25,154.25), 카메라 로그 무결성 PASS.
- comparison: 동일 현장에서 --capture-camera를 사용하는 N 1회, 통과 후 S/E/W 각 1회. 각 0–20–0%, 4초/단계, 20 Hz. 첫 유효 카메라 프레임 확인 전에 팬 스윕을 시작하지 않으며 20% 처음 출력 뒤 터미널 안내를 표시함.
- matched_inputs: 동일 카메라 고정 위치와 조명, 물체·마커·캐노피, 물체를 놓는 위치·높이. 배경/추적 변동과 별개로 손 분리 직후 마커 위치를 사용함.
- common_config: 4팬 설정 N0/S1/E2/W3, IMX708 320×240 20 Hz, 25초 캡처, 최대 500 PNG를 촬영 후 저장, 시작 1초 별도 집계. Fan 20 Hz, PWM 설정 200 Hz, max 85%, timeout 300 ms, readback ON.
- metric: Pi monotonic 시각으로 연결된 카메라/스윕, 실제 20% 구간에 있는 손 분리 이후 연속 5개 ID 1 중심 위치, ΔON−ΔOFF, 시작점, 판정 축, host/sensor 간격 및 스윕 tick 종료 상태.
- acceptance: 5개 연속 프레임과 일치한 실제 20% 구간, 로그 무결성 PASS, 최초 위치 차이 축별 ≤10 px, N +y/S -y/E -x/W +x 성분 ≥3 px이면서 직교 절대값 이상. 대상 오차 ≤0.05%p, 비대상 0%, fault·watchdog 만료 없음 및 종료 OFF. n=1 탐색.
- stop: 카메라 준비 실패 또는 영상 오류, 추적 불가, 방향 미확인·반대, 비대상 회전, 이상 소음·진동, readback 이상에서 다음 조건 전에 중단함. 학생만 ENABLE 및 낙하를 직접 실행함.
- stage: scout
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| first-sweep-151955 | N 단독 동기 촬영 | logs/raw/20261213-151955-synchronized-push-first-sweep.jsonl | 첫 실행, N 20%·비대상 0%·종료 OFF, 도구 중단 또는 오류 플래그가 있어 VOID.\n | VOID |
| first-camera-151958 | N 단독 동기 촬영 | logs/raw/20261213-151958-synchronized-push-first-camera.jsonl | 첫 실행 연계 카메라, 정상 카메라 요약 없음으로 VOID.\n | VOID |
| second-sweep-152200 | N 단독 동기 촬영 | logs/raw/20261213-152200-synchronized-push-second-sweep.jsonl | 두 번째 실행 N 20%, 비대상 0%, 종료 OFF. 첫 카메라 프레임 후 4.078–8.040초의 20% 명령 구간.\n | PASS |
| second-camera-152203 | N 단독 동기 촬영 | logs/raw/20261213-152203-synchronized-push-second-camera.jsonl | 두 번째 실행 연계, 카메라 로그 PASS. 저장 영상의 초반 3–10초에서 ID 1 검출 없음.\n | PASS |
| third-sweep-152331 | N 단독 동기 촬영 | logs/raw/20261213-152331-synchronized-push-third-sweep.jsonl | 세 번째 실행 N 20%, 비대상 0%, 종료 OFF. 첫 카메라 프레임 후 4.092–8.054초의 20% 명령 구간.\n | PASS |
| third-camera-152334 | N 단독 동기 촬영 | logs/raw/20261213-152334-synchronized-push-third-camera.jsonl | 세 번째 실행 연계, 카메라 로그 PASS. 20% 구간에서 ID 1 검출 108–110 및 114–116, 각각 연속 3프레임. 영상에서 손·팔과 자세 변화 및 마커 흐림을 확인함. 기준 5프레임 미충족.\n | PASS |
| posture-off-153224 | 팬 OFF 마커 자세 진단 | logs/raw/20261213-153224-synchronized-push-posture-off.jsonl | 팬 OFF 자세 진단, IMX708 320×240 20 Hz, --defer-save, 500 PNG. host 최대 간격 54.16 ms. 손이 떨어진 뒤 ID 1 연속 최대 3개(192–194). 프레임 191에서 코드 육안 확인 가능했으나 자동 ID 검출 없음. 5개 자동 마커 조건 미충족.\n | PASS |
| posture-off-153511 | 팬 OFF 마커 자세 재시도 | logs/raw/20261213-153511-synchronized-push-posture-off-retry.jsonl | 팬 OFF 자세 재시도. IMX708 320×240 20 Hz, --defer-save, 500 PNG. host 최대 55.82 ms, 로그 PASS. ID 1 연속 20개(170–189) 중 대부분 학생이 캐노피를 잡고 있음. 손 분리 뒤에는 검출이 끊기고, 189의 자동 위치 (259.5,139.75)가 원본에서 보이는 물체의 마커와 다른 위치임. 물리적 마커의 손 분리 후 5개 연속 자동 좌표 기준 미충족.\n | PASS |

## 3. 결과
동기 촬영 도구에서 카메라 첫 유효 프레임 뒤 단일 팬 스윕이 시작됨을 로그로 확인함. N 20% 3회 중 첫 런은 중단으로 VOID, 나머지 두 스윕과 카메라 로그는 모두 무결성 PASS임. N 대상 20.00%, 비대상 0%, 종료 전 채널 OFF임. 마지막 정상 런에서 동일 20% 구간에 ID 1이 검출됐으나 연속 3개로 5개 기준 미충족, 팬 방향 미판정임. 팬 OFF 자세 진단 두 번도 로그 PASS였으나 손을 뗀 뒤 실제 마커의 유효 연속 5개 확인에는 실패함. 원본 PNG는 Pi에 보존함.


## 4. 다음
실패/VOID를 삭제하지 않음.
