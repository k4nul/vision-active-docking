# 실험: three-fan-vector-sweep

## 1. 사전등재 (실행 전)
세션: 2026-12-12-1512-three-fan-migration
- hypothesis: 후보 120도 배치에서 비음수 할당은 전체 방향을 표현하고 공통 포화는 방향을 보존함.
- baseline: continuous-allocation
- comparison: integer-duty-allocation
- matched_inputs: 0..359도 1도 간격, 목표 크기 20/50/85/120, 동일 방향 모델
- common_config: 후보 각도 0/120/240, 단위 풍력 계수, 선형 모델, 85% 한계; 물리 보정 없음
- metric: 재구성 각도 오차, 양자화 오차, 최대 Duty, OFF/불가능 사례
- acceptance: 부동소수점 각오차 <=1e-6도; 목표 크기 >=20의 비영점 정수 출력 각오차 <=3도; 모든 Duty 0..85; 방향 공백 설정 거부
- stop: 첫 위반에서 FAIL 및 해당 입력 보존; 실물 출력 금지
- stage: diagnostic
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| ci-diagnostic | integer-duty-allocation | logs/raw/three-fan-vector-sweep.csv | {"model": "candidate linear force, not physical", "logical_time": "one virtual tick per case; not elapsed seconds", "geometry": [{"direction_deg": 0.0, "force_coefficient": 1.0, "start_duty_percent": null, "hold_duty_percent": null, "calibration_curve": null}, {"direction_deg": 120.0, "force_coefficient": 1.0, "start_duty_percent": null, "hold_duty_percent": null, "calibration_curve": null}, {"direction_deg": 240.0, "force_coefficient": 1.0, "start_duty_percent": null, "hold_duty_percent": null, "calibration_curve": null}], "max_duty": 85, "angles_deg": [0, 359, 1], "magnitudes": [20, 50, 85, 120]} | PASS |

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
