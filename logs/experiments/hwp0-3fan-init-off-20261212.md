# 실험: hwp0-3fan-init-off-20261212

## 1. 사전등재 (실행 전)
세션: 2026-12-12-1524-hw-p0-three-fan
- hypothesis: 학생의 팬 전원 물리 차단 확인 후 기존 초기화 도구가 PCA9685 SLEEP을 해제하고 전체16채널 OFF로 설정함.
- baseline: 읽기 전용 snapshot을 기준 상태로 보존함.
- comparison: python3 -m tools.pca9685_check 실행 후 snapshot과 실제 단일 레지스터 조회를 비교함.
- matched_inputs: readonly와 동일 Pi/주소/검증 리비전 및 fan-map을 사용함. 학생이 외부5V 팬전원의 물리 차단을 먼저 확인함.
- common_config: max85%, timeout300ms, 목표200Hz, prescale30 후보, CH0–CH2만 향후 사용하고 CH3–CH15는 항상0임.
- metric: 전/후 MODE1/MODE2/PRE_SCALE, SLEEP 해제, 16채널 duty/full-off, INVRT=0 및 OUTDRV=1 설정, 내부25MHz 계산 주파수를 수집함. OE pin의 실제 level은 학생 측정으로 기록함.
- acceptance: SLEEP 해제, PRE_SCALE30, 모든16채널 OFF read-back이면 설정검사 PASS임. 실제200Hz 파형·핀전압·극성은 학생 측정까지 NOT VERIFIED로 표시함.
- stop: 팬 전원 차단 미확인 시 실행하지 않음. I2C 오류·읽기 불일치·비영점 출력·학생 이상관찰 첫건에서 중단함. 회전·냄새·합선·열·정지 실패 시 즉시 외부 팬 전원 차단함.
- stage: diagnostic
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
