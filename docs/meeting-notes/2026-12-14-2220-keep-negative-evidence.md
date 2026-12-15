# 회의록: 2026-12-14-2220-keep-negative-evidence

**Date**: 2026-12-14 · **세션**: [22:20]–[22:35]
**Status**: 검토 완료
**작성**: Claude Code · Claude Opus 5.5
**시작 커밋**: 8d353498f0b4e268fa6246bb22984ea9f40d41e1

## 진행
### [22:20] plan (agent)
목표: 손 같은 다른 물체가 잠깐씩 잡혀도 마커 없는 낙하산이 REJECT에 도달하게 하고, 화면을 덮는 비정상 물체에는 REJECT를 내지 않게 함. 마커 낙하산 REJECT 0 유지.
근거·결정: 2144 재생에서 해제 때 '마커 없음' 증거를 유지하고 clear_frames 3이면 U 6/8·M 0(탐색, 사전 등록 외), 화면 전체 전경에서 REJECT 약 22 s 유지 부작용. 학생 결정 "증거 유지 안전장치 구현 계획 올려".
변경(4팬 설정에서만 켬, 기본값은 지금 그대로):
1. DecisionEngine 옵션 keep_negative_evidence(기본 False): 모호성이 같은 트랙 ID에서 해제될 때 evaluable_count와 검증 시작 시각을 유지. 트랙 ID가 바뀌면 지금처럼 0부터(다른 물체일 수 있음). any_valid·accepted 규칙(마커가 한 번이라도 보이면 REJECT 금지)은 그대로.
2. Observation에 frame_filling 추가: 추적 blob이 ROI 세 변 이상에 닿거나 면적이 ROI의 50% 이상이면 참. 옵션 reject_block_frame_filling(기본 False)이 켜지면 그 프레임은 REJECT 대신 SAFE_ACCEPT("Frame-filling object; reject held"), 증거도 세지 않음.
3. 4팬 설정: ambiguity_clear_frames 3, keep_negative_evidence true, reject_block_frame_filling true(근거 주석). live_dock이 설정을 엔진에 전달, 로그에 frame_filling 기록.
4. 테스트: 기본값에서 기존 동작 불변, 같은 트랙에서 다물체 사이사이에도 증거가 쌓여 REJECT, 트랙 ID 변경 시 증거 초기화, 마커가 한 번이라도 보이면 REJECT 없음, frame_filling 프레임에서 REJECT 없음. pytest 전체.
5. 재생 확인(실물 전, 사전 기준): 2144와 같은 로그 세트에서 M 9런·보조 세트 REJECT 0, U 8런 중 5런 이상 REJECT, eoe u2의 화면 전체 전경 구간 REJECT 0. 못 미치면 멈추고 보고(트랙 ID 변경 때 증거 초기화로 2144 탐색값 6/8보다 낮아질 수 있음).
실험(재생 통과 뒤 에이전트가 사전 등록, 명령은 따로 줌): id keep-evidence-confirm, stage confirm, replicates 3. M, U, M, U, M, U, 팬 ON(live_dock --actuator pca9685 --enable-output, 종료 순서 수정 a6b517e 이후), 2108과 같은 손 낙하 약 1 m(막대 없음, 위치·높이 지정 없음), 런마다 보고 후 확인.
수용 기준: 런 유효는 20 Hz 기준·fault 없음·종료 OFF·시작 경고 없음. M 3/3 REJECT_GUIDE 0(필수, 1프레임이라도 나오면 즉시 중단). U 3/3 REJECT_GUIDE 팬 명령(target [290, 120]) 있음. M의 ACCEPT는 보고만 함(1 m 자유 낙하에서 검증 시간 전 끝날 수 있음, 2108).
범위 밖: 손 등 작은 물체 무시, 높은 낙하.
중단 기준: 기존 테스트 깨짐, 재생 기준 미달, M REJECT, 그 외 첫 어긋남. 상자 없이 팬 지속 회전, 이상 소음·냄새·연기, FAULT 시 Ctrl+C 후 플러그 분리.
학생 실행: 계획 승인, 런 6회(런마다 보고), 결과 승인. 에이전트는 팬 구동 명령을 실행하지 않음.


### [22:21] plan-approval (student)
APPROVE

