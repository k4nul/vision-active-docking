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

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
