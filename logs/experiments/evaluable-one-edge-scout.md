# 실험: evaluable-one-edge-scout

## 1. 사전등재 (실행 전)
세션: 2026-12-14-2032-evaluable-one-edge
- hypothesis: 4팬 설정의 한 변 접촉 평가(one_edge_evaluable) 적용 후, 마커 없는 낙하산(U)은 REJECT_GUIDE 팬 명령에 도달하고 마커 있는 낙하산(M)은 ACCEPT_GUIDE만 받고 REJECT_GUIDE를 받지 않음.
- baseline: 2004 세션 scout(조건 완화 전): M 3/3 ACCEPT, U 0/3 REJECT. 2019 U 1회 재생(조건 완화 전 로그)에서 새 조건 적용 시 REJECT_GUIDE 4.85 s, 40프레임.
- comparison: M(마커 노출)과 U(같은 낙하산, 마커를 종이로 덮음) 교대. 명령 live_dock --config config/hardware-rpi-pca9685-4fan.yaml --actuator pca9685 --enable-output --seconds 30 --exposure-us 3000 --gain 8.
- matched_inputs: 같은 낙하산·막대·노출·설정, 순서 M, U, M, U, M, U, 실행 직후 화면 비움, background learned 뒤 진입, 체감 카메라 바로 위 약 1 m에서 막대로 1–2 s 든 뒤 놓음, 착지 뒤 그대로 둠.
- common_config: config/hardware-rpi-pca9685-4fan.yaml(one_edge_evaluable true, margin 40 px, negative_evaluable_frames 8, accept [189, 91], reject [290, 120], 폐루프 상한 100), 세션 2026-12-14-2032 코드.
- metric: 런별 ACCEPT_GUIDE·REJECT_GUIDE 프레임 수와 첫 시각, 판정 모드에서 팬 명령 프레임 수, REJECT 구간 push 방향, evaluable_raw·edges_touched 분포, 학생 보고 착지 안·밖과 팬 구동, fault·종료 OFF.
- acceptance: scout 조건당 n=3. 런 유효: 20 Hz 기준 충족, fault 없음, 종료 OFF, 시작 경고 없음. M 3/3 ACCEPT_GUIDE 팬 명령 있고 REJECT_GUIDE 0, U 3/3 REJECT_GUIDE 팬 명령 있고 ACCEPT_GUIDE 0이면 판정 분리 관찰로 보고(scout, 확정 아님).
- stop: M에서 REJECT_GUIDE 1프레임이라도 나오면 즉시 중단. 그 외 첫 어긋남에서 중단하고 보고. 무효 런은 조건당 최대 2회 재시도. 상자 없이 팬 지속 회전, 이상 소음·냄새·연기, FAULT 시 Ctrl+C 후 플러그 분리.
- stage: scout
- replicates: 3

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| m1 | M | logs/raw/20261214-203916-eoe-m1-live-dock.jsonl | 학생: 밖 N, 팬 돎. 로그: ACCEPT_GUIDE 49(첫 3.05 s, 팬 명령 49), REJECT_GUIDE 0.\n | PASS |
| u1 | U | logs/raw/20261214-204139-eoe-u1-live-dock.jsonl | 학생: 안 중앙, 팬 돎. 로그: REJECT_GUIDE 45(첫 2.55 s, 팬 명령 45, target [290, 120]), ACCEPT_GUIDE 0.\n | PASS |
| m2 | M | logs/raw/20261214-204343-eoe-m2-live-dock.jsonl | 학생: 안 N, 팬 돎. 로그: ACCEPT_GUIDE 192(첫 7.9 s, 팬 명령 181), REJECT_GUIDE 0.\n | PASS |
| u2 | U | logs/raw/20261214-204529-eoe-u2-live-dock.jsonl | 학생: 밖 N, 팬 안 돎. 로그: REJECT_GUIDE 0, ACCEPT_GUIDE 0, SAFE_ACCEPT 522. 든 구간 bbox가 위·오른쪽 두 변 접촉(cx 약 220, 학생 체감 위치가 오른쪽 가장자리 쪽), 다물체 SAFE 반복. 6.85 s 이후 화면 전체가 전경(320x240)으로 런 끝까지 유지. 첫 어긋남.\n | PASS |
| m3 | M | logs/raw/20261214-204706-eoe-m3-live-dock.jsonl | 학생 보고 N3(M3로 해석): 중앙, 팬 돎. 첫 어긋남(U2) 뒤 실행. 로그: ACCEPT_GUIDE 58(첫 1.85 s, 팬 명령 50), REJECT_GUIDE 0.\n | PASS |
| u3 | U | logs/raw/20261214-204806-eoe-u3-live-dock.jsonl | 학생: 안 N, 팬 돎. 첫 어긋남(U2) 뒤 실행. 로그: REJECT_GUIDE 35(첫 6.0 s, 팬 명령 35, target [290, 120]), ACCEPT_GUIDE 0.\n | PASS |

## 3. 결과
scout 결론(확정 아님): M 3/3 ACCEPT_GUIDE·REJECT_GUIDE 0, U 2/3 REJECT_GUIDE(U2는 두 변 접촉과 화면 전체 전경으로 판정 보류). U 3/3 기준 미충족. 첫 어긋남 뒤 M3·U3 실행은 중단 기준 이탈. 학생 결정: 조건 유지, 가운데에서 놓기로 운용.


## 4. 다음
실패/VOID를 삭제하지 않음.
