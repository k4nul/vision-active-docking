# 실험: hwp0-single-fan-50-20261212

## 1. 사전등재 (실행 전)
세션: 2026-12-12-2310-hwp0-single-fan
- hypothesis: 시작 전 16채널 0%와 현장 준비 확인 후, 각 50% 명령이 선택한 팬 하나에만 적용되고 OFF 명령과 프로그램 종료 후 모든 팬이 실제로 정지함.
- baseline: 각 명령 시작 전에 pca9685_check --read-only로 16채널 duty=0을 읽고, 학생이 모든 팬의 실제 정지를 확인함. 비영점이면 실행하지 않음.
- comparison: F1_50→OFF, F2_50→OFF, F3_50→OFF 순서로 별도 명령을 학생이 실행하고 각 명령 후 관찰을 전달함. 동시 구동 명령은 실행하지 않음.
- matched_inputs: 동일 5V3A 외부 공급, DFR0457 V1.0 세 개, 5V0.2A 팬 세 개, CH0=F1/CH1=F2/CH2=F3 매핑, 교체된 Pi 3 보드(재설치 Bookworm)의 ~/vision-active-docking-hwp0 사전등재 commit 리비전을 사용함.
- common_config: 각 명령 --levels 0 50 0 --seconds 1 --ask --enable-output, config/hardware-rpi-pca9685.yaml 기본값(PWM 후보 200Hz, 최대 85%, command timeout 300ms, readback 검증)을 유지함. --config/--freq 재정의 없음. 학생이 ENABLE을 직접 입력함.
- metric: 선택 채널 duty/readback, 나머지 15채널 0%, 종료 후 16채널 0%, 학생의 팬1/2/3 회전·무동작·정지 관찰, 교차구동·소음·열·냄새, 명령과 종료 로그를 기록함.
- acceptance: 선택 채널 50% readback과 나머지 15채널 0%, 종료 16채널 0%를 충족한 항목만 레지스터 PASS임. 해당 팬만 회전하고 OFF/종료 후 모든 팬 정지를 학생이 확인한 항목만 물리 PASS이며, 관찰하지 않은 항목은 NOT VERIFIED임. 50% 미기동은 원인 미확정으로 표시함. n=1 진단이며 성능 확증으로 확대하지 않음.
- stop: 첫 예상 외 현상에서 다음 팬으로 넘어가지 않음. 출력 불일치·I2C 오류·timeout에서 도구가 전체 OFF를 시도함. 합선·열·냄새·예상 외 회전·정지 실패 시 학생이 즉시 외부 팬 전원을 차단함. 현장 준비(차단 스위치·고정·배선) 미확인 시 실행을 보류함.
- stage: diagnostic
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| single-f1-50-01 | f1-50-1s | logs/raw/hwp0-single-fan-20261212-f1-device.jsonl | {\n  "collected_at": "2026-12-12T23:43:40+09:00",\n  "original_user_timestamp": null,\n  "operator_reply": "F1만 돌았고 끝나고 다 멈췄어",\n  "reply_source": "student chat after run (log operator fields empty)",\n  "physical_selected_fan_only": "PASS (student report)",\n  "physical_stop": "PASS (student report)",\n  "noise_heat_smell_voltage": "NOT VERIFIED",\n  "channels_3_to_15_during_pulse": "NOT VERIFIED (tool logs F1-F3 only)",\n  "baseline_log": "logs/raw/hwp0-single-fan-20261212-baseline-readonly.jsonl",\n  "post_run_readonly_16ch_zero": true,\n  "actual_configuration": {\n    "tool": "pca-fan-sweep",\n    "revision": "f41d83b",\n    "wall_time": "2026-12-12T23:37:45",\n    "argv": [\n      "--channel",\n      "F1",\n      "--levels",\n      "0",\n      "50",\n      "0",\n      "--seconds",\n      "1",\n      "--ask",\n      "--enable-output"\n    ],\n    "config": "/home/pi/vision-active-docking-hwp0/config/hardware-rpi-pca9685.yaml",\n    "fake": false,\n    "actuator": {\n      "bus": 1,\n      "address": 64,\n      "pwm_frequency_hz": 200.0,\n      "channel_map": {\n        "F1": 0,\n        "F2": 1,\n        "F3": 2\n      },\n      "max_duty": 85,\n      "command_timeout_s": 0.3,\n      "verify_readback": true,\n      "oe_gpio": null\n    }\n  },\n  "open_frequency_hz": 196.88760080645162,\n  "steps": [\n    {\n      "index": 0,\n      "duty": {\n        "F1": 0,\n        "F2": 0,\n        "F3": 0\n      },\n      "readback": {\n        "F1": 0.0,\n        "F2": 0.0,\n        "F3": 0.0\n      },\n      "faulted": false,\n      "operator": ""\n    },\n    {\n      "index": 1,\n      "duty": {\n        "F1": 50,\n        "F2": 0,\n        "F3": 0\n      },\n      "readback": {\n        "F1": 50.0,\n        "F2": 0.0,\n        "F3": 0.0\n      },\n      "faulted": false,\n      "operator": ""\n    },\n    {\n      "index": 2,\n      "duty": {\n        "F1": 0,\n        "F2": 0,\n        "F3": 0\n      },\n      "readback": {\n        "F1": 0.0,\n        "F2": 0.0,\n        "F3": 0.0\n      },\n      "faulted": false,\n      "operator": ""\n    }\n  ],\n  "close_outputs": {\n    "F1": 0.0,\n    "F2": 0.0,\n    "F3": 0.0\n  }\n}\n | VOID |
| single-f2-50-01 | f2-50-1s | logs/raw/hwp0-single-fan-20261212-f2-device.jsonl | {\n  "collected_at": "2026-12-12T23:43:40+09:00",\n  "original_user_timestamp": null,\n  "operator_reply": "F2만 돌았고 끝나고 다 멈췄어",\n  "reply_source": "student chat after run (log operator fields empty)",\n  "physical_selected_fan_only": "PASS (student report)",\n  "physical_stop": "PASS (student report)",\n  "noise_heat_smell_voltage": "NOT VERIFIED",\n  "channels_3_to_15_during_pulse": "NOT VERIFIED (tool logs F1-F3 only)",\n  "baseline_log": "logs/raw/hwp0-single-fan-20261212-baseline-readonly.jsonl",\n  "post_run_readonly_16ch_zero": true,\n  "actual_configuration": {\n    "tool": "pca-fan-sweep",\n    "revision": "f41d83b",\n    "wall_time": "2026-12-12T23:40:45",\n    "argv": [\n      "--channel",\n      "F2",\n      "--levels",\n      "0",\n      "50",\n      "0",\n      "--seconds",\n      "1",\n      "--ask",\n      "--enable-output"\n    ],\n    "config": "/home/pi/vision-active-docking-hwp0/config/hardware-rpi-pca9685.yaml",\n    "fake": false,\n    "actuator": {\n      "bus": 1,\n      "address": 64,\n      "pwm_frequency_hz": 200.0,\n      "channel_map": {\n        "F1": 0,\n        "F2": 1,\n        "F3": 2\n      },\n      "max_duty": 85,\n      "command_timeout_s": 0.3,\n      "verify_readback": true,\n      "oe_gpio": null\n    }\n  },\n  "open_frequency_hz": 196.88760080645162,\n  "steps": [\n    {\n      "index": 0,\n      "duty": {\n        "F1": 0,\n        "F2": 0,\n        "F3": 0\n      },\n      "readback": {\n        "F1": 0.0,\n        "F2": 0.0,\n        "F3": 0.0\n      },\n      "faulted": false,\n      "operator": ""\n    },\n    {\n      "index": 1,\n      "duty": {\n        "F1": 0,\n        "F2": 50,\n        "F3": 0\n      },\n      "readback": {\n        "F1": 0.0,\n        "F2": 50.0,\n        "F3": 0.0\n      },\n      "faulted": false,\n      "operator": ""\n    },\n    {\n      "index": 2,\n      "duty": {\n        "F1": 0,\n        "F2": 0,\n        "F3": 0\n      },\n      "readback": {\n        "F1": 0.0,\n        "F2": 0.0,\n        "F3": 0.0\n      },\n      "faulted": false,\n      "operator": ""\n    }\n  ],\n  "close_outputs": {\n    "F1": 0.0,\n    "F2": 0.0,\n    "F3": 0.0\n  }\n}\n | VOID |
| single-f3-50-01 | f3-50-1s | logs/raw/hwp0-single-fan-20261212-f3-device.jsonl | {\n  "collected_at": "2026-12-12T23:43:40+09:00",\n  "original_user_timestamp": null,\n  "operator_reply": "F3만 돌았고 끝나고 다 멈췄어",\n  "reply_source": "student chat after run (log operator fields empty)",\n  "physical_selected_fan_only": "PASS (student report)",\n  "physical_stop": "PASS (student report)",\n  "noise_heat_smell_voltage": "NOT VERIFIED",\n  "channels_3_to_15_during_pulse": "NOT VERIFIED (tool logs F1-F3 only)",\n  "baseline_log": "logs/raw/hwp0-single-fan-20261212-baseline-readonly.jsonl",\n  "post_run_readonly_16ch_zero": true,\n  "actual_configuration": {\n    "tool": "pca-fan-sweep",\n    "revision": "f41d83b",\n    "wall_time": "2026-12-12T23:42:06",\n    "argv": [\n      "--channel",\n      "F3",\n      "--levels",\n      "0",\n      "50",\n      "0",\n      "--seconds",\n      "1",\n      "--ask",\n      "--enable-output"\n    ],\n    "config": "/home/pi/vision-active-docking-hwp0/config/hardware-rpi-pca9685.yaml",\n    "fake": false,\n    "actuator": {\n      "bus": 1,\n      "address": 64,\n      "pwm_frequency_hz": 200.0,\n      "channel_map": {\n        "F1": 0,\n        "F2": 1,\n        "F3": 2\n      },\n      "max_duty": 85,\n      "command_timeout_s": 0.3,\n      "verify_readback": true,\n      "oe_gpio": null\n    }\n  },\n  "open_frequency_hz": 196.88760080645162,\n  "steps": [\n    {\n      "index": 0,\n      "duty": {\n        "F1": 0,\n        "F2": 0,\n        "F3": 0\n      },\n      "readback": {\n        "F1": 0.0,\n        "F2": 0.0,\n        "F3": 0.0\n      },\n      "faulted": false,\n      "operator": ""\n    },\n    {\n      "index": 1,\n      "duty": {\n        "F1": 0,\n        "F2": 0,\n        "F3": 50\n      },\n      "readback": {\n        "F1": 0.0,\n        "F2": 0.0,\n        "F3": 50.0\n      },\n      "faulted": false,\n      "operator": ""\n    },\n    {\n      "index": 2,\n      "duty": {\n        "F1": 0,\n        "F2": 0,\n        "F3": 0\n      },\n      "readback": {\n        "F1": 0.0,\n        "F2": 0.0,\n        "F3": 0.0\n      },\n      "faulted": false,\n      "operator": ""\n    }\n  ],\n  "close_outputs": {\n    "F1": 0.0,\n    "F2": 0.0,\n    "F3": 0.0\n  }\n}\n | VOID |