### [22:29] decision (agent)
학생 결정: 팬 기류 부족(낙하산을 밀지 못함)은 하드웨어 한계로 마감함. HW-P1(팬 OFF·ON 착지 비교)·HW-P4(팬 제어 착지 오차)는 통과 시도 없이 한계로 문서화하고, 팬은 판정에 따라 맞는 방향 명령을 내는 것까지 검증함. 남은 순서: keep-evidence-confirm, 높은 낙하 M 안전 측정, HW-P5 판정 표, 문서 갱신.


### [22:34] result (agent)
결과(실물 런 전 일시 중단, 학생 지시 "세션 종료해도 될정도로").
코드 4397912: DecisionEngine keep_negative_evidence(같은 트랙 모호성 해제 때 마커 없음 증거·검증 시각 유지, 트랙 ID 변경 시 초기화, 마커 1회 인식 시 REJECT 금지 유지), Observation.frame_filling(세 변 이상 접촉 또는 면적 50% 이상) 프레임은 REJECT 보류·증거 미집계, 4팬 설정 ambiguity_clear_frames 20→3과 두 옵션 켬. 기본값 동작 불변.
테스트: 신규 7건, pytest 183 passed.
재생(사전 기준 통과): U 5/8 REJECT(rel u1 0.60 s/85, eoe u1 0.86 s/57, eoe u3 1.10 s/37, crc u1 0.80 s/2, msf u2 1.20 s/8), M 9런 REJECT 0, 마커 인식 로그 63개 REJECT 0, eoe u2 화면 전체 구간 REJECT 0. crc u1·msf u2는 REJECT 0.1·0.4 s로 짧음.
실물: keep-evidence-confirm(fd80f85 사전 등록) 런 0/6, 실행하지 않음. 이 세션을 닫으면 이 등록에는 런을 기록할 수 없으므로(하네스: 활성 세션 필요) 다음 세션에서 같은 계획으로 새 id 사전 등록 후 실행.
학생 결정(892cb45): 팬 기류 부족은 하드웨어 한계로 마감, HW-P1·HW-P4는 한계로 문서화.


### [22:35] result-approval (student)
APPROVE

## 결정 / 미결
계획·결과 승인과 별도 결정은 위 학생 기록을 참조함. 에이전트 가정은 승인으로 간주하지 않음.

## 프롬프트 기록
| # | 시각 | 프롬프트 (원문) |
|---|---|---|
| P1 | 미확보 | 승인했어 증거 유지 안전장치 구현 계획 올려\n |
| P2 | 미확보 | 이거 언제 까지 해야하지?\n |
| P3 | 미확보 | 아니 오늘끝내지 말고 끝까지 얼마나 남았냐고\n |
| P4 | 미확보 | 팬 문제는 한계로 마감하고 M1부터 진행해\n |
| P5 | 미확보 | 일단 여기까지 한 내용 저장해놔\n |
| P6 | 미확보 | 아니 세션 종료해도 될정도로\n |
| P7 | 미확보 | 승인했어 마감해\n |

원문은 대응 JSON의 body에 보존함. 표에서는 줄바꿈·파이프를 이스케이프함.
누락/compaction 여부: complete (학생 프롬프트 기록, 원래 입력 시각은 미확보).

## 논의 흐름
P3–P4: 학생이 전체 남은 작업 시간을 물어, 에이전트가 HW 단계 기준으로 남은 일을 정리. P5: 학생이 팬 문제를 한계로 마감하기로 결정해 HW-P1·P4 추가 시험이 빠짐. P7: 학생이 세션을 닫을 수 있는 상태로 저장을 요구, 에이전트가 활성 세션에서만 런 기록이 가능한 제약을 확인하고 다음 세션 재등록으로 기록.

## 규칙 개정 후보
중단 요청 시 열린 세션을 남기지 않고 결과·승인·마감까지 하고, 미실행 등록 실험은 다음 세션 재등록으로 handoff에 적음.

## 다음 할 일 · 관련 커밋
새 세션에서 같은 계획 재등록 후 확인 런, 높은 낙하 M 안전 측정, HW-P5 표, 문서 갱신.

## 학생 검토
{"at": "2026-12-14T22:37:16+09:00", "scope": "APPROVE"}
