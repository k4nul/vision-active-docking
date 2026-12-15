# 실험: start-duty-remeasure-20261213

## 1. 사전등재 (실행 전)
세션: 2026-12-13-0059-start-duty-remeasure
- hypothesis: 이전 채팅 기반 기동 관찰은 관찰-구간 대응이 한 구간 밀렸을 수 있으며, 정지 상태에서 각 Duty를 단독 인가하고 해당 구간을 직접 관찰하면 F1–F3 각각의 기동 최저 관찰 Duty를 10%p 해상도로 다시 얻을 수 있음.
- baseline: 시험 전 pca9685_check --read-only로 16채널 0%를 읽고 학생이 모든 팬 정지를 확인함. 비영점이면 실행하지 않음. 이전 기록: F1 20% 기동, F2/F3 20% 이하(대응 오류 가능).
- comparison: F1→F2→F3 순서로 각 팬 단독 `--levels 0 10 0 20 0 30 0 40 0 50 0 --seconds 2 --ask` 실행. 각 비영 Duty 사이에 0% 구간을 두어 정지 상태 기동을 비교함. 동시 구동은 하지 않음.
- matched_inputs: 동일 5V3A 외부 공급, DFR0457 V1.0 세 개, 5V0.2A 팬 세 개, CH0=F1/CH1=F2/CH2=F3, 팬 방향·고정·부하를 유지하고 사전등재 commit 리비전을 Pi에서 사용함.
- common_config: config/hardware-rpi-pca9685.yaml 기본값(PWM 후보 200Hz, 최대 85%, command timeout 300ms, readback 검증), --config/--freq 재정의 없음, 구간 2초, --ask로 각 구간 후 OFF. 학생이 ENABLE을 직접 입력함.
- metric: 구간별 readback, 학생 operator 입력(방금 끝난 구간 2초 동안 spun/no spin/hum), 구간 간 t_mono 간격, 다른 팬 동작, 이상 소음·열·냄새, close 출력과 종료 후 16채널 0%. 런 후 captures/hw 목록을 대조해 보고되지 않은 런을 확인함.
- acceptance: 기동 최저 관찰 Duty는 정지 상태에서 spun이 기록된 최저 격자값이며 그보다 높은 모든 격자값도 spun이어야 함. 0% 구간은 모두 no spin이어야 하며 아니면 해당 런 물리 판정 NOT VERIFIED. 앞 구간 종료 후 다음 비영 구간 시작까지 3 s 미만이면 해당 구간 NOT VERIFIED. 레지스터는 readback 일치, 다른 팬 채널 0%, 종료 16채널 0%일 때만 PASS. operator 입력이 비면 채팅 보고로 보충하고 출처를 구분함. n=1 진단이며 확증으로 확대하지 않음.
- stop: 선택 외 팬 회전·정지 실패·과열·냄새·합선·공급 이상의 첫 건에서 학생이 즉시 외부 팬 전원을 차단하고 다음 명령으로 넘어가지 않음. FAULT/ALL-OFF FAILED 출력 시 즉시 차단함. 50%에서 미기동 등 이전 결과와 모순되는 첫 이상에서 다음 팬으로 넘어가지 않고 보고함.
- stage: diagnostic
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| f1-01 | f1-stop-grid | logs/raw/start-duty-remeasure-20261213-f1-01-device.jsonl | {\n  "collected_at": "2026-12-13T01:16:39+09:00",\n  "original_user_timestamp": null,\n  "operator_replies_chat": [\n    "F1 팬이 지금 빨간선이 빠졌는데 어카지?",\n    "선은 팬 쪽 커넥터가 빠졌고 런 도중에 선이 팬에 걸려서 살짝 들었는데 빠졌어"\n  ],\n  "reply_source": "student chat (log operator fields empty)",\n  "physical": "NOT VERIFIED: F1 red (+5V) lead pulled out of the fan-side connector during the run after the lead caught on the rotating fan; time of disconnection unknown; no per-step observations",\n  "repair": "Not possible this session (no solder/iron); external fan supply to stay off",\n  "channels_3_to_15_during_steps": "NOT VERIFIED (tool logs F1-F3 only)",\n  "baseline_log": "logs/raw/start-duty-remeasure-20261213-baseline-readonly.jsonl",\n  "post_run_readonly_16ch_zero": true,\n  "throttled": "0x0",\n  "actual_configuration": {\n    "tool": "pca-fan-sweep",\n    "revision": "7c6c577",\n    "wall_time": "2026-12-13T01:01:54",\n    "argv": [\n      "--channel",\n      "F1",\n      "--levels",\n      "0",\n      "10",\n      "0",\n      "20",\n      "0",\n      "30",\n      "0",\n      "40",\n      "0",\n      "50",\n      "0",\n      "--seconds",\n      "2",\n      "--ask",\n      "--enable-output"\n    ],\n    "config": "/home/pi/vision-active-docking-hwp0/config/hardware-rpi-pca9685.yaml",\n    "fake": false,\n    "actuator": {\n      "bus": 1,\n      "address": 64,\n      "pwm_frequency_hz": 200.0,\n      "channel_map": {\n        "F1": 0,\n        "F2": 1,\n        "F3": 2\n      },\n      "max_duty": 85,\n      "command_timeout_s": 0.3,\n      "verify_readback": true,\n      "oe_gpio": null\n    }\n  },\n  "steps": [\n    {\n      "index": 0,\n      "duty": {\n        "F1": 0,\n        "F2": 0,\n        "F3": 0\n      },\n      "readback": {\n        "F1": 0.0,\n        "F2": 0.0,\n        "F3": 0.0\n      },\n      "faulted": false,\n      "operator": ""\n    },\n    {\n      "index": 1,\n      "duty": {\n        "F1": 10,\n        "F2": 0,\n        "F3": 0\n      },\n      "readback": {\n        "F1": 10.01,\n        "F2": 0.0,\n        "F3": 0.0\n      },\n      "faulted": false,\n      "operator": ""\n    },\n    {\n      "index": 2,\n      "duty": {\n        "F1": 0,\n        "F2": 0,\n        "F3": 0\n      },\n      "readback": {\n        "F1": 0.0,\n        "F2": 0.0,\n        "F3": 0.0\n      },\n      "faulted": false,\n      "operator": ""\n    },\n    {\n      "index": 3,\n      "duty": {\n        "F1": 20,\n        "F2": 0,\n        "F3": 0\n      },\n      "readback": {\n        "F1": 20.0,\n        "F2": 0.0,\n        "F3": 0.0\n      },\n      "faulted": false,\n      "operator": ""\n    },\n    {\n      "index": 4,\n      "duty": {\n        "F1": 0,\n        "F2": 0,\n        "F3": 0\n      },\n      "readback": {\n        "F1": 0.0,\n        "F2": 0.0,\n        "F3": 0.0\n      },\n      "faulted": false,\n      "operator": ""\n    },\n    {\n      "index": 5,\n      "duty": {\n        "F1": 30,\n        "F2": 0,\n        "F3": 0\n      },\n      "readback": {\n        "F1": 30.0,\n        "F2": 0.0,\n        "F3": 0.0\n      },\n      "faulted": false,\n      "operator": ""\n    },\n    {\n      "index": 6,\n      "duty": {\n        "F1": 0,\n        "F2": 0,\n        "F3": 0\n      },\n      "readback": {\n        "F1": 0.0,\n        "F2": 0.0,\n        "F3": 0.0\n      },\n      "faulted": false,\n      "operator": ""\n    },\n    {\n      "index": 7,\n      "duty": {\n        "F1": 40,\n        "F2": 0,\n        "F3": 0\n      },\n      "readback": {\n        "F1": 39.99,\n        "F2": 0.0,\n        "F3": 0.0\n      },\n      "faulted": false,\n      "operator": ""\n    },\n    {\n      "index": 8,\n      "duty": {\n        "F1": 0,\n        "F2": 0,\n        "F3": 0\n      },\n      "readback": {\n        "F1": 0.0,\n        "F2": 0.0,\n        "F3": 0.0\n      },\n      "faulted": false,\n      "operator": ""\n    },\n    {\n      "index": 9,\n      "duty": {\n        "F1": 50,\n        "F2": 0,\n        "F3": 0\n      },\n      "readback": {\n        "F1": 50.0,\n        "F2": 0.0,\n        "F3": 0.0\n      },\n      "faulted": false,\n      "operator": ""\n    },\n    {\n      "index": 10,\n      "duty": {\n        "F1": 0,\n        "F2": 0,\n        "F3": 0\n      },\n      "readback": {\n        "F1": 0.0,\n        "F2": 0.0,\n        "F3": 0.0\n      },\n      "faulted": false,\n      "operator": ""\n    }\n  ],\n  "close_outputs": {\n    "F1": 0.0,\n    "F2": 0.0,\n    "F3": 0.0\n  }\n} | VOID |

