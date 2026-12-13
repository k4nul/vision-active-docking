# 실험: short-exposure-release

## 1. 사전등재 (실행 전)
세션: 2026-12-13-1655-short-exposure-release
- hypothesis: 노출 시간을 3 ms, 아날로그 게인 8로 고정하면 놓기 직후 움직임 흐림이 줄어 놓기 후 마커 검출 시간이 1637 자동 노출 기준(0.02 ± 0.08 s)보다 늘어남.
- baseline: release-visibility-window(1637) 유효 3런: 자동 노출, 놓기 후 마커 검출 0.02 ± 0.08 s, 재생 추적 유지 0.07 ± 0.08 s, 상자 가시 0.28 ± 0.10 s.
- comparison: 같은 절차의 고정 노출 3000 us, 게인 8 런 3회.
- matched_inputs: 같은 물체·캐노피·ID 1 마커, 같은 카메라 위치, 학생 손으로 같은 높이 근처에서 놓음, 런당 1회 낙하, 런 사이 착지 물체 제거, 놓기 판정은 1637과 같은 PNG 육안 기준.
- common_config: tools.camera_check --seconds 15 --save 300 --defer-save, 320×240 20 Hz 목표, 팬 전원 OFF. 비교 조건만 --exposure-us 3000 --gain 8. 재생은 presentation_dry_run 기본 4팬 설정과 --release-frame.
- metric: 프레임별 실제 ExposureTime·AnalogueGain(요청값 일치 양성 대조), 손에 든 구간 마커 검출 여부, 런별 놓기 프레임, 놓기 후 마커 마지막 검출, 상자 화면 이탈, 재생 FALLING 유지 프레임, mean ± sd.
- acceptance: 유효 조건: check_log PASS, PNG 300장, 실제 노출이 요청값의 ±10% 이내. 개선 판정: 놓기 후 마커 검출 시간 평균이 기준보다 1프레임(0.05 s) 이상 길고 3런 모두 기준 평균 이상. 첫 런에서 손에 든 마커가 검출되지 않으면 나머지 런을 하지 않고 보고함.
- stop: 팬이 움직이면 Ctrl+C로 중단함. 카메라 오류·PNG 미생성·실제 노출 불일치 시 중단 후 보고함.
- stage: diagnostic
- replicates: 3

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| run-1 | exposure-3000-gain-8 | logs/raw/20261213-171412-short-exposure-run-1.jsonl | camera_check --seconds 15 --save 300 --defer-save --exposure-us 3000 --gain 8, IMX708 320x240, 실측 20.1 Hz(check_log), 실제 ExposureTime 2983~2992 us, AnalogueGain 8.0, 팬 전원 OFF(학생 보고 전제). 손에 든 구간 마커 1~62 연속 검출. 손 분리 56(55 접촉, 육안 ±1), 마커 마지막 검출 62, 상자 화면 이탈 64(63 가장자리), 캐노피 이탈 69.\n | PASS |
| run-2 | exposure-3000-gain-8 | logs/raw/20261213-171610-short-exposure-run-2.jsonl | camera_check --seconds 15 --save 300 --defer-save --exposure-us 3000 --gain 8, IMX708 320x240, 실측 20.1 Hz(check_log), 실제 ExposureTime 2983~2992 us, AnalogueGain 8.0, 팬 전원 OFF(학생 보고 전제). 촬영 시작 직후 낙하(손에 든 구간 약 0.15 s). 손 분리 4(3 접촉, 육안 ±1), 마커 마지막 검출 13, 상자 화면 이탈 15(14 가장자리), 캐노피 이탈 20.\n | PASS |
| run-3 | exposure-3000-gain-8 | logs/raw/20261213-171643-short-exposure-run-3.jsonl | camera_check --seconds 15 --save 300 --defer-save --exposure-us 3000 --gain 8, IMX708 320x240, 실측 20.1 Hz(check_log), 실제 ExposureTime 2983~2992 us, AnalogueGain 8.0, 팬 전원 OFF(학생 보고 전제). 촬영 시작 직후 낙하(손에 든 구간 약 0.1 s). 손 분리 3(2 접촉, 육안 ±1), 마커 마지막 검출 4(이후 상자가 화면 아래 가장자리에 걸림), 상자 화면 이탈 11, 이후 캐노피가 렌즈를 덮음.\n | PASS |

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
