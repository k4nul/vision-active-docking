# 실험: center-release-confirm

## 1. 사전등재 (실행 전)
세션: 2026-12-14-2052-center-release-confirm
- hypothesis: 체감 카메라 바로 위 가운데에서 놓으면(막대는 위 가장자리 한쪽에서만 진입) 마커 있는 낙하산(M)은 ACCEPT_GUIDE만, 마커 없는 낙하산(U)은 REJECT_GUIDE만 받음.
- baseline: M: 같은 낙하산, 마커 노출. 2032 scout M 3/3 ACCEPT·REJECT 0.
- comparison: U: 같은 낙하산, 마커를 종이로 덮음. 2032 scout U 2/3 REJECT(실패 1회는 가장자리 쪽에서 들어 두 변 접촉).
- matched_inputs: 같은 낙하산·막대·노출·설정, 순서 M, U, M, U, M, U, 명령 live_dock --config config/hardware-rpi-pca9685-4fan.yaml --actuator pca9685 --enable-output --seconds 30 --exposure-us 3000 --gain 8, 실행 직후 화면 비움, background learned 뒤 진입, 체감 카메라 바로 위 가운데 약 1 m에서 막대(위 가장자리 방향에서만 진입)로 1–2 s 든 뒤 놓음, 착지 뒤 그대로 둠, 런마다 보고 후 에이전트 확인 뒤 다음 런.
- common_config: config/hardware-rpi-pca9685-4fan.yaml(one_edge_evaluable true, margin 40 px, negative_evaluable_frames 8, accept [189, 91], reject [290, 120], 폐루프 상한 100), 코드 c3ecb2e 이후 변경 없음.
- metric: 런별 ACCEPT_GUIDE·REJECT_GUIDE 프레임과 첫 시각, 판정 모드 팬 명령 프레임, REJECT push 목표, 든 구간 cx·cy와 edges_touched 분포, 화면 전체 전경(edges_touched 4) 발생, fault·종료 OFF, 학생 보고 착지·팬.
- acceptance: confirm 조건당 n=3. 런 유효: 20 Hz 기준 충족, fault 없음, 종료 OFF, 시작 경고 없음. M 3/3 ACCEPT_GUIDE 팬 명령 있고 REJECT_GUIDE 0, U 3/3 REJECT_GUIDE 팬 명령 있고 ACCEPT_GUIDE 0이면 가운데 놓기 운용에서 판정 분리 확인. 무효 런은 조건당 최대 2회 재시도.
- stop: M에서 REJECT_GUIDE 1프레임이라도 나오면 즉시 중단. 다른 어긋남도 그 런에서 중단하고 원인 보고. 상자 없이 팬 지속 회전, 이상 소음·냄새·연기, FAULT 시 Ctrl+C 후 플러그 분리.
- stage: confirm
- replicates: 3

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| m1 | M | logs/raw/20261214-205946-crc-m1-live-dock.jsonl | 학생: 안 중앙, 팬 돎. 로그: ACCEPT_GUIDE 29(첫 5.2 s, 팬 명령 29), REJECT_GUIDE 0, 든 구간 중앙값 (145, 111).\n | PASS |
| u1 | U | logs/raw/20261214-210159-crc-u1-live-dock.jsonl | 학생: 안 NW, 팬 안 돎. 로그: REJECT_GUIDE 0, ACCEPT_GUIDE 0, SAFE_ACCEPT 154. 물체 프레임 163 중 두 변 접촉 144(4.2 s 이후 bbox 약 [66, 82, 254, 158]로 오른쪽·아래 변 접촉, 폭 약 254 px), evaluable_raw 12, 다물체·ID 변경 반복. 물체가 화면에 약 8 s(3.3–11.4 s) 있었음. 첫 어긋남, 중단 기준에 따라 실험 중단.\n | PASS |

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
