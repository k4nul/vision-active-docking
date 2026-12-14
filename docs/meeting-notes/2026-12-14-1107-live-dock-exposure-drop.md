# 회의록: 2026-12-14-1107-live-dock-exposure-drop

**Date**: 2026-12-14 · **세션**: [11:07]–[11:41]
**Status**: Draft / 학생 검토 대기
**작성**: Claude Code · Claude Opus 5.5
**시작 커밋**: c94428f23cd1d6df3d9866adfea9e7bc64199b1e

## 진행
### [11:07] plan (agent)
목표: live_dock에 고정 노출·게인 옵션을 추가하고, 3 ms·게인 8로 4팬 폐루프 낙하 테스트(받기 3회, 밀어내기 3회)를 다시 함.
근거: 1100 세션 A1에서 live_dock이 자동 노출로 실행되어 마커 검출 0, 손·팔과 상자가 2물체로 잡혀 팬이 켜지지 않음. 1655에서 3 ms·게인 8이 놓은 뒤 마커 검출을 개선함. 학생 승인(채팅 "응 올려").
단계:
1. tools/live_dock.py에 --exposure-us, --gain 추가: camera_check와 같은 방식으로 open_source에 전달하고 로그 헤더 source에 요청값을 남김. 미지정 시 자동 노출 그대로. 다른 동작·한계값 변경 없음.
2. 테스트: synthetic 소스에 노출 지정 시 거부(기존 open_source 규칙), fake picamera로 요청값 전달 확인. 전체 pytest 통과. 노트북 없이 Pi에서 synthetic·fake 드라이런.
3. 사전등재(scout, 조건당 n=3) commit·push 후 ready.
4. 학생 실행: live_dock --config config/hardware-rpi-pca9685-4fan.yaml --actuator pca9685 --enable-output --seconds 20 --exposure-us 3000 --gain 8. 'background learned' 출력 전에는 상자·손을 화면 밖에 둠. 놓은 직후 손·팔을 화면 밖으로 뺌. 받기(마커 상자) 3회, 밀어내기(마커 가린 상자) 3회. 런마다 끝나자마자 캐노피 낙하 방위(8방위/중앙)만 채팅으로 보고, 에이전트가 즉시 기록.
5. 에이전트: 모드(ACCEPT_GUIDE/REJECT_GUIDE) 프레임 수, 팬 명령·readback, 마커 검출, fault·watchdog, 종료 OFF, 학생 방위를 표로 보고함.
검증: 런 유효 = fault·watchdog 없음, 종료 OFF, 해당 모드 1프레임 이상. 루프 실제 주기(A1 약 17.5 Hz로 check_log 20 Hz 기준 VOID)는 실제 측정값으로 check_log에 넣고 그대로 보고함. 방향 후보: 받기에서 중앙(카메라 위) 쪽, 밀어내기에서 화면 오른쪽(reject_target, 가정상 E쪽) 낙하가 3회 중 2회 이상. scout이므로 결론 근거로 쓰지 않음.
범위 밖: 출력 상한·제어 이득·판정 로직·설정 변경, 착지 mm 측정, HW-P1 비교.
중단 기준: 상자 없이 팬 지속 회전, 이상 소음·진동·냄새·연기, ACTUATOR FAULT·ALL-OFF FAILED 시 Ctrl+C 후 플러그 분리. 같은 조건에서 팬이 한 번도 안 켜진 런이 2회 연속이면 그 조건을 멈추고 보고함.
학생 실행: 계획 승인, 팬 전원, ENABLE, 낙하, 런별 즉시 보고, 결과 승인. 에이전트는 팬 구동 명령을 실행하지 않음.


### [11:09] plan-approval (student)
APPROVE

### [11:20] result (agent)
live_dock 4팬 3 ms·게인 8 --enable-output 20 s, 받기 3회·밀어내기 3회. 모든 런 약 20 Hz, fault·watchdog 없음, 종료 OFF. 6회 모두 팬 출력 0(ACCEPT_GUIDE·REJECT_GUIDE 0프레임).

| 런 | 마커 검출 프레임 | 팬 동작 | 주된 SAFE 사유 | 학생 낙하 방위 |
|---|---|---|---|---|
| A1 | 22 | 0 | 물체 여러 개 | E |
| A2 | 24 | 0 | 물체 여러 개 | W |
| A3 | 5 | 0 | 물체 여러 개 | S |
| R1 | 0 | 0 | 물체 여러 개 | NW |
| R2 | 0 | 0 | 물체 여러 개 | SW |
| R3 | 0 | 0 | 물체 여러 개 | NE |

판정: 런 유효 기준(해당 모드 1프레임 이상) 전 런 미충족, 결론 없음. 짧은 노출로 마커 검출은 생김(A1·A2). 낙하 중 object_count 2–4로 association_ambiguous가 켜져 SAFE_ACCEPT(팬 OFF)가 유지됨. 2026-12-13 14:14–14:35 live_dock 실물 런도 같은 사유로 팬 출력 0. 중단 기준(팬 미동작 2회 연속)에 A2 뒤 멈춰야 했으나 에이전트가 런별 확인 대기를 안내하지 않아 6회 연속 진행됨. 학생 방위는 바람 없는 낙하임. 여러 물체의 정체(캐노피 면·상자·손)는 live_dock이 영상을 저장하지 않아 미확인, 진단을 새 세션으로 분리함(학생 "응 진단해").


### [11:29] result-approval (student)
APPROVE

## 결정 / 미결
계획·결과 승인과 별도 결정은 위 학생 기록을 참조함. 에이전트 가정은 승인으로 간주하지 않음.

## 프롬프트 기록
| # | 시각 | 프롬프트 (원문) |
|---|---|---|
| P1 | 미확보 | 승인했어 |
| P2 | 미확보 | A1 E A2 W A3 S R1 NW R2 SW R3 NE |
| P3 | 미확보 | 응 진단해 |

원문은 대응 JSON의 body에 보존함. 표에서는 줄바꿈·파이프를 이스케이프함.
누락/compaction 여부: complete (이 세션 학생 프롬프트 3개 전부 기록, 원래 입력 시각은 미확보).

## 논의 흐름
P2: 학생이 6회를 한 번에 실행해 보고함. 계획의 중단 기준(팬 미동작 2회 연속)은 에이전트가 런별 확인 대기를 안내하지 않아 적용되지 않음. P3: 학생이 원인 진단을 승인함(학생 결정), 진단은 1120 세션으로 분리함.

## 규칙 개정 후보
중단 기준이 있는 실물 실험은 런마다 에이전트가 로그를 확인한 뒤 다음 런을 진행하도록 안내함.

## 다음 할 일 · 관련 커밋
1120 진단 결과에 따라 놓는 방법을 정하고 낙하 테스트를 다시 함.

## 학생 검토
null