## 3. 결과
# 결과: hwp0-single-fan-50-20261212 (diagnostic, 팬별 n=1)

## 조건 (세 런 공통, 로그 header 실측)
- 리비전 f41d83b, fake=false, `--levels 0 50 0 --seconds 1 --ask --enable-output`, max_duty 85, command_timeout 0.3 s, verify_readback true, 실제 PWM 196.89 Hz, 설정 재정의 없음.
- baseline: 2026-12-12 23:32 `pca9685_check --read-only`에서 ACK 0x40, 16채널 0% 확인함 (`logs/raw/hwp0-single-fan-20261212-baseline-readonly.jsonl`).

## raw 표
| 런 | 시각 | 펄스 중 readback F1/F2/F3 | close | 종료 후 16채널 | fault | 학생 관찰(채팅 원문) | 로그 무결성 |
|---|---|---|---|---|---|---|---|
| single-f1-50-01 | 23:37 | 50.0/0.0/0.0 | 0/0/0 | 0% | 없음 | "F1만 돌았고 끝나고 다 멈췄어" | VOID |
| single-f2-50-01 | 23:40 | 0.0/50.0/0.0 | 0/0/0 | 0% | 없음 | "F2만 돌았고 끝나고 다 멈췄어" | VOID |
| single-f3-50-01 | 23:42 | 0.0/0.0/50.0 | 0/0/0 | 0% | 없음 | "F3만 돌았고 끝나고 다 멈췄어" | VOID |

