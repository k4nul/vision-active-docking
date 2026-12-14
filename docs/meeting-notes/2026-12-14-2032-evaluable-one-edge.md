# 회의록: 2026-12-14-2032-evaluable-one-edge

**Date**: 2026-12-14 · **세션**: [20:32]–[20:50]
**Status**: 검토 완료
**작성**: Claude Code · Claude Opus 5.5
**시작 커밋**: 4ba946ca47dd4140aa14586343305207c20a225d

## 진행
### [20:32] plan (agent)
목표: 위를 보는 카메라에서 마커 없는 낙하산이 REJECT_GUIDE(밖으로 미는 팬 명령)에 도달하게 evaluable 조건을 완화하고, 마커 있는 낙하산을 REJECT하지 않는지 실물로 확인함.
근거·결정: 2019 세션 U 1회에서 든 구간 전부 위 가장자리 접촉(막대), 완전 포함 프레임 0(n=1). 학생 결정 "조건 완화로 가자". 위험: 마커가 화면 밖 부분에 있는 마커 낙하산을 REJECT할 수 있음(최악 오류), 그래서 M REJECT 0을 필수 기준으로 둠.
변경(4팬 설정에서만, 기본값은 지금 그대로):
1. VisionConfig에 one_edge_evaluable(기본 False)과 one_edge_center_margin_px(기본 40) 추가. 켜지면 evaluable = 마커 검출기 있음 · 면적 ≥ min_evaluable_area · sharpness 조건 · (완전 포함 또는 ROI 네 변 중 정확히 한 변만 닿고 blob 중심이 모든 변에서 margin 이상 안쪽). 두 변 이상 닿거나 화면을 덮은 blob은 지금처럼 평가 불가.
2. config/hardware-rpi-pca9685-4fan.yaml에 one_edge_evaluable: true, one_edge_center_margin_px: 40(근거 주석). 3팬·기본 설정 불변.
3. 로그: evaluable_raw는 새 조건 결과, 기존 완전 포함은 fully_visible로 계속 기록, 접촉 변 수(edges_touched) 추가.
4. 테스트: 기본값에서 기존 동작 불변, 한 변 접촉·중심 안쪽이면 평가 가능, 두 변 접촉·중심이 가장자리 가까우면 불가, 마커가 보이면 여전히 ACCEPT. pytest 전체.
5. 재생 확인: logs/raw/20261214-202845-rel-u1 로그의 bbox로 새 조건을 계산해 DecisionEngine을 재생, REJECT_GUIDE 도달 여부와 시각 보고(실물 전 사전 점검, 도달 못 하면 멈추고 보고).
실험(사전 등록, 계획 승인과 코드 확인 뒤 에이전트가 등록하고 명령을 따로 줌): id evaluable-one-edge-scout, stage scout, replicates 3. M(마커), U(같은 낙하산 마커 덮음) 순서 M, U, M, U, M, U, 2004와 같은 명령·절차(약 1 m, 막대로 1–2 s 들고 놓기, 배경 학습 뒤 진입).
수용 기준: 런 유효는 2004와 같음(20 Hz, fault 없음, 종료 OFF, 시작 경고 없음). M 3/3 ACCEPT_GUIDE 팬 명령 있고 REJECT_GUIDE 0, U 3/3 REJECT_GUIDE 팬 명령(reject_target [290, 120] 쪽 push) 있고 ACCEPT_GUIDE 0. M에서 REJECT_GUIDE가 1프레임이라도 나오면 즉시 중단(설정 되돌림 검토). 다른 어긋남도 첫 어긋남에서 멈추고 보고.
범위 밖: 막대 영역 잘라내기, 팬 배치·방향, 낙하 높이 변경.
중단 기준: 상자 없이 팬 지속 회전, 이상 소음·냄새·연기, FAULT 시 Ctrl+C 후 플러그 분리. 기존 테스트가 깨지면 멈춤.
학생 실행: 계획 승인, 런 6회와 런마다 착지·팬 보고, 결과 승인. 에이전트는 팬 구동 명령을 실행하지 않음.


### [20:34] plan-approval (student)
APPROVE

### [20:49] result (agent)
결과. 코드 c3ecb2e(one_edge_evaluable, 4팬 설정만 켬, pytest 173). 실물 전 재생: 2019 U 로그에서 옛 조건 재생은 실제 로그와 1프레임 차이(양성 대조), 새 조건은 REJECT_GUIDE 4.85 s부터 40프레임. M 로그는 bbox가 없어 재생 불가.
실험 evaluable-one-edge-scout(6080667 사전 등록, 6265234 런 기록, 6런 무결성 PASS, fault 없음, 종료 OFF, 시작 경고 없음):
M1 ACCEPT 49·REJECT 0 / U1 REJECT 45(2.55 s)·ACCEPT 0 / M2 ACCEPT 192·REJECT 0 / U2 REJECT 0·ACCEPT 0(팬 안 돎) / M3 ACCEPT 58·REJECT 0 / U3 REJECT 35(6.0 s)·ACCEPT 0. REJECT 팬 명령은 모두 target [290, 120].
판정(사전 기준): M 3/3 ACCEPT·REJECT 0으로 안전 기준 충족. U 2/3 REJECT로 U 3/3 기준 미충족. 첫 어긋남 U2 이후 M3·U3가 실행되어 중단 기준 이탈(학생이 6회를 한 번에 진행), 두 런은 기록하되 판정 근거는 U1·U2까지로 봄.
U2 원인(로그): 든 위치가 오른쪽 가장자리 쪽(cx 약 220)이라 bbox가 위·오른쪽 두 변에 닿아 평가 불가, 다물체 SAFE 반복. 6.85 s부터 런 끝까지 화면 전체가 하나의 전경(320x240)으로 잡힘, 원인 미확인(착지물이 카메라를 덮었거나 조명 변화로 추정).


### [20:50] result-approval (student)
APPROVE

## 결정 / 미결
계획·결과 승인과 별도 결정은 위 학생 기록을 참조함. 에이전트 가정은 승인으로 간주하지 않음.

## 프롬프트 기록
| # | 시각 | 프롬프트 (원문) |
|---|---|---|
| P1 | 미확보 | 승인했어 조건 완화로 가자 계획 올려\n |
| P2 | 미확보 | M1 밖 N 팬 돎 U1 안 중앙 팬 돎 M2 안 N 팬 돎 U2 밖 N 팬 안돎 N3 중앙 팬 돎 U3 안 N 팬 돎\n |
| P3 | 미확보 | 승인했어 지금 상태로 두고 가운데에서 놓기로 가자\n |

원문은 대응 JSON의 body에 보존함. 표에서는 줄바꿈·파이프를 이스케이프함.
누락/compaction 여부: complete (학생 프롬프트 기록, 원래 입력 시각은 미확보).

## 논의 흐름
P1: 학생이 조건 완화를 선택, 에이전트가 M REJECT 0을 즉시 중단 기준으로 둠. P3: 학생이 6런을 한 번에 진행해 첫 어긋남(U2) 뒤 2런이 실행됨. P4: 학생이 두 변 허용 대신 가운데에서 놓기 운용을 선택해 오판 위험을 늘리지 않음.

## 규칙 개정 후보
런 명령을 줄 때 런마다 보고하고 다음 런 전에 확인받도록 요청함.

## 다음 할 일 · 관련 커밋
가운데 놓기 운용, 필요 시 재확인 런. U2 화면 전체 전경 원인은 반복 시 조사.

## 학생 검토
{"at": "2026-12-14T20:53:22+09:00", "scope": "APPROVE"}
