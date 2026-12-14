# 실험: marker-size-freefall

## 1. 사전등재 (실행 전)
세션: 2026-12-14-2108-marker-size-freefall
- hypothesis: 자유 낙하에서 마커 인식률은 물체 크기(면적)에 따라 달라지며, 인식률이 90% 이상으로 안정되는 최소 크기 A*가 있고, 마커 없는 낙하(U)에서도 A* 이상·화면 안 프레임이 8개 이상 생김.
- baseline: M: 마커 노출 낙하산 자유 낙하 5회.
- comparison: U: 같은 낙하산 마커 덮음, 자유 낙하 3회.
- matched_inputs: 같은 낙하산·노출·설정, 명령 live_dock --config config/hardware-rpi-pca9685-4fan.yaml --actuator none --seconds 20 --exposure-us 3000 --gain 8(팬 출력 없음), 배경 학습 뒤 막대 없이 손으로 학생이 안전하게 닿는 가장 높은 곳에서 카메라 위쪽 근처로 놓음, 위치·높이는 맞추지 않고 대략 높이만 보고, 런마다 보고 후 에이전트 확인 뒤 다음 런.
- common_config: config/hardware-rpi-pca9685-4fan.yaml(one_edge_evaluable true, min_evaluable_area 600, negative_evaluable_frames 8), 코드 c3ecb2e 이후 변경 없음.
- metric: M: 화면 안(접촉 변 0·1) 프레임의 면적 구간별 marker_valid 비율, bbox 짧은 변, 600 px 이상·화면 안·마커 미인식 프레임 수. U: 런별 A* 이상·화면 안 프레임 수, 판정 모드. 학생 보고 대략 높이.
- acceptance: diagnostic. A* = 그 이상 모든 구간 인식률 90% 이상인 가장 작은 면적(M 5런 합산, 구간당 프레임 5 미만이면 표시). U 3런 모두 A* 이상·화면 안 8프레임 이상이면 크기 기준 조건으로 자유 낙하 REJECT 가능으로 보고. 런 유효: 20 Hz 기준, 시작 경고 없음, 낙하 물체 1프레임 이상.
- stop: 낙하산이 카메라·배선에 세게 부딪힐 위험이면 높이를 낮춤. 다른 물체가 화면에 남으면 다시 시작. 무효 런은 조건당 최대 2회 재시도.
- stage: diagnostic
- replicates: 5

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|
| m1 | M | logs/raw/20261214-211655-msf-m1-live-dock.jsonl | 학생: 높이 약 1 m, 착지 안. 로그: 손으로 든 구간 약 4.75–12.2 s(면적 약 5,000 px, 화면 안), 놓은 뒤 약 0.5 s 만에 화면 전체로 커짐. 화면 안 단일 물체 프레임 마커 인식: 1,500–3,000 0/3, 3,000–5,000 4/7, 5,000–8,000 120/123, 8,000–12,000 1/1. 면적 600 이상·화면 안·마커 미인식 9프레임(대부분 화면에 막 들어올 때).\n | PASS |

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
