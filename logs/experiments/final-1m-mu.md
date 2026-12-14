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

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
