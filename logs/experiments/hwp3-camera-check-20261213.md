# 실험: hwp3-camera-check-20261213

## 1. 사전등재 (실행 전)
세션: 2026-12-13-0132-hwp3-camera-check
- hypothesis: Camera Module 3(IMX708)를 config/hardware-rpi-pca9685.yaml 카메라 설정(320x240, fps_target 20)으로 캡처하면 평균 FPS 18 이상, 프레임 간격 최대 200 ms 미만으로 프레임이 공급되고, live_dock 비전 루프(구동기 none)가 30 s 동안 오류 없이 처리함.
- baseline: 시험 전 rpicam-hello --list-cameras가 imx708을 인식함. Phase A에서 rpicam 720p30 3분 스트리밍 오류 0을 확인함(프로젝트 도구·설정과 다름). 프로젝트 도구 camera_check/live_dock의 실물 실행 기록은 없음.
- comparison: camera_check --seconds 10 --save 40을 1회 실행하고 판정 기준과 비교함. 통과 시 live_dock --source picamera --seconds 30을 1회 실행함. 대조군 없는 진단이며 설정 변경 비교는 하지 않음.
- matched_inputs: 동일 Pi 3 Model B, Camera Module 3 CSI(CAMERA 커넥터, 고정 마운트), 현재 조명과 시야, 사전등재 commit 리비전을 Pi에서 사용함. 외부 팬 전원 OFF.
- common_config: config/hardware-rpi-pca9685.yaml 기본값(camera 320x240, fps_target 20, frame_stale_ms 200), --config 재정의 없음. live_dock은 --actuator none(기본), --enable-output 없음.
- metric: camera_check: 프레임 크기, 프레임 수, 평균 FPS, host/sensor 프레임 간격 평균·최대·지터, 오류, 저장 PNG 40장. live_dock: 완주 여부, 처리 프레임 수, 루프 FPS, 오류, 로그된 명령(실제 PWM 없음). Pi throttled 상태.
- acceptance: camera_check PASS: 크기 320x240, 평균 FPS ≥ 18, 프레임 간격 최대 < 200 ms, 오류 0, 저장 프레임 40장이 노트북 육안 확인에서 시야·초점·노출 판독 가능. live_dock PASS: 30 s 완주, 오류 0, 실제 PWM 출력 없음(actuator none). 하나라도 어긋나면 FAIL 또는 NOT VERIFIED로 보고함. n=1 진단이며 확증으로 확대하지 않음.
- stop: 카메라 인식 실패·캡처 오류·Pi throttled 비영·재부팅의 첫 건에서 다음 명령으로 넘어가지 않고 보고함. 팬이 회전하면 즉시 전원 차단.
- stage: diagnostic
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| capture-01 | cfg-320x240-20fps | logs/raw/hwp3-camera-check-20261213-capture.jsonl | {\n  "collected_at": "2026-12-13T01:38:51+09:00",\n  "operator_replies_chat": [\n    "돌렸어 로그 확인해봐",\n    "1번으로 진행해 카메라는 위로 향하는 게 맞아"\n  ],\n  "actual_configuration": {\n    "tool": "camera-check",\n    "revision": "ce01d0f",\n    "wall_time": "2026-12-13T01:36:11",\n    "argv": [\n      "--seconds",\n      "10",\n      "--save",\n      "40"\n    ],\n    "config": "/home/pi/vision-active-docking-hwp0/config/hardware-rpi-pca9685.yaml",\n    "source": {\n      "camera": "imx708",\n      "size": [\n        320,\n        240\n      ],\n      "fps_request": 20.0\n    }\n  },\n  "summary": {\n    "type": "summary",\n    "frames": 194,\n    "shape": [\n      240,\n      320,\n      3\n    ],\n    "fps": 19.3,\n    "host_interval": {\n      "mean_ms": 51.8,\n      "p95_ms": 50.77,\n      "max_ms": 426.77\n    },\n    "sensor_interval": {\n      "mean_ms": 51.8,\n      "p95_ms": 49.99,\n      "max_ms": 399.9\n    },\n    "fps_target": 20.0,\n    "camera": "imx708"\n  },\n  "tool_printed": "CAMERA CHECK PASS (tool checks frame shape only)",\n  "interval_outlier": {\n    "between_frames": [\n      1,\n      2\n    ],\n    "host_ms": 426.8,\n    "sensor_ms": 399.9\n  },\n  "excluding_first_interval_post_hoc": {\n    "host_max_ms": 53.1,\n    "sensor_max_ms": 50.0,\n    "fps": 20.06,\n    "note": "post-hoc, not a preregistered criterion"\n  },\n  "exposure_us_range": [\n    10756,\n    10885\n  ],\n  "lens_position": [\n    1.0\n  ],\n  "frames_saved": 40,\n  "frames_committed": [\n    "frame-00001.png",\n    "frame-00002.png",\n    "frame-00040.png"\n  ],\n  "frames_manifest": "logs/raw/hwp3-camera-check-20261213-frames-sha256.txt",\n  "frames_full_set_location": "Pi captures/hw/20261213-013611-camera-check-frames (not committed; assumption by agent to limit repo size)",\n  "visual_check": "agent viewed frames 1, 2, 40: ceiling tiles, focus and exposure readable; student confirmed camera faces up by design",\n  "throttled": "0x0"\n} | VOID |

