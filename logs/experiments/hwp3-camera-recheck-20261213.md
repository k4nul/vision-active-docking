# 실험: hwp3-camera-recheck-20261213

## 1. 사전등재 (실행 전)
세션: 2026-12-13-0142-hwp3-camera-recheck
- hypothesis: Camera Module 3를 프로젝트 설정(320x240, fps_target 20)으로 캡처하면 시작 안정화 구간(첫 프레임부터 1.0 s 이내 시작 간격)을 제외한 프레임 간격이 최대 200 ms 미만이고, live_dock 비전 루프(구동기 none)가 실물 카메라로 30 s 동안 프레임 주기 안에 처리함.
- baseline: 직전 세션 hwp3-camera-check-20261213: 194프레임, 19.3 FPS, 프레임 1→2 간격 host 426.8 ms·sensor 399.9 ms로 FAIL, 첫 간격 제외 사후 참고값 host 최대 53.1 ms. live_dock synthetic 5 s 건식 실행 latency p95 12.3 ms(실물 아님).
- comparison: camera_check --seconds 10 --save 40을 1회 실행하여 사전 기준과 비교하고 시작 안정화 간격의 재현 여부를 직전 세션과 비교함. 통과 시 live_dock --source picamera --seconds 30을 1회 실행함.
- matched_inputs: 동일 Pi 3 Model B, Camera Module 3 CSI(CAMERA 커넥터, 고정 마운트, 상향), 현재 조명과 시야, 사전등재 commit 리비전. 외부 팬 전원 OFF.
- common_config: config/hardware-rpi-pca9685.yaml 기본값(camera 320x240, fps_target 20, frame_stale_ms 200), --config 재정의 없음. live_dock --actuator none(기본), --enable-output 없음.
- metric: camera_check: 프레임 수, 크기, 프레임별 host/sensor 간격(시작 안정화 구간 별도), 제외 후 평균 FPS·최대 간격, 오류, 저장 PNG, throttled. live_dock: 완주, exit_code, 처리 프레임 수, latency p50/p95, 모드 분포, 로그된 팬 명령, 오류, throttled.
- acceptance: camera_check PASS: 첫 프레임 시각부터 1.0 s 이내에 시작하는 간격을 제외한 host·sensor 간격 최대 < 200 ms, 제외 후 평균 FPS ≥ 18, 크기 320x240, 오류 0, throttled 0x0. 시작 안정화 간격은 값만 보고함. live_dock PASS: 30 s 완주, exit_code 0, 처리 프레임 ≥ 540, latency p95 < 50 ms, 실제 PWM 없음. 빈 시야 모드 분포는 판정하지 않음. 하나라도 어긋나면 FAIL 또는 NOT VERIFIED. n=1 진단.
- stop: 카메라 인식 실패·캡처 오류·throttled 비영·재부팅의 첫 건에서 다음 명령으로 넘어가지 않고 보고함. camera_check FAIL이면 live_dock을 실행하지 않음. 팬이 회전하면 즉시 전원 차단.
- stage: diagnostic
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