## 3. 결과
# 결과: start-duty-remeasure-20261213 (diagnostic), F1 배선 이탈로 중단

## 조건
리비전 7c6c577, fake=false, `--channel F1 --levels 0 10 0 20 0 30 0 40 0 50 0 --seconds 2 --ask --enable-output`, max_duty 85, timeout 0.3 s, 실제 PWM 196.89 Hz. baseline 01:01 read-only 16채널 0%.

| 런 | 시각 | readback 10/20/30/40/50 | F2/F3 | 종료 16채널 | fault | 학생 보고(채팅 원문) | 무결성 |
|---|---|---|---|---|---|---|---|
| f1-01 | 01:01:54 | 10.01/20.0/30.0/39.99/50.0 | 0/0 | 0% | 없음 | "선은 팬 쪽 커넥터가 빠졌고 런 도중에 선이 팬에 걸려서 살짝 들었는데 빠졌어" | VOID |

## 판정
- 레지스터: PASS(readback 일치, 다른 팬 채널 0%, 종료 및 01:03 read-only 16채널 0%, throttled=0x0).
- F1 기동 최저 Duty: NOT VERIFIED. 런 도중 F1 빨간선(+5V)이 회전하는 팬에 걸려 팬 쪽 커넥터에서 이탈함. 이탈 시점 불명, 구간별 관찰 입력 없음.
- F2/F3: AGENTS.md §5.1 첫 이상 중단으로 실행하지 않음.
- 원인: 전선 미고정으로 회전부에 걸림. 납·인두기가 없어 이번 세션에서 복구 불가.
- 이탈 시 불꽃·냄새·접촉 여부는 학생 확인 대기(NOT VERIFIED).

## 다음
- 납땜 복구와 전선 고정(날개에서 이격) 후 새 세션에서 F1–F3 기동 재측정을 다시 사전등재함. 그 전까지 외부 팬 전원 차단 유지.
- 학생 요청으로 다음 세션은 카메라(HW-P3) 진단을 진행함.


## 4. 다음
실패/VOID를 삭제하지 않음.
