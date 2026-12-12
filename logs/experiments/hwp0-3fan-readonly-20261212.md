# 실험: hwp0-3fan-readonly-20261212

## 1. 사전등재 (실행 전)
세션: 2026-12-12-1524-hw-p0-three-fan
- hypothesis: 연결된 PCA9685가 bus 1의 구성 주소에서 응답하고 CH0–CH15를 출력 변경 없이 읽을 수 있음.
- baseline: 등록 직후의 원래 MODE1/MODE2/PRE_SCALE 및 16채널 레지스터를 읽기 전 상태로 취급함.
- comparison: 수정된 기존 pca9685_check --read-only의 16채널 snapshot 및 실물 레지스터의 단일 주소 읽기를 비교함.
- matched_inputs: 같은 Pi, 같은 I2C 버스와 주소, 동일 검증 리비전, 학생이 제시한 CH0=F1/CH1=F2/CH2=F3 배선을 사용함.
- common_config: F1=0 F2=1 F3=2, CH3–CH15 미사용, max=85%, timeout=300ms, 목표 PWM=200Hz, OE GPIO는 현재 YAML 값임. 읽기 단계에서 출력 설정을 변경하지 않음.
- metric: 주소 ACK, MODE1/MODE2/PRE_SCALE, SLEEP, INVRT, 각 채널 duty와 full-off 비트, YAML 실제 로딩과 매핑·미사용 목록, OE 소프트웨어 설정을 기록함. 레지스터 기반 주파수는 내부25MHz 가정의 계산값이며 파형 측정과 구분함.
- acceptance: 주소 ACK 및 16채널 레지스터 읽기가 성공하고 3팬 설정이 기대값과 일치하면 해당 항목만 PASS임. PWM 미구동, OE 실결선/전압 미확인 및 물리 회전은 NOT VERIFIED임. 레지스터가 비영점 출력이면 첫 이상으로 중단함.
- stop: I2C 통신 오류, 설정 불일치, 예상 외 비영점 출력, 학생의 이상 관찰 시 중단함. 예상 외 회전·열·냄새·합선·정지 실패는 학생이 즉시 외부 팬 전원을 차단함.
- stage: diagnostic
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| readonly-01 | read-only | logs/raw/hwp0-20261212-readonly-device.jsonl | {\n  "source_revision": "c51871ff43126fb8de7e10de9499cc01da8d1ba9",\n  "device_time": "2026-11-11T05:32:51+09:00",\n  "loaded_configuration": {\n    "bus": 1,\n    "address": 64,\n    "pwm_frequency_hz": 200.0,\n    "channel_map": {\n      "F1": 0,\n      "F2": 1,\n      "F3": 2\n    },\n    "max_duty": 85,\n    "command_timeout_s": 0.3,\n    "verify_readback": true,\n    "oe_gpio": null\n  },\n  "output_registers_changed": false,\n  "oe_physical_level": "NOT VERIFIED",\n  "physical_pwm_waveform": "NOT VERIFIED"\n}\n | VOID |

## 3. 결과
# 읽기 전용 진단 결과

| 항목 | 판정 | 근거 |
| --- | --- | --- |
| I2C 및 채널 상태 조회 | PASS | 0x40 ACK, MODE1=0x11, MODE2=0x04, PRE_SCALE=30 및 16채널 FULL-OFF를 단발성으로 읽음. |
| 주기 로그 무결성 | VOID | frame/tick와 성공 summary가 없는 이벤트 로그임. |
| 파형·OE·전압·회전 | NOT VERIFIED | 이 진단의 측정 근거가 없음. |

n=1의 진단으로 취급함. 평균±표준편차와 성능 차이를 산출하지 않음. 원본 로그와 단일 레지스터 읽기를 대조한 범위에서만 상태를 보고함. 준비·초기화·구동 이력을 하나의 물리적 안전성 PASS로 확대하지 않음.


## 4. 다음
실패/VOID를 삭제하지 않음.
