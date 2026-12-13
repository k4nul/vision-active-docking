# 실험: hwp3-camera-recheck-continuation

## 1. 사전등재 (실행 전)
세션: 2026-12-13-1332-hwp3-camera-recheck-continuation
- hypothesis: 이전 HW-P3 사전등재 69706e0의 시작 구간 규칙을 적용하면 안정화 이후 카메라 프레임 간격 및 비전 루프가 기준을 충족할 수 있음.
- baseline: hwp3-camera-check-20261213에서 첫 host/sensor 간격 426.8/399.9 ms, 194프레임, 19.3 FPS 및 이전 HW-P3 사전등재 69706e0.
- comparison: camera_check --seconds 10 --save 40 --startup-window 1, 통과 후 live_dock --source picamera --actuator none --seconds 30.
- matched_inputs: 같은 Pi 3, Camera Module 3 CSI 상향 고정, 같은 시야·조명, 팬 전원 OFF, 기본 config. Host와 sensor 각각 첫 프레임부터 1.0초 이내에 시작하는 간격을 시작값으로 별도 보고함.
- common_config: config/hardware-rpi-pca9685.yaml, 320×240, 목표 20 FPS, stale 200 ms, actuator none. 실제 적용값과 throttled 기록.
- metric: 시작·이후 host/sensor 간격과 FPS, 프레임 크기·수·PNG, 오류·throttled, 로그 무결성. live_dock 처리 프레임·p95·exit 및 구동 여부.
- acceptance: 기존 카메라 기준: 이후 host/sensor 최대 <200 ms, 평균 ≥18 FPS, 크기 320×240, 오류 0, throttled 0x0. 기존 Harness 무결성도 이후 구간에 적용함(20 Hz, 연속 tick, 표본 수 오차 ≤1%, 최대 간격 <75 ms). 카메라 기준/무결성 확인 뒤에만 live_dock 30초, exit 0, 처리 프레임 ≥540, p95 <50 ms, actuator none을 판정함.
- stop: 인식 실패, 캡처 오류, throttled 비영, 재부팅 또는 팬 움직임의 첫 건에서 중지함. 카메라 단독 시험 결과를 먼저 보고하며 FAIL/VOID에서는 live_dock을 진행하지 않음.
- stage: diagnostic
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
