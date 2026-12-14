# 회의록: 2026-12-14-1947-closed-loop-full-duty

**Date**: 2026-12-14 · **세션**: [19:47]–[19:58]
**Status**: 검토 완료
**작성**: Claude Code · Claude Opus 5.5
**시작 커밋**: 2fe63d7f96d8dbfce8c177c015153a832e2f7f22

## 진행
### [19:47] plan (agent)
목표: live_dock 4팬 폐루프에서 팬 명령 상한을 85%에서 100%로 올려 낙하 지점 기류를 최대로 함. 3팬 경로와 다른 안전 장치(타임아웃 0.3 s, readback 검증, fault 래치, fine_limit 55%)는 유지.
근거·결정: 학생 지시(2026-12-14 채팅 "폐루프 상한 100% 계획 올려"). 1859·1916 세션에서 85%는 카메라 위 기류 없음, 100%는 약간, 팬 직접 5 V 연결과 모듈 경유 100%가 비슷해 하드웨어 출력은 최대(학생 육안). 팬 교체 불가(학생). 100%는 5 V 팬의 정격 전압 그대로임. 기존 '폐루프 상한 85% 유지' 확정 항목을 학생이 이번에 바꿈.
변경:
1. core/actuator.py ActuatorConfig에 closed_loop_full_duty(기본 False) 추가. 켜지면 4팬 레이아웃(four_fan_bench)에서만 max_duty 100 허용. 3팬 F1–F3 계약은 85 유지.
2. core/three_fan.py VectorControlConfig에 allow_full_duty(기본 False) 추가. 켜지면 max_duty와 near/mid/far 후보 듀티 상한 100, 아니면 85 그대로. fine_limit 55 불변.
3. core/hw_config.py: actuators.closed_loop_full_duty를 읽어 두 설정에 전달.
4. config/hardware-rpi-pca9685-4fan.yaml: max_duty_percent 100, closed_loop_full_duty true, candidate_duty [50, 85, 100](85 이하에서 효과 없어 중간·원거리 단계를 올림), 주석에 근거 세션. 3팬·docking 설정 불변.
5. 테스트: 플래그 없이 85 초과 거부, 3팬 계약 85 유지, 4팬 설정 로드 시 100, 원거리에서 allocate가 100까지 냄, synthetic·fake PCA9685로 live_dock 100% 명령에서 fault 없음. 기존 테스트 중 4팬 설정 85를 단언하는 2곳(test_full_duty·test_hw_tools)은 이번 결정에 맞게 100으로 갱신하고 결과에 명시.
6. 학생 실행 1회(선택이지만 추천): live_dock ON 들기(놓지 않음) 약 10 s, 상자를 목표에서 먼 화면 가장자리 쪽에 들어 100% 명령 유도, 끝난 뒤 MOSFET 모듈과 팬을 손등으로 만져 뜨거운지 보고.
검증: pytest 전체, 설정 로드 값, 로그에서 명령=readback 100·fault 없음·종료 OFF, 학생 발열 보고.
범위 밖: 팬 배치·조준 변경, fan_geometry, 낙하 시험, PWM 주파수.
중단 기준: 기존 3팬·안전 테스트가 깨지면 멈추고 보고. 실물 시 이상 소음·냄새·연기·모듈이 뜨거움 시 Ctrl+C 후 플러그 분리.
학생 실행: 계획 승인, 단계 6 실행과 발열 보고, 결과 승인.


### [19:55] plan-approval (student)
APPROVE

### [19:57] result (agent)
결과.
코드(4ceddf4): ActuatorConfig.closed_loop_full_duty, VectorControlConfig.allow_full_duty(4팬만, 3팬은 85 유지·플래그 시 거부), hw_config 전달, 4팬 설정 max_duty_percent 100·closed_loop_full_duty true·candidate_duty [50, 85, 100]. fine_limit 55, 타임아웃 0.3 s, readback 검증 불변.
계획 외 변경 2건: pca_fan_sweep는 --allow-full-duty 없이는 설정 상한과 무관하게 85% 상한 유지(벤치 규칙 보존). actuator_watchdog_check는 상한 100%일 때 101%가 FanDuty 범위 검사에서 먼저 막혀 fault 래치 시험이 FAIL하므로 이 점검만 99% 상한으로 수행.
테스트: pytest 166 passed(기존 161 + 신규 5). 85를 단언하던 기존 테스트 3곳(test_full_duty 기본 상한, test_hw_tools 4팬 설정 로드, test_three_fan 할당 상한)을 100 또는 cfg.control.max_duty로 갱신. 가짜 보드 워치독 점검 PASS.
절차 이탈: 학생의 첫 "승인했어 진행해"(19:49) 시점에 plan-approval이 기록되지 않았는데 에이전트가 확인 없이 코드 작업·커밋을 함. push 단계에서 발견, 학생 재승인 19:55:01 기록 후 push.
실물 1회(logs/raw/20261214-195605-fullduty-hold-live-dock.jsonl, 리비전 4ceddf4+dirty, dirty는 세션 기록 파일): 30 s, 프레임 581, 모드 IDLE 276·ACCEPT_GUIDE 206·SAFE_ACCEPT 84·VERIFY_MARK 15. 최대 명령 100%(E 단독, 113프레임, 7.1 s 구간), 명령과 적용값 불일치 0, fault 없음, 종료 출력 모두 0. 학생 보고: 팬 돎, 모듈·팬 발열 없음(촉감).
판정: 4팬 폐루프 100% 동작 확인(n=1, 들기만 함, 낙하 효과는 미검증).


### [19:58] result-approval (student)
APPROVE

## 결정 / 미결
계획·결과 승인과 별도 결정은 위 학생 기록을 참조함. 에이전트 가정은 승인으로 간주하지 않음.

## 프롬프트 기록
| # | 시각 | 프롬프트 (원문) |
|---|---|---|
| P1 | 미확보 | 승인했어 진행해\n |
| P2 | 미확보 | 승인했어 팬 돌았고 발열 없어\n |
| P3 | 미확보 | 승인했어 휴지 시험 다시 계획 올려\n |

원문은 대응 JSON의 body에 보존함. 표에서는 줄바꿈·파이프를 이스케이프함.
누락/compaction 여부: complete (학생 프롬프트 기록, 원래 입력 시각은 미확보).

## 논의 흐름
P1(승인했어 진행해): plan-approval이 기록되지 않은 상태에서 에이전트가 확인 없이 코드 작업을 진행함, push 훅이 막아 발견, 학생 재승인 후 push. 이 이탈이 없었다면 승인 뒤에 코드가 작성됐을 것. P2: 학생이 팬 구동·발열 없음을 보고해 실물 판정 근거가 됨.

## 규칙 개정 후보
학생이 승인했다고 하면 작업 전에 세션 이벤트에서 plan-approval을 확인함.

## 다음 할 일 · 관련 커밋
휴지 풍향 시험 재계획 제출.

## 학생 검토
{"at": "2026-12-14T20:53:12+09:00", "scope": "APPROVE"}
