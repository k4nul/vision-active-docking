# 실험: fan1-full-duty-1s-20261212

## 1. 사전등재 (실행 전)
세션: 2026-12-12-1725-fan1-full-duty
- hypothesis: 승인된시험용상한100%에서F1만1초간명령하고나머지15채널OFF와종료후전체OFF를읽을수있음.
- baseline: 시작전16채널OFF를읽고비영점이면시험을중단함. 일반설정최대85%와이번시험설정100%를구별해로그에남김.
- comparison: F1100%/F2=F3=0을1초간20Hz로갱신하고전체OFF를명령함. 다른채널은전구간0%를검사함.
- matched_inputs: 현재Pi/PCA9685/DFR0457/5V팬/F1=CH0배선을유지함. 동시팬명령은실행하지않음.
- common_config: 시험ActuatorConfig max_duty100%,F1=CH0,F2=CH1,F3=CH2,명령timeout300ms,watchdog10ms,목표PWM200Hz,시험시간1초임. 일반YAML최대85%와자동제어후보값은유지함.
- metric: 정확한revision,실제시험설정,100%readback,미사용15채널OFF,경과시간,종료16채널0%,학생회전관찰을기록함.
- acceptance: F1100%readback과다른15채널0%,종료16채널0%를충족한항목만레지스터PASS임. 물리회전·정지·전압·발열은학생보고까지NOT VERIFIED임. n=1진단이며성능확증으로확대하지않음.
- stop: 출력불일치/I2C오류/timeout/학생이상보고에서즉시전체OFF를시도함. 예상 외회전·정지실패·냄새·발열·합선은학생이즉시팬전원을차단함.
- stage: diagnostic
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| f1-full-duty-01 | f1-100-1s | logs/raw/fan1-full-duty-20261212-device.jsonl | {\n  "collected_at": "2026-12-12T17:30:20+09:00",\n  "original_user_timestamp": null,\n  "operator_reply": "ㅇㅇ",\n  "reply_context": "실제로 1번 팬만 회전했나요?",\n  "observation": "학생이 FAN 1만 회전했음을 확인함.",\n  "physical_stop": "NOT VERIFIED",\n  "voltage_and_temperature": "NOT VERIFIED",\n  "sample_count": 1,\n  "actual_configuration": {\n    "type": "header",\n    "tool": "fan1-100-percent-1s",\n    "revision": "9d576b7",\n    "wall_time": "2026-11-11T07:12:26",\n    "argv": [],\n    "fake": false,\n    "actuator": {\n      "bus": 1,\n      "address": 64,\n      "pwm_frequency_hz": 200.0,\n      "channel_map": {\n        "F1": 0,\n        "F2": 1,\n        "F3": 2\n      },\n      "max_duty": 100,\n      "command_timeout_s": 0.3,\n      "verify_readback": true,\n      "oe_gpio": null\n    },\n    "default_max_duty_percent": 85,\n    "channel": 0,\n    "duty_percent": 100,\n    "requested_seconds": 1,\n    "approval_source": "student chat confirmation",\n    "physical_rotation": "awaiting student observation",\n    "t_mono": 5156.6665\n  },\n  "pulse": {\n    "type": "pulse",\n    "elapsed_until_disable_s": 1.0296124469996357,\n    "all_channel_readback_during_pulse": [\n      100.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0\n    ],\n    "t_mono": 5157.7914\n  },\n  "close": {\n    "type": "close",\n    "all_channel_duty": [\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0,\n      0.0\n    ],\n    "t_mono": 5157.8411\n  }\n}\n | VOID |

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
