# 실험: four-fan-physical-push-directions

## 1. 사전등재 (실행 전)
세션: 2026-12-13-1410-four-fan-physical-push-directions
- hypothesis: 단일 팬 20%에서 팬 OFF 기준 낙하 대비 화면 좌표의 변위 차이가 후보 PUSH 방향과 일치함.
- baseline: 같은 물체, 높이, 시작 위치에서 전 채널 OFF 기준 낙하 1회, 카메라 live_dock actuator none.
- comparison: N/S/E/W 각 1회 단독 20%, 0→20→0%, 4초/단계, 20 Hz, --ask. 별도 터미널에서 live_dock --source picamera --actuator none --seconds 30으로 촬영/추적하고 학생이 20% 구간에 1회 낙하시킴.
- matched_inputs: 같은 카메라 고정 위치·시야·조명·배경, 같은 물체 및 캐노피, 발사 높이와 표시한 시작 위치, 동일 영상 설정, 물체를 밀지 않고 놓음. 각 촬영 시작 15프레임은 빈 화면. 화면 +x 오른쪽·+y 아래. 팬 ON 조건의 사용 프레임은 같은 Pi monotonic 시각에서 그 팬의 20% 적용 구간에 있어야 함.
- common_config: config/hardware-rpi-pca9685-4fan.yaml, 320×240, 목표 20 Hz, N0/S1/E2/W3, 설정 PWM 200 Hz, 최대 85%, timeout 300 ms, readback ON. 비전 actuator none. 실제 PWM과 카메라 로그 보존.
- metric: 같은 단일 track의 처음 5개 연속 유효 프레임(약 0.2초)에서 마지막-첫 좌표 (Δx,Δy)를 기록하고, 팬 ON 벡터에서 팬 OFF 벡터를 뺌. 최초 좌표 차이가 축별 10 px 이내인지도 확인함. 팬 듀티와 프레임 구간, 로그 무결성, 비대상 출력 및 종료 OFF 확인.
- acceptance: 기준/비교 모두 동일 단일 track의 5개 연속 위치 확보 및 비모호함. 차이 벡터의 예상 방향 성분이 3 px 이상이고 직교 성분 절대값 이상이면 방향 관찰 PASS. N +y, S -y, E -x, W +x. 반대 방향이면 불일치, 작은 변위/다른 축 우세/고정 조건 미충족은 미확인으로 보고함. 단일 팬 대상 오차 ≤0.05%p, 비대상 OFF, fault·watchdog 없음, 종료 OFF. n=1 방향 탐색, 성능 확증 아님.
- stop: 카메라 이동, 무효 기준·추적 불가, 예상 방향 미확인/불일치, 비대상 팬 회전, 이상 소음·진동, 읽기값 이상 또는 통제되지 않는 낙하에서 다음 런 전 중단함. 수동 차단 스위치를 현장 학생이 손 닿는 곳에 둠.
- stage: scout
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| baseline-141458 | 학생 지정 기준 제외 런 보존 | logs/raw/20261213-141458-physical-push-baseline-first.jsonl | IMX708 320×240, 목표 20 FPS, 4팬 설정, actuator none, 30초. 첫 실행은 학생이 시작 안내를 놓쳤다고 보고하여 기준에서 제외함.\n | PASS |
| baseline-141550 | 전 채널 OFF 기준 낙하 후보 | logs/raw/20261213-141550-physical-push-baseline-second.jsonl | IMX708 320×240, 목표 20 FPS, 4팬 설정, actuator none, 30초. 학생이 두 번째 실행을 기준 후보로 지정함. 추적 시작부터 복수 blob이 있으며 로그만으로 실제 낙하 구간의 동일 물체를 식별할 수 없음.\n | PASS |
| baseline-141906 | 전 채널 OFF 기준 낙하 재시도 | logs/raw/20261213-141906-physical-push-baseline-retry.jsonl | IMX708 320×240, 목표 20 FPS, 4팬 설정, actuator none, 30초. 학생이 약 10초 시점 낙하 보고함. 구동 코드·설정이 커밋과 같음을 후속 확인함.\n | PASS |
| baseline-142913 | 전 채널 OFF 기준 낙하 재시도 (20초 낙하) | logs/raw/20261213-142913-physical-push-baseline-retry.jsonl | IMX708 320×240, 20 Hz, 4팬 설정과 actuator none, 30초. 학생이 약 20초에 낙하했다고 보고함. 구동 코드와 설정은 커밋과 일치함을 사후 확인함.\n | PASS |
| baseline-143500 | 전 채널 OFF 기준 낙하 재시도, 14:35:00 | logs/raw/20261213-143500-physical-push-baseline-retry.jsonl | 4팬 설정 live_dock, IMX708 320×240 20 Hz, actuator none. 배경 학습 후 첫 356 기록 프레임에서 후보 0, 낙하 근처 복수 후보 및 ID 1 인식, ID 1 비모호 연속 최장 3프레임. PNG 저장 없음.\n | PASS |

## 3. 결과
기존 전경 물체 후보 중심 방식: 팬 OFF 기준 후보 5건을 보존함. 네 건 이상의 재시도에서도 실제 낙하 구간의 단일 비모호 추적 5프레임을 확정하지 못함. 마지막 live_dock에서 낙하 전 후보 0개인 구간 356프레임을 확보했으나 ID 1이 붙은 비모호 연속 검출은 최장 3프레임이었음. 이 방식의 방향 판정은 미확인, 팬 ON 비교는 미실행임.

원본 PNG 진단 1건에서 팔과 손의 진입을 영상으로 확인했고 ArUco ID 1은 177–190 총 14프레임 연속, 손이 물체와 분리된 뒤 184–190 총 7프레임 연속으로 검출함. 최대 host 간격 90.83 ms가 Harness 75 ms를 초과해 로그 무결성 VOID, sensor 최대 49.99 ms이며 방향 정량 기준으로 사용하지 않음. 원본 500장은 Pi 캡처 폴더에 보존함. 학생 동의에 따라 캡처 종료 후 저장 및 마커 중심 비교는 별도 작업 계획으로 진행함. 일부 학생 프롬프트는 대화 순서보다 늦게 기록했으며 원래 채팅 시각은 미확보임.


## 4. 다음
실패/VOID를 삭제하지 않음.
