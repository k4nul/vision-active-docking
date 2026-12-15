# 실험: hwp0-3fan-duty-characterization-20261212

## 1. 사전등재 (실행 전)
세션: 2026-12-12-1524-hw-p0-three-fan
- hypothesis: 각팬이 정지상태에서 기동하는Duty와 이미회전중 유지하는Duty가 다를 수 있으며 지정격자에서 이를 관찰할 수 있음.
- baseline: 학생은 F1/F2/F3가50%/1초 재시도에서 회전했다고 보고함. 각기동시험 전 실제완전정지를 학생이 확인함.
- comparison: F1→F2→F3 순서로 --ask --levels 0 20 30 40 50 60 70 85 0 --seconds1 기동진단을 시행함. 각팬 결과를 보고받은 뒤 다음팬으로 넘어감. 각팬의 기동확인 후 --continuous --levels 50 40 30 20 0 --seconds2 유지진단을 시행함.
- matched_inputs: 같은팬/DFR0457/5V3A전원/채널배선과 검증리비전, 방향과부하를 유지함. 기동단계는 각구간이후OFF 및 학생입력전 완전정지를 확인함.
- common_config: F1=CH0 F2=CH1 F3=CH2, CH3–15항상OFF, PWM후보200Hz, max85%, timeout300ms, 각기동구간1초, 각유지구간2초임. 유지구간은 --continuous로 단계사이에재enable/OFF를삽입하지않음.
- metric: 각지정Duty의 기동/미기동, 유지/정지, 다른팬동작, 비정상소음·열, 공급전압과 학생관찰원문, 명령/readback/종료로그를 기록함.
- acceptance: 기동격자20–85%에서 실제정지로부터 시작한최저관찰값과 유지격자20–50%에서 계속회전한최저관찰값을 후보로보고함.20%에서작동하면20%이하라는범위만주장함.1회diagnostic이므로통계확증/성능PASS로확대하지않음.
- stop: 이상회전·정지실패·과열·냄새·합선·공급이상 첫건에 즉시외부팬전원을차단함. 정상적인낮은Duty미기동은고장확정이아님. 관찰입력전팬이완전히멈춰있어야다음기동구간을진행함.
- stage: diagnostic
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| f1-start-01 | f1-start | logs/raw/hwp0-20261212-f1-start-device.jsonl | {\n  "collected_at": "2026-12-12T16:27:09+09:00",\n  "revision": "a0a86f0",\n  "header": {\n    "type": "header",\n    "tool": "pca-fan-sweep",\n    "revision": "a0a86f0",\n    "wall_time": "2026-11-11T06:01:34",\n    "argv": [\n      "--channel",\n      "F1",\n      "--levels",\n      "0",\n      "20",\n      "30",\n      "40",\n      "50",\n      "60",\n      "70",\n      "85",\n      "0",\n      "--seconds",\n      "1",\n      "--ask",\n      "--enable-output"\n    ],\n    "config": "/home/pi/vision-active-docking-hwp0/config/hardware-rpi-pca9685.yaml",\n    "fake": false,\n    "actuator": {\n      "bus": 1,\n      "address": 64,\n      "pwm_frequency_hz": 200.0,\n      "channel_map": {\n        "F1": 0,\n        "F2": 1,\n        "F3": 2\n      },\n      "max_duty": 85,\n      "command_timeout_s": 0.3,\n      "verify_readback": true,\n      "oe_gpio": null\n    },\n    "t_mono": 905.1028\n  },\n  "close": {\n    "type": "close",\n    "outputs": {\n      "F1": 0.0,\n      "F2": 0.0,\n      "F3": 0.0\n    },\n    "t_mono": 1273.6359\n  },\n  "observation": "F1 at 20%: started, n=1",\n  "run_status": "interrupted after partial sweep",\n  "rate_note": "20 Hz is the commanded refresh rate; this event log is not periodic frame sampling"\n}\n | VOID |

## 3. 결과
# 기동 진단 중간 결과

| 관찰 | 근거 | 판정 |
| --- | --- | --- |
| F1 0% | 학생 입력 stopped임. | 정지 관찰 기록을 확보함. |
| F1 20% | 학생 입력 started이며 n=1임. | 해당 Duty의 기동 관찰을 확보함. |
| F1 30/40/50% | operator 값이 빈칸임. | 물리 관찰 미확보임. |
| 중단 및 종료 | interrupted와 close의 세 팬 출력 0%를 읽음. | 레지스터 정지 근거를 확보함. |
| 주기 로그 | frame/tick와 성공 summary가 없음. | VOID로 유지함. |

20% 미만 기동 Duty, F2/F3의 기동 임계값, 유지 Duty, 교차 구동·열·실제 정지의 확증은 미실행임. 최소값을 확정하지 않으며 평균±표준편차도 산출하지 않음. 최초 50% 재시도의 회전 보고와 이 진단은 조건·실행 주체가 달라 하나의 반복 표본으로 합치지 않음.


## 4. 다음
실패/VOID를 삭제하지 않음.
