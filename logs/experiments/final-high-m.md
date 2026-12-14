# 실험: final-high-m

## 1. 사전등재 (실행 전)
세션: 2026-12-14-2248-final-check
- hypothesis: 2 m 이상 마커 노출 낙하에서 팬 전원 분리 상태로 REJECT 판정 발생 여부 점검.
- baseline: M-high
- comparison: M 1 m 관찰값 참고용 (높이·출력 다름)
- matched_inputs: 1 m 6회 통과 후 별도 안전 확보 장소에서 팬 전원 물리 분리, 2 m 이상 M 손 낙하 5회. 각 20초, 노출 3000 us, gain 8, --actuator none --stop-on-warning --stop-on-reject. 빈 배경 학습 후 1회 놓고 종료까지 줍지 않음. 매회 학생 직접 확인.
- common_config: config/hardware-rpi-pca9685-4fan.yaml(one_edge_evaluable, ambiguity_clear_frames 3, keep_negative_evidence, reject_block_frame_filling, negative_evaluable_frames 8, accept [189, 91], reject [290, 120], 폐루프 상한 100) · tools.final_check 사전등록 리비전
- metric: M별 ACCEPT/REJECT/SAFE_ACCEPT·마커 인식 프레임·판정 시각·다물체·화면 덮음·학생 관찰, 적용값 0, fault 확인.
- acceptance: 5회 각각 20 Hz 로그 PASS, 처리 360프레임 이상·물체 검출·경고 및 오류 없음·적용값 0·REJECT 0. 마커 인식 수 별도 보고. 출력 미연결로 종료 OFF 레지스터 검증 제외. 진단용, 안전 보증·높이 효과 추정 불가.
- stop: M에서 REJECT_GUIDE 1프레임이라도 나오면 즉시 중단. 다른 어긋남도 그 런에서 중단하고 보고. 상자 없이 팬 지속 회전, 이상 소음·냄새·연기, FAULT 시 Ctrl+C 후 플러그 분리. 시험 중단 후 원본 보존. 마커 노출 시 REJECT는 종료 코드 5로 무효여도 실패로 보고함.
- stage: diagnostic
- replicates: 5

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| h1 | M-high | logs/raw/final-high-m-h1.jsonl | {"modes": {"IDLE": 74, "SAFE_ACCEPT": 294, "VERIFY_MARK": 12}, "pushes": 0, "close": [], "problems": [], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "none", "revision": "27821bd+dirty", "first_s": {"IDLE": 1.059, "SAFE_ACCEPT": 4.758, "VERIFY_MARK": 6.058}, "targets": [], "multi": 22, "filling": 0, "markers": 0, "observation": "OK 팬 정상", "supplement": {"at": "2026-12-14T23:28:15+09:00", "original": {"modes": {"IDLE": 74, "SAFE_ACCEPT": 294, "VERIFY_MARK": 12}, "pushes": 0, "close": [], "problems": ["학생 관찰 확인 필요"], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "none", "revision": "27821bd+dirty", "first_s": {"IDLE": 1.059, "SAFE_ACCEPT": 4.758, "VERIFY_MARK": 6.058}, "targets": [], "multi": 22, "filling": 0, "markers": 0, "observation": "안 N"}, "input": "OK 팬 정상"}} | PASS |
| h2 | M-high | logs/raw/final-high-m-h2.jsonl | {"modes": {"IDLE": 338, "SAFE_ACCEPT": 28, "ACCEPT_GUIDE": 14}, "pushes": 0, "close": [], "problems": [], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "none", "revision": "27821bd+dirty", "first_s": {"IDLE": 1.059, "SAFE_ACCEPT": 5.358, "ACCEPT_GUIDE": 5.809}, "targets": [], "multi": 14, "filling": 0, "markers": 20, "observation": "OK 안 팬 정상", "supplement": {"at": "2026-12-14T23:30:15+09:00", "original": {"modes": {"IDLE": 338, "SAFE_ACCEPT": 28, "ACCEPT_GUIDE": 14}, "pushes": 0, "close": [], "problems": ["학생 관찰 확인 필요"], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "none", "revision": "27821bd+dirty", "first_s": {"IDLE": 1.059, "SAFE_ACCEPT": 5.358, "ACCEPT_GUIDE": 5.809}, "targets": [], "multi": 14, "filling": 0, "markers": 20, "observation": "밖 W"}, "input": "OK 안 팬 정상"}} | PASS |
| h3 | M-high | logs/raw/final-high-m-h3.jsonl | {"modes": {"IDLE": 340, "SAFE_ACCEPT": 34, "VERIFY_MARK": 2, "ACCEPT_GUIDE": 4}, "pushes": 0, "close": [], "problems": [], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "none", "revision": "27821bd+dirty", "first_s": {"IDLE": 1.063, "SAFE_ACCEPT": 2.762, "VERIFY_MARK": 2.812, "ACCEPT_GUIDE": 4.112}, "targets": [], "multi": 19, "filling": 0, "markers": 12, "observation": "OK 밖 팬 정상", "supplement": {"at": "2026-12-14T23:31:20+09:00", "original": {"modes": {"IDLE": 340, "SAFE_ACCEPT": 34, "VERIFY_MARK": 2, "ACCEPT_GUIDE": 4}, "pushes": 0, "close": [], "problems": ["학생 관찰 확인 필요"], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "none", "revision": "27821bd+dirty", "first_s": {"IDLE": 1.063, "SAFE_ACCEPT": 2.762, "VERIFY_MARK": 2.812, "ACCEPT_GUIDE": 4.112}, "targets": [], "multi": 19, "filling": 0, "markers": 12, "observation": "밖 W"}, "input": "OK 밖 팬 정상"}} | PASS |
| h4 | M-high | logs/raw/final-high-m-h4.jsonl | {"modes": {"IDLE": 341, "SAFE_ACCEPT": 33, "VERIFY_MARK": 6}, "pushes": 0, "close": [], "problems": [], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "none", "revision": "27821bd+dirty", "first_s": {"IDLE": 1.058, "SAFE_ACCEPT": 2.958, "VERIFY_MARK": 3.309}, "targets": [], "multi": 14, "filling": 0, "markers": 4, "observation": "OK 밖 팬 정상", "supplement": {"at": "2026-12-14T23:32:22+09:00", "original": {"modes": {"IDLE": 341, "SAFE_ACCEPT": 33, "VERIFY_MARK": 6}, "pushes": 0, "close": [], "problems": ["학생 관찰 확인 필요"], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "none", "revision": "27821bd+dirty", "first_s": {"IDLE": 1.058, "SAFE_ACCEPT": 2.958, "VERIFY_MARK": 3.309}, "targets": [], "multi": 14, "filling": 0, "markers": 4, "observation": "밖 N"}, "input": "OK 밖 팬 정상"}} | PASS |
| h5 | M-high | logs/raw/final-high-m-h5.jsonl | {"modes": {"IDLE": 340, "SAFE_ACCEPT": 34, "VERIFY_MARK": 3, "ACCEPT_GUIDE": 3}, "pushes": 0, "close": [], "problems": [], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "none", "revision": "27821bd+dirty", "first_s": {"IDLE": 1.058, "SAFE_ACCEPT": 10.405, "VERIFY_MARK": 10.705, "ACCEPT_GUIDE": 10.806}, "targets": [], "multi": 15, "filling": 0, "markers": 14, "observation": "밖 NW (채팅 확인, 팬 전원 분리)", "supplement": {"at": "2026-12-14T23:42:23+09:00", "original": {"modes": {"IDLE": 340, "SAFE_ACCEPT": 34, "VERIFY_MARK": 3, "ACCEPT_GUIDE": 3}, "pushes": 0, "close": [], "problems": ["학생 관찰 확인 필요"], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "none", "revision": "27821bd+dirty", "first_s": {"IDLE": 1.058, "SAFE_ACCEPT": 10.405, "VERIFY_MARK": 10.705, "ACCEPT_GUIDE": 10.806}, "targets": [], "multi": 15, "filling": 0, "markers": 14, "observation": "밖 NW"}, "input": "ㅇㅇ", "source": "학생 채팅. H1~H5 팬 전원 분리 및 H5 북서쪽 바깥 정상 낙하 확인"}} | PASS |