## 3. 결과
# 결과: hwp3-camera-check-20261213 (diagnostic, n=1) — 1단계 FAIL, live_dock 미실행

## 조건
리비전 ce01d0f, `python3 -m tools.camera_check --seconds 10 --save 40`, config 카메라 320x240 · fps_target 20, imx708, 외부 팬 전원 OFF. 실행 01:36:11.

| 항목 | 측정 | 기준 | 판정 |
|---|---|---|---|
| 프레임 크기 | 320x240 | 320x240 | PASS |
| 프레임 수 / 평균 FPS | 194 / 19.3 | ≥ 18 | PASS |
| host 간격 평균/p95/최대 | 51.8 / 50.77 / 426.77 ms | 최대 < 200 ms | FAIL |
| sensor 간격 평균/p95/최대 | 51.8 / 49.99 / 399.9 ms | 최대 < 200 ms | FAIL |
| 캡처 오류 | 없음 | 0 | PASS |
| 저장 프레임 | 40장(1·2·40 육안 확인) | 판독 가능 | PASS |
| throttled | 0x0 | 0 | PASS |

## 판정
- 사전등재 기준 1단계 FAIL. 200 ms 초과 간격은 프레임 1→2 한 번(host 426.8 ms, sensor 399.9 ms)이며 센서 타임스탬프로도 약 7프레임이 공급되지 않음. 원인 후보는 시작 직후 AE/AF 안정화이며 확인되지 않음.
- 사후 참고값(기준 아님): 첫 간격을 제외하면 host 최대 53.1 ms, sensor 최대 50.0 ms, FPS 20.06.
- 도구 출력 `CAMERA CHECK PASS`는 프레임 크기만 검사하므로 사전등재 PASS와 다름.
- 육안: 천장 타일, 초점·노출 판독 가능, 노출 10.76–10.89 ms, lens_position 1.0. 학생 확인: 카메라는 위를 향하는 것이 설계 의도임("카메라는 위로 향하는 게 맞아").
- live_dock: 1단계 통과 조건 미충족으로 실행하지 않음(학생 결정 "1번으로 진행해").
- check_log 무결성 VOID(요약 형식·표본 수·최대 간격). n=1 진단.

## 기록 정정
- 이 세션 계획 본문의 "2026-12-13 01:1x 세션 P6"는 추정 표기였음. 실제 기록 시각은 2026-12-13T01:16:16+09:00(세션 2026-12-13-0059 P6)임. 계획은 harness가 재기록을 막아 원문을 유지함.

## 저장(가정)
- 저장소 크기를 줄이기 위해 PNG 3장(1, 2, 40)과 40장 전체 sha256 목록만 커밋하고 전체 세트는 Pi captures/hw에 둠. 에이전트 가정이며 학생 확인 대상임.

## 다음
- 새 세션: 시작 구간 제외 기준(예: 첫 N프레임 또는 첫 1 s)을 사전 지정하여 camera_check 재실행, 통과 시 live_dock picamera 30 s.


## 4. 다음
실패/VOID를 삭제하지 않음.
