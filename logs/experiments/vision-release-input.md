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
코드: 자동 놓기 판정을 제거하고 명시적 release 입력(실시간 Enter/--show Space, 재생 --release-frame)으로 대체함. 놓기 후 추적 상한 3.0초, 입력 불가 실시간 실행 거부. pytest 123 passed.

저장 영상 재생(사전등재 전 실행, 진단 참고만): 153511 release-frame 184(가정)에서 놓기 전 PRESENTED 12프레임 가상 0, 놓기 후 FALLING 7프레임 가상 비영 7, 191 LOST(마커 흐림 후 193부터 화면 이탈). 144446은 170 잠금 직후 171 LOST로 release-frame 172 무시됨. check_log PASS 2건.

실물 카메라 scout(팬 전원 OFF, actuator none, 20 Hz, applied 비영 0, check_log PASS 9건):
| 런 | 조건 | PRESENTED 프레임(가상 비영) | release 입력 | FALLING |
|---|---|---|---|---|
| scout-1~3 | live-fan-off | 98(0)/91(0)/73(0) | 0건(실행 방식 미확인) | 0 |
| scout-4~6 | live-fan-off-no-enter | 6(0)/68(0)/39(0) | 0건(학생 확인: Enter 안 누름) | 0 |
| scout-7~9 | live-fan-off-enter | 47(0)/37(0)/50(0) | 수신 4건, 모두 LOST 뒤 도착해 ignored | 0 |

판정: 사전등재 acceptance 미충족(FAIL). 놓기 전 가상 OFF와 applied 0은 전 런에서 유지됨. scout-9의 LOST 직전 마커 이동량은 프레임당 1→6→14→29→51 px로 가속하여 실제 낙하로 보이며, 놓기 후 추적 가능 구간이 약 4~6프레임(0.2~0.3초)으로 사람의 Enter 입력보다 짧음. 놓을 때 Enter 방식은 현 구성에서 사용 불가로 판단함. 다음은 놓기 후 가시 시간 실측을 별도 세션으로 계획함.


## 4. 다음
실패/VOID를 삭제하지 않음.
