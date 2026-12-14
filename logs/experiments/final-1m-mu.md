# 실험: final-1m-mu

## 1. 사전등재 (실행 전)
세션: 2026-12-14-2248-final-check
- hypothesis: 증거 유지(keep_negative_evidence)·화면 덮음 REJECT 차단·clear_frames 3 적용 후, 손 낙하 약 1 m에서 마커 없는 낙하산(U)은 REJECT_GUIDE 팬 명령을 받고 마커 있는 낙하산(M)은 REJECT_GUIDE를 받지 않음.
- baseline: M
- comparison: U
- matched_inputs: 같은 낙하산·노출·설정, 순서 M, U, M, U, M, U, 명령 live_dock --config config/hardware-rpi-pca9685-4fan.yaml --actuator pca9685 --enable-output --seconds 20 --exposure-us 3000 --gain 8(팬 ON), 배경 학습 뒤 막대 없이 손으로 약 1 m에서 카메라 위쪽 근처로 놓음(위치·높이 지정 없음, 2108과 같음), 런 끝까지 줍지 않음, M 마커 노출, U 마커 덮음. 매회 학생 관찰과 자동 판정 후 다음 런. --stop-on-warning, M은 --stop-on-reject로 REJECT 명령 적용 전 차단.
- common_config: config/hardware-rpi-pca9685-4fan.yaml(one_edge_evaluable, ambiguity_clear_frames 3, keep_negative_evidence, reject_block_frame_filling, negative_evaluable_frames 8, accept [189, 91], reject [290, 120], 폐루프 상한 100) · tools.final_check 사전등록 리비전
- metric: 런별 REJECT_GUIDE·ACCEPT_GUIDE 프레임과 첫 시각, REJECT 구간 팬 명령 프레임과 target, frame_filling 프레임, 다물체 프레임, fault·종료 OFF, 학생 보고 착지·팬.
- acceptance: confirm 조건당 n=3. 런 유효: 20 Hz 기준, fault 없음, 종료 OFF, 시작 경고 없음, 낙하 1회만. M 3/3 REJECT_GUIDE 0(필수), U 3/3 REJECT_GUIDE 팬 명령(target [290, 120]) 1프레임 이상이면 확인. M ACCEPT는 보고만 함. 최소 처리 360프레임·물체 검출·20 Hz 로그 검사 PASS·명령 적용 일치 필수. 이상·무효는 자동 재시도 없이 중단 후 검토. REJECT > ACCEPT > SAFE_ACCEPT > 미판정 순으로 런 집계, 마커 검출 수 병기.
- stop: M에서 REJECT_GUIDE 1프레임이라도 나오면 즉시 중단. 다른 어긋남도 그 런에서 중단하고 보고. 상자 없이 팬 지속 회전, 이상 소음·냄새·연기, FAULT 시 Ctrl+C 후 플러그 분리. 시험 중단 후 원본 보존. 마커 노출 시 REJECT는 종료 코드 5로 무효여도 실패로 보고함.
- stage: confirm
- replicates: 3

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| m1 | M | logs/raw/final-1m-mu-m1.jsonl | {"modes": {"IDLE": 333, "SAFE_ACCEPT": 29, "VERIFY_MARK": 5, "ACCEPT_GUIDE": 14}, "pushes": 0, "close": [{"N": 0.0, "S": 0.0, "E": 0.0, "W": 0.0}], "problems": [], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "pca9685", "revision": "27821bd", "first_s": {"IDLE": 1.062, "SAFE_ACCEPT": 3.361, "VERIFY_MARK": 3.411, "ACCEPT_GUIDE": 4.062}, "targets": [], "multi": 16, "filling": 8, "markers": 18, "observation": "OK 안 팬 정상", "supplement": {"at": "2026-12-14T23:09:05+09:00", "original": {"modes": {"IDLE": 333, "SAFE_ACCEPT": 29, "VERIFY_MARK": 5, "ACCEPT_GUIDE": 14}, "pushes": 0, "close": [{"N": 0.0, "S": 0.0, "E": 0.0, "W": 0.0}], "problems": ["학생 관찰 확인 필요"], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "pca9685", "revision": "27821bd", "first_s": {"IDLE": 1.062, "SAFE_ACCEPT": 3.361, "VERIFY_MARK": 3.411, "ACCEPT_GUIDE": 4.062}, "targets": [], "multi": 16, "filling": 8, "markers": 18, "observation": "안"}, "input": "OK 안 팬 정상"}} | PASS |
| u1 | U | logs/raw/final-1m-mu-u1.jsonl | {"modes": {"IDLE": 305, "SAFE_ACCEPT": 44, "VERIFY_MARK": 17, "REJECT_GUIDE": 15}, "pushes": 15, "close": [{"N": 0.0, "S": 0.0, "E": 0.0, "W": 0.0}], "problems": [], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "pca9685", "revision": "27821bd+dirty", "first_s": {"IDLE": 1.059, "SAFE_ACCEPT": 4.109, "VERIFY_MARK": 4.159, "REJECT_GUIDE": 4.959}, "targets": [[290, 120]], "multi": 15, "filling": 0, "markers": 0, "observation": "OK 안 팬 정상", "supplement": {"at": "2026-12-14T23:11:09+09:00", "original": {"modes": {"IDLE": 305, "SAFE_ACCEPT": 44, "VERIFY_MARK": 17, "REJECT_GUIDE": 15}, "pushes": 15, "close": [{"N": 0.0, "S": 0.0, "E": 0.0, "W": 0.0}], "problems": ["학생 관찰 확인 필요"], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "pca9685", "revision": "27821bd+dirty", "first_s": {"IDLE": 1.059, "SAFE_ACCEPT": 4.109, "VERIFY_MARK": 4.159, "REJECT_GUIDE": 4.959}, "targets": [[290, 120]], "multi": 15, "filling": 0, "markers": 0, "observation": "안 SW"}, "input": "OK 안 팬 정상"}} | PASS |
| m2 | M | logs/raw/final-1m-mu-m2.jsonl | {"modes": {"IDLE": 271, "SAFE_ACCEPT": 95, "VERIFY_MARK": 9, "ACCEPT_GUIDE": 6}, "pushes": 0, "close": [{"N": 0.0, "S": 0.0, "E": 0.0, "W": 0.0}], "problems": [], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "pca9685", "revision": "27821bd+dirty", "first_s": {"IDLE": 1.061, "SAFE_ACCEPT": 3.122, "VERIFY_MARK": 3.169, "ACCEPT_GUIDE": 7.109}, "targets": [], "multi": 74, "filling": 2, "markers": 41, "observation": "OK 안 팬 정상", "supplement": {"at": "2026-12-14T23:13:00+09:00", "original": {"modes": {"IDLE": 271, "SAFE_ACCEPT": 95, "VERIFY_MARK": 9, "ACCEPT_GUIDE": 6}, "pushes": 0, "close": [{"N": 0.0, "S": 0.0, "E": 0.0, "W": 0.0}], "problems": ["학생 관찰 확인 필요"], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "pca9685", "revision": "27821bd+dirty", "first_s": {"IDLE": 1.061, "SAFE_ACCEPT": 3.122, "VERIFY_MARK": 3.169, "ACCEPT_GUIDE": 7.109}, "targets": [], "multi": 74, "filling": 2, "markers": 41, "observation": "안 NW"}, "input": "OK 안 팬 정상"}} | PASS |
| u2 | U | logs/raw/final-1m-mu-u2.jsonl | {"modes": {"IDLE": 334, "SAFE_ACCEPT": 25, "VERIFY_MARK": 6, "REJECT_GUIDE": 15}, "pushes": 15, "close": [{"N": 0.0, "S": 0.0, "E": 0.0, "W": 0.0}], "problems": ["학생 관찰 확인 필요"], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "pca9685", "revision": "27821bd+dirty", "first_s": {"IDLE": 1.063, "SAFE_ACCEPT": 3.209, "VERIFY_MARK": 3.259, "REJECT_GUIDE": 3.959}, "targets": [[290, 120]], "multi": 14, "filling": 3, "markers": 0, "observation": "안 W"} | VOID |
| u2r | U | logs/raw/final-1m-mu-u2r.jsonl | {"modes": {"IDLE": 25, "SAFE_ACCEPT": 348, "VERIFY_MARK": 6, "REJECT_GUIDE": 2}, "pushes": 2, "close": [{"N": 0.0, "S": 0.0, "E": 0.0, "W": 0.0}], "problems": [], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "pca9685", "revision": "27821bd+dirty", "first_s": {"IDLE": 1.062, "SAFE_ACCEPT": 2.312, "VERIFY_MARK": 2.362, "REJECT_GUIDE": 3.111}, "targets": [[290, 120]], "multi": 32, "filling": 306, "markers": 0, "observation": "OK 안 팬 정상", "supplement": {"at": "2026-12-14T23:18:58+09:00", "original": {"modes": {"IDLE": 25, "SAFE_ACCEPT": 348, "VERIFY_MARK": 6, "REJECT_GUIDE": 2}, "pushes": 2, "close": [{"N": 0.0, "S": 0.0, "E": 0.0, "W": 0.0}], "problems": ["학생 관찰 확인 필요"], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "pca9685", "revision": "27821bd+dirty", "first_s": {"IDLE": 1.062, "SAFE_ACCEPT": 2.312, "VERIFY_MARK": 2.362, "REJECT_GUIDE": 3.111}, "targets": [[290, 120]], "multi": 32, "filling": 306, "markers": 0, "observation": "안 중앙"}, "input": "OK 안 팬 정상"}} | PASS |
| m3 | M | logs/raw/final-1m-mu-m3.jsonl | {"modes": {"IDLE": 203, "SAFE_ACCEPT": 152, "VERIFY_MARK": 4, "ACCEPT_GUIDE": 22}, "pushes": 0, "close": [{"N": 0.0, "S": 0.0, "E": 0.0, "W": 0.0}], "problems": [], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "pca9685", "revision": "27821bd+dirty", "first_s": {"IDLE": 1.058, "SAFE_ACCEPT": 4.807, "VERIFY_MARK": 5.257, "ACCEPT_GUIDE": 7.206}, "targets": [], "multi": 132, "filling": 12, "markers": 91, "observation": "OK 안 팬 정상", "supplement": {"at": "2026-12-14T23:21:24+09:00", "original": {"modes": {"IDLE": 203, "SAFE_ACCEPT": 152, "VERIFY_MARK": 4, "ACCEPT_GUIDE": 22}, "pushes": 0, "close": [{"N": 0.0, "S": 0.0, "E": 0.0, "W": 0.0}], "problems": ["학생 관찰 확인 필요"], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "pca9685", "revision": "27821bd+dirty", "first_s": {"IDLE": 1.058, "SAFE_ACCEPT": 4.807, "VERIFY_MARK": 5.257, "ACCEPT_GUIDE": 7.206}, "targets": [], "multi": 132, "filling": 12, "markers": 91, "observation": "밖 W"}, "input": "OK 안 팬 정상"}} | PASS |
| u3 | U | logs/raw/final-1m-mu-u3.jsonl | {"modes": {"IDLE": 277, "SAFE_ACCEPT": 73, "VERIFY_MARK": 7, "REJECT_GUIDE": 24}, "pushes": 24, "close": [{"N": 0.0, "S": 0.0, "E": 0.0, "W": 0.0}], "problems": [], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "pca9685", "revision": "27821bd+dirty", "first_s": {"IDLE": 1.053, "SAFE_ACCEPT": 2.603, "VERIFY_MARK": 2.652, "REJECT_GUIDE": 4.002}, "targets": [[290, 120]], "multi": 43, "filling": 1, "markers": 0, "observation": "OK 안 팬상", "supplement": {"at": "2026-12-14T23:25:51+09:00", "original": {"modes": {"IDLE": 277, "SAFE_ACCEPT": 73, "VERIFY_MARK": 7, "REJECT_GUIDE": 24}, "pushes": 24, "close": [{"N": 0.0, "S": 0.0, "E": 0.0, "W": 0.0}], "problems": ["학생 관찰 확인 필요"], "source": {"camera": "imx708", "size": [320, 240], "fps_request": 20.0, "exposure_request_us": 3000, "gain_request": 8.0}, "actuator": "pca9685", "revision": "27821bd+dirty", "first_s": {"IDLE": 1.053, "SAFE_ACCEPT": 2.603, "VERIFY_MARK": 2.652, "REJECT_GUIDE": 4.002}, "targets": [[290, 120]], "multi": 43, "filling": 1, "markers": 0, "observation": "안"}, "input": "OK 안 팬상"}} | PASS |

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
