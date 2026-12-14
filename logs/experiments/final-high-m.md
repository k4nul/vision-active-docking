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

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
