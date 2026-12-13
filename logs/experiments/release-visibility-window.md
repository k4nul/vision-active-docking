# 실험: release-visibility-window

## 1. 사전등재 (실행 전)
세션: 2026-12-13-1637-release-visibility-window
- hypothesis: 현재 상향 카메라 구성에서 손을 놓은 뒤 물체가 화면에 보이는 시간은 약 0.2~0.45초로 짧음(9회 scout와 153511 재생에서 관찰한 값의 실측 확인).
- baseline: 없음(측정). 참고값: 153511 재생에서 놓기 후 마커 추적 7프레임, scout-9 LOST 직전 가속 4~6프레임.
- comparison: 런 3회의 놓기 프레임 대비 마커 마지막 검출·화면 이탈·추적 유지 프레임.
- matched_inputs: 같은 물체·캐노피·ID 1 마커, 같은 카메라 위치, 학생 손으로 같은 높이 근처에서 놓음, 런당 1회 낙하, 3런.
- common_config: tools.camera_check --seconds 15 --save 300 --defer-save, config/hardware-rpi-pca9685.yaml 카메라 320×240 20 Hz 목표, 팬 전원 OFF, 재생은 presentation_dry_run 기본 4팬 설정과 --release-frame.
- metric: 런별 놓기 프레임(육안, 불확실성 ±프레임), 놓기 후 마커 마지막 검출 프레임, 화면 이탈 프레임(육안), 재생 FALLING 유지 프레임과 가상 비영 프레임, 로그 실측 Hz 기준 초 환산 mean ± sd.
- acceptance: 측정 실험으로 PASS 기준 없음. 3런 모두 check_log PASS와 PNG 300장 확보 시 유효. 선택 규칙(가정): 가시 시간 평균 0.5초 미만이면 장치 구성 변경을 먼저 제안함. 팬 응답 시간은 미측정.
- stop: 팬이 움직이면 Ctrl+C로 중단함. 카메라 오류·PNG 미생성 시 중단 후 보고함.
- stage: diagnostic
- replicates: 3

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| run-1 | fan-off-drop | logs/raw/20261213-163938-visibility-run-1.jsonl | camera_check --seconds 15 --save 300 --defer-save, IMX708 320x240, 실측 20.0 Hz(check_log), 팬 전원 OFF(학생 보고 전제). 낙하 1회 포함: 손 분리 156(155 접촉, 육안 ±1), 마커 마지막 검출 158, 상자 화면 이탈 164(163 가장자리), 캐노피 이탈 173.\n | PASS |
| run-2 | fan-off-no-drop-invalid | logs/raw/20261213-164015-visibility-run-2.jsonl | camera_check --seconds 15 --save 300 --defer-save, IMX708 320x240, 실측 20.0 Hz(check_log), 팬 전원 OFF(학생 보고 전제). 측정 무효: 1프레임에 직전 런의 물체가 카메라 위에 있고 이후 전 구간 렌즈가 가려져 낙하 장면 없음(PNG 육안).\n | PASS |
| run-3 | fan-off-no-drop-invalid | logs/raw/20261213-164051-visibility-run-3.jsonl | camera_check --seconds 15 --save 300 --defer-save, IMX708 320x240, 실측 20.0 Hz(check_log), 팬 전원 OFF(학생 보고 전제). 측정 무효: 시작 시 물체가 카메라 위에 있고 약 111프레임까지 근접 물체로 가려진 뒤 빈 화면이며 낙하 장면 없음(PNG 육안).\n | PASS |
| run-4 | fan-off-drop | logs/raw/20261213-164406-visibility-run-4.jsonl | camera_check --seconds 15 --save 300 --defer-save, IMX708 320x240, 실측 20.0 Hz(check_log), 팬 전원 OFF(학생 보고 전제). 낙하 1회 포함: 손 분리 40(38~39 접촉, 육안 ±1), 마커 마지막 검출 40, 상자 화면 이탈 45(44 가장자리), 캐노피 이탈 51. 물체가 화면 좌하단 쪽으로 벗어남.\n | PASS |
| run-5 | fan-off-no-drop-invalid | logs/raw/20261213-164439-visibility-run-5.jsonl | camera_check --seconds 15 --save 300 --defer-save, IMX708 320x240, 실측 19.0 Hz, 286프레임, 211→212 사이 0.824초 공백으로 check_log VOID. 1프레임에 물체가 카메라 위에 있고 이후 흐린 빈 화면으로 낙하 장면 없음(PNG 육안).\n | VOID |
| run-6 | fan-off-drop | logs/raw/20261213-164733-visibility-run-6.jsonl | camera_check --seconds 15 --save 300 --defer-save, IMX708 320x240, 실측 20.0 Hz(check_log), 팬 전원 OFF(학생 보고 전제). 낙하 1회 포함: 손가락이 캐노피 가장자리에 72~77 보여 손 분리 육안 판단 불확실, 상자 확대 시작 기준으로 72 채택(불확실 72~77). 마커 마지막 검출 71, 상자 화면 이탈 76(75 가장자리), 이후 캐노피가 렌즈를 덮음(착지 카메라 위).\n | PASS |

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