## 판정 (사전등재 기준)
- 레지스터: 선택 채널 50% readback, 펄스 중 다른 두 팬 채널 0%, 종료 후 16채널 0%를 세 런 모두 PASS로 판정함.
- 펄스 중 CH3–CH15: 도구가 F1–F3만 기록하여 NOT VERIFIED임.
- 물리: 선택한 팬만 회전하고 OFF/종료 후 모든 팬 정지를 학생이 채팅으로 보고하여 세 런 모두 PASS로 판정함. 로그의 operator 입력은 모두 빈칸이며 근거는 세션 프롬프트 기록임.
- 소음·열·냄새·공급 전압: 보고 없음, NOT VERIFIED임.
- 로그 무결성: check_log VOID(최종 요약 없음, 샘플 2개 미만, tick 미검사). 단계 이벤트 형식 도구의 한계이며 주기·지터 근거로 사용하지 않음.
- 중단 기준 해당 이상 없음.

## 결론
- handoff 3단계(단독 팬 선택 시 다른 팬 무동작과 실제 정지)를 세 팬 모두 n=1 진단으로 충족함. 성능 확증으로 확대하지 않음.
- 50% 1초에서 세 팬 모두 회전함. 최소 기동 Duty는 측정하지 않음.

## 다음
- handoff 4단계: F2/F3 기동과 세 팬 유지 Duty 진단(새 사전등재), 이후 실물 timeout·Watchdog·종료·미사용 채널 OFF, 조합 시험은 별도 승인.
- 9d576b7의 85% 상한 검사 삭제 처리 결정은 학생 미결로 유지함.


## 4. 다음
실패/VOID를 삭제하지 않음.
