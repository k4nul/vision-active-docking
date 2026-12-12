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

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
