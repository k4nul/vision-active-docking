# 실험: vision-release-input

## 1. 사전등재 (실행 전)
세션: 2026-12-13-1603-vision-release-input
- hypothesis: 실물 카메라에서 학생이 물체를 들고 있는 동안 ID 1 판정과 가상 OFF를 유지하고, 놓는 순간의 Enter 입력 뒤 같은 대상 위치로 가상 유도 명령을 계산함.
- baseline: 같은 런의 Enter 입력 전 PRESENTED 구간.
- comparison: 같은 런의 Enter 입력 후 FALLING 구간.
- matched_inputs: 같은 물체·캐노피·ID 1 마커, 같은 상향 카메라 위치, 학생 손으로 같은 높이 근처에서 놓음, 런당 1회 낙하, 3런.
- common_config: config/hardware-rpi-pca9685-4fan.yaml, picamera 320×240 20 Hz 목표, DICT_4X4_50, positive_hits 3, optical flow 최대 0.35초, 놓기 후 추적 상한 3.0초, actuator none, 팬 전원 OFF.
- metric: 런별 PRESENTED 프레임 수와 그중 가상 비영 프레임 수, release accepted 여부, release 후 FALLING 유지 프레임 수와 가상 비영 프레임 수, 종료 원인(LOST/DONE/AMBIGUOUS), applied 비영 프레임 수, check_log 결과.
- acceptance: 3런 모두 release 전 가상 비영 0, release accepted, release 후 같은 ID 목표 유지와 가상 비영 1프레임 이상, applied 비영 0, check_log PASS. scout이므로 결론 근거로 쓰지 않음.
- stop: 팬이 움직이거나 applied 비영이 보이면 Ctrl+C로 즉시 중단함. 카메라 오류·로그 미생성 시 중단 후 보고함.
- stage: scout
- replicates: 3

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| scout-1 | live-fan-off | logs/raw/20261213-161740-release-scout-1.jsonl | picamera 320x240, 실측 20.0 Hz(check_log), config/hardware-rpi-pca9685-4fan.yaml, actuator none, applied 전 프레임 0, 학생 보고 팬 전원 OFF 전제. release 입력 기록 0건(Enter 미수신), 런마다 PRESENTED 후 LOST 반복으로 여러 번 제시/낙하가 있었던 것으로 보임.\n | PASS |
| scout-2 | live-fan-off | logs/raw/20261213-161845-release-scout-2.jsonl | picamera 320x240, 실측 20.0 Hz(check_log), config/hardware-rpi-pca9685-4fan.yaml, actuator none, applied 전 프레임 0, 학생 보고 팬 전원 OFF 전제. release 입력 기록 0건(Enter 미수신), 런마다 PRESENTED 후 LOST 반복으로 여러 번 제시/낙하가 있었던 것으로 보임.\n | PASS |
| scout-3 | live-fan-off | logs/raw/20261213-161930-release-scout-3.jsonl | picamera 320x240, 실측 20.0 Hz(check_log), config/hardware-rpi-pca9685-4fan.yaml, actuator none, applied 전 프레임 0, 학생 보고 팬 전원 OFF 전제. release 입력 기록 0건(Enter 미수신), 런마다 PRESENTED 후 LOST 반복으로 여러 번 제시/낙하가 있었던 것으로 보임.\n | PASS |
| scout-4 | live-fan-off-no-enter | logs/raw/20261213-162510-release-scout-4.jsonl | picamera 320x240, 실측 20.0 Hz(check_log), config/hardware-rpi-pca9685-4fan.yaml, actuator none, applied 전 프레임 0, 학생 보고 팬 전원 OFF 전제. 학생 확인: Enter를 누르지 않음(질문 응답, 기록 시각 2026-12-13 16:29). release 입력 기록 0건이 정상 동작이며 놓기 후 추적은 미시험.\n | PASS |
| scout-5 | live-fan-off-no-enter | logs/raw/20261213-162555-release-scout-5.jsonl | picamera 320x240, 실측 20.0 Hz(check_log), config/hardware-rpi-pca9685-4fan.yaml, actuator none, applied 전 프레임 0, 학생 보고 팬 전원 OFF 전제. 학생 확인: Enter를 누르지 않음(질문 응답, 기록 시각 2026-12-13 16:29). release 입력 기록 0건이 정상 동작이며 놓기 후 추적은 미시험.\n | PASS |
| scout-6 | live-fan-off-no-enter | logs/raw/20261213-162638-release-scout-6.jsonl | picamera 320x240, 실측 20.0 Hz(check_log), config/hardware-rpi-pca9685-4fan.yaml, actuator none, applied 전 프레임 0, 학생 보고 팬 전원 OFF 전제. 학생 확인: Enter를 누르지 않음(질문 응답, 기록 시각 2026-12-13 16:29). release 입력 기록 0건이 정상 동작이며 놓기 후 추적은 미시험.\n | PASS |
| scout-7 | live-fan-off-enter | logs/raw/20261213-163200-release-scout-7.jsonl | picamera 320x240, 실측 20.0 Hz(check_log), config/hardware-rpi-pca9685-4fan.yaml, actuator none, applied 전 프레임 0, 학생 보고 팬 전원 OFF 전제. 학생이 놓을 때 Enter를 누르도록 안내함. Enter 입력은 수신되었으나 모두 잠금 해제(LOST) 뒤에 도착해 ignored로 기록됨.\n | PASS |
| scout-8 | live-fan-off-enter | logs/raw/20261213-163244-release-scout-8.jsonl | picamera 320x240, 실측 20.0 Hz(check_log), config/hardware-rpi-pca9685-4fan.yaml, actuator none, applied 전 프레임 0, 학생 보고 팬 전원 OFF 전제. 학생이 놓을 때 Enter를 누르도록 안내함. Enter 입력은 수신되었으나 모두 잠금 해제(LOST) 뒤에 도착해 ignored로 기록됨.\n | PASS |
| scout-9 | live-fan-off-enter | logs/raw/20261213-163359-release-scout-9.jsonl | picamera 320x240, 실측 20.0 Hz(check_log), config/hardware-rpi-pca9685-4fan.yaml, actuator none, applied 전 프레임 0, 학생 보고 팬 전원 OFF 전제. 학생이 놓을 때 Enter를 누르도록 안내함. Enter 입력은 수신되었으나 모두 잠금 해제(LOST) 뒤에 도착해 ignored로 기록됨.\n | PASS |

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
