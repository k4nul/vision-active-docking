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
| baseline-144446 | 팬 전원 OFF 기준 낙하 | logs/raw/20261213-144446-marker-push-baseline-off.jsonl | 팬 전원 OFF, IMX708 320×240 20 Hz, 학생 현장 낙하. 저장 지연 없음(--defer-save), 500 PNG. 손 분리 육안 확인. ID 1 채택 프레임 172–176, 시작 (130.25, 154.25) 끝 (117.75, 185.50) px, Δ (-12.50, 31.25) px.\n | PASS |
| n-camera-144814 | N 비교 후보 카메라, 팬 기록 미확보 | logs/raw/20261213-144814-marker-push-n-candidate.jsonl | N 조건 후보 촬영, IMX708 320×240 20 Hz, --defer-save, 500 PNG, ID 1 연속 174–178. 첫 검출 중심 (78.25,194.25) px로 기준의 분석 시작 (130.25,154.25) px에서 (-52,+40) px 차. 해당 시각의 새 pca_fan_sweep 로그를 찾지 못해 팬 20%% 적용 확인 불가. 카메라 무결성 PASS이나 방향 비교에서 제외함.\n | PASS |
| n-camera-145504 | N 20% 단독 후보 카메라, 동기화 기준 미충족 | logs/raw/20261213-145504-marker-push-n-camera.jsonl | 카메라 320×240 20 Hz, --defer-save, 500 PNG. host 최대 간격 54.43 ms, 로그 PASS. ID 1 첫 기록 9337.85597, 연결된 N 마지막 20% tick 9337.66842 이후 약 0.19초. 연속 ID 1 최장 2프레임. 방향 비교 제외.\n | PASS |
| n-sweep-145309 | N 단독 20% 스윕 | logs/raw/20261213-145309-marker-push-n-sweep.jsonl | N20% 읽기값 20.00%, 비대상 0%, 240 tick, 설정 PWM 200 Hz 실제 196.89 Hz, Watchdog 만료 및 fault 없음, 종료 시 전 채널 OFF. 학생이 N 회전 확인. N 20% tick 구간 9333.70922–9337.66842 monotonic s.\n | PASS |
| n-camera-150201 | N 조건 후보, 첫 0% 대기 | logs/raw/20261213-150201-marker-push-n-camera-candidate.jsonl | 카메라 320×240 20 Hz, --defer-save. 로그 PASS. N 스윕은 촬영 완료 뒤에도 첫 0% observation 대기(스텝 및 20% 기록 없음)로 확인되어 팬 ON 방향 판정에서 제외함.\n | PASS |
| n-camera-150501 | N 후보 촬영, 팬 20% 시작 전 종료 | logs/raw/20261213-150501-marker-push-n-camera-candidate.jsonl | N 조건 후보 카메라, host 간격 최대 55.52 ms, 500 PNG, 로그 PASS. 카메라 마지막 프레임 monotonic 9950.589 s 부근이며 첫 0% observation 기록 시각 9951.1051 s가 더 늦음. 따라서 N 20% 시작 전에 촬영이 끝났고 방향 비교에 사용할 수 없음.\n | PASS |
| n-sweep-prev-150519 | N 비교 시도, 카메라와 팬 구간 불일치 | logs/raw/20261213-150519-marker-push-n-sweep-prev.jsonl | N 20% 9951.13901–9955.09967 monotonic s, 이후 0%, 종료 OFF. 앞선 카메라 촬영 종료 9950.58972보다 늦어 비교 미성립.\n | PASS |
| n-camera-151012 | N 비교 시도, 카메라와 팬 구간 불일치 | logs/raw/20261213-151012-marker-push-n-camera.jsonl | IMX708 320×240 20 Hz, --defer-save, 500 PNG. 카메라 로그 PASS. 마지막 카메라 프레임 t=10261.42752, 이어진 N 20% 시작 t=10262.18429보다 0.76초 빠름. 중첩 없음.\n | PASS |
| n-sweep-151038 | N 비교 시도, 카메라와 팬 구간 불일치 | logs/raw/20261213-151038-marker-push-n-sweep.jsonl | 현장 학생 N 0/20/0%, 각 4초, 20 Hz. 대상 20.00%, 비대상 0%, 로그 PASS, 종료 OFF. N 20% t=10262.18429–10266.14492. 카메라 촬영 구간과 중첩 없음.\n | PASS |

## 3. 결과
팬 OFF 기준 낙하를 확보함. IMX708 320×240 20 Hz, --defer-save, 500 PNG. 로그 무결성 PASS, host 최대 간격 55.13 ms. 손 분리 뒤 ID 1 연속 6개 중 프레임 172–176을 기준으로 사용함. 최초 (130.25,154.25), 마지막 (117.75,185.50), Δ=(-12.50,+31.25) px임.
N 팬 대비 시도 중 실물 스윕은 각 완료 런에서 20.00%, 비대상 0%, 종료 전 채널 OFF와 무결성 PASS를 확인함. 비교 후보마다 20% 구간 미포함, 연속 유효 마커 수 미달 또는 최초 좌표 차이 초과로 방향은 미판정임. 최근 시도에서 카메라 종료가 N 20% 시작보다 0.76초 앞섰음. 학생이 카메라 준비 확인 후 팬 시퀀스를 시작하는 별도 도구 계획에 동의함.


## 4. 다음
실패/VOID를 삭제하지 않음.
