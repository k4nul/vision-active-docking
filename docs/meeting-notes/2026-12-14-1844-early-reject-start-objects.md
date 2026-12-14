# 회의록: 2026-12-14-1844-early-reject-start-objects

**Date**: 2026-12-14 · **세션**: [18:44]–[18:48]
**Status**: 검토 완료
**작성**: Claude Code · Claude Opus 5.5
**시작 커밋**: a5b2126c161bcf57ea76bf2137b1571e240d1526

## 진행
### [18:44] plan (agent)
목표: 받기용 마커 상자가 마커를 읽히기 전 REJECT_GUIDE로 판정되는 조기 REJECT를 막되, 실제 비허용 물체의 REJECT 시점은 바꾸지 않음.
근거(에이전트, 로그 재생 66개, 2026-12-13·14): 마커 상자의 잘못된 REJECT는 143745 1회뿐임. 이 런은 배경 학습 직후 첫 프레임부터 상자가 화면에 있었고(i16), 마커가 1.9 s 뒤에야 읽혀 0.40 s에 REJECT 24프레임이 남. 배경 학습 뒤 상자를 넣는 절차(1738부터) 이후 런은 잘못된 REJECT 0, 마커 없는 평가 프레임 0. 의도된 REJECT는 124222(1212 R1)·140501(세로 막대)뿐임. a안(판정 시간 연장)은 낙하 0.3–0.5 s 안의 실제 REJECT를 늦추거나 없앨 수 있어 추천하지 않음.
변경(b안): DecisionEngine이 배경 학습 직후 첫 관측에서 보인 트랙 ID를 기억하고, 그 ID는 REJECT 대신 SAFE_ACCEPT(팬 OFF, 사유 'Present at start; reject blocked')로 둠. 마커가 보이면 ACCEPT는 그대로 가능. 이후 새로 들어온 물체는 기존과 같음. live_dock은 첫 프레임에 물체가 있으면 'object present at start: keep the area empty during background learning' 경고를 한 번 출력함. 한계 상수·설정 변경 없음.
단계:
1. 실패 테스트 추가: (a) 첫 관측부터 있던 마커 없는 물체는 REJECT 안 됨, (b) 그 물체가 마커를 보이면 ACCEPT, (c) 빈 화면 뒤 들어온 마커 없는 물체는 기존처럼 REJECT. 수정 전 (a) 실패 확인.
2. core/decision.py와 tools/live_dock.py 수정, pytest 전체 통과(현재 158).
3. 로그 재생: 143745 REJECT 24→0 기대, 124222·140501 REJECT 프레임 수 불변 확인(양성 대조), 나머지 런 판정 변화 보고.
4. 커밋(ctrl: ...), push.
범위 밖: 실물 구동, verify_ms·negative_evaluable_frames 등 설정 변경.
중단 기준: 기존 테스트가 깨지거나 124222·140501 REJECT가 달라지면 멈추고 보고.
학생 실행: 계획 승인, 결과 승인. 이 계획은 하드웨어를 구동하지 않음.


### [18:45] plan-approval (student)
APPROVE

### [18:46] result (agent)
결과(코드 bd93f7d, 하드웨어 구동 없음).
구현 변경(계획 대비): 첫 관측 물체 REJECT 금지를 DecisionEngine 옵션 block_reject_for_start_objects(기본 False)로 두고 live_dock에서만 켬. 기본값으로 켜면 첫 프레임부터 물체가 있는 기존 단위 테스트 다수가 REJECT를 기대해 깨지므로, 동작은 계획과 같게 유지하며 기존 테스트 의미를 보존함(에이전트 판단).
1. 테스트 3개 추가. 수정 전 실행 시 3개 실패(옵션 미존재 TypeError 포함), 수정 후 통과.
2. core/decision.py: 첫 관측의 트랙 ID를 start_ids에 기록(reset 후에도 유지), 옵션이 켜지면 그 ID는 REJECT 대신 SAFE_ACCEPT "Present at start; reject blocked". tools/live_dock.py: 옵션 켬, 첫 프레임 물체 시 경고 출력·로그 warning 기록. pytest 161 통과(158 + 3). synthetic 소스 3 s 실행으로 live_dock 경고 출력·로그 정상 확인.
3. 로그 재생 66개(옵션 끔/켬): 바뀐 런은 143745 1개(REJECT 24 → 0, 첫 프레임부터 물체). 의도된 REJECT 124222 2 → 2, 140501 129 → 129(양성 대조, 140501은 당시 코드라 기록 0과 다르나 끔/켬 동일).
판정: 조기 REJECT 유일 사례 제거, 의도된 REJECT 불변. 실물 확인 없음.
남은 위험: 시작부터 화면에 있던 비허용 물체는 REJECT되지 않음(팬 OFF 쪽).


### [18:47] result-approval (student)
APPROVE

## 결정 / 미결
계획·결과 승인과 별도 결정은 위 학생 기록을 참조함. 에이전트 가정은 승인으로 간주하지 않음.

## 프롬프트 기록
| # | 시각 | 프롬프트 (원문) |
|---|---|---|
| P1 | 미확보 | 승인했어 진행해\n |
| P2 | 미확보 | 승인했어 ON 확인 시험 계획 올려\n |

원문은 대응 JSON의 body에 보존함. 표에서는 줄바꿈·파이프를 이스케이프함.
누락/compaction 여부: complete (학생 프롬프트 3개 기록, 원래 입력 시각은 미확보).

## 논의 흐름
P1: 학생이 계획 승인과 진행 지시. 구현 중 기본 동작 변경이 기존 테스트 의미를 깨므로 에이전트가 옵션으로 구현을 바꾸고 결과에 명시함. P3: 결과 승인 후 실물 ON 확인 계획 제출 지시.

## 규칙 개정 후보
계획한 구현이 기존 테스트 의미를 바꾸면 동작은 유지하고 범위를 좁힌 구현을 택하고 결과에 명시함.

## 다음 할 일 · 관련 커밋
실물 ON 확인 계획 제출.

## 학생 검토
{"at": "2026-12-14T19:20:29+09:00", "scope": "APPROVE"}