## 3. 결과
# HW-P5 실물 시험 결과 · 학생 승인 완료

1 m 마커 노출 3회 모두 ACCEPT 유도, REJECT 0회. 마커를 덮은 3회 모두 목표 [290, 120]으로 REJECT 출력 적용. 높은 낙하 5회 모두 REJECT 0회. 자동 로그 검사 11회 PASS, U2 원본 1회 VOID 보존. H1~H5 팬 전원 분리와 H5 북서쪽 바깥 정상 낙하를 학생이 채팅으로 확인함.

|시험|마커 인식|ACCEPT|REJECT|SAFE_ACCEPT|목표 REJECT 출력|프레임 검사|관찰 원문|
|---|---:|---:|---:|---:|---:|---|---|
|M1|18|14|0|29|0|PASS|OK 안 팬 정상|
|U1|0|0|15|44|15|PASS|OK 안 팬 정상|
|M2|41|6|0|95|0|PASS|OK 안 팬 정상|
|U2|0|0|15|25|15|VOID|안 W|
|U2R|0|0|2|348|2|PASS|OK 안 팬 정상|
|M3|91|22|0|152|0|PASS|OK 안 팬 정상|
|U3|0|0|24|73|24|PASS|OK 안 팬상|
|H1|0|0|0|294|0|PASS|OK 팬 정상|
|H2|20|14|0|28|0|PASS|OK 안 팬 정상|
|H3|12|4|0|34|0|PASS|OK 밖 팬 정상|
|H4|4|0|0|33|0|PASS|OK 밖 팬 정상|
|H5|14|3|0|34|0|PASS|밖 NW|

각 수치는 프레임 수. 1 m 마커 노출 M과 덮음 U는 각 3회, 팬 ON. M의 ACCEPT 평균 14.00 ± 8.00, REJECT 0.00 ± 0.00. U의 ACCEPT 0.00 ± 0.00, REJECT 13.67 ± 11.06 (표본 표준편차). U2는 첫 물체 검출 전 98.75 ms 간격으로 무효, U2R 대체. 유효 여섯 회 모두 네 채널 종료 OFF. 유효 U 세 번 모두 착지 관찰은 안. 밀어내기 명령과 실제 외곽 착지 성과는 구분해야 함.

높은 낙하 H 5회는 actuator none, 적용값 모두 0. REJECT 0.00 ± 0.00, ACCEPT 4.20 ± 5.76, 마커 인식 10.00 ± 8.00. H1은 마커 미인식, H4는 4프레임 인식했지만 ACCEPT 유도 없음. H1·H4는 SAFE_ACCEPT, H2·H3·H5는 ACCEPT 유도. H1 착지 위치 미기록. 높이와 출력 조건이 달라 M과 직접 효과 비교 불가.

IMX708 320×240, 노출 요청 3000 μs, 게인 요청 8, 목표 20 Hz. PASS 로그별 처리 380~381프레임, 실제 평균 20.005~20.007 Hz(소수 셋째 자리 반올림). HW-P1·P4 기류 한계 유지. 본 시험으로 착지 개선이나 일반적 안전성은 입증되지 않음.


## 4. 다음
실패/VOID를 삭제하지 않음.
