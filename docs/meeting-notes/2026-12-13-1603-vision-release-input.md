# 회의록: 2026-12-13-1603-vision-release-input

**Date**: 2026-12-13 · **세션**: [16:03]–[16:51]
**Status**: 검토 완료
**작성**: Claude Code · Claude Opus 5.5
**시작 커밋**: 68784db1bc77d4dd3cf1211a38c1a785ca887f2d

## 진행
### [16:03] plan (agent)
목표: 시연용 비전 전용 경로에서 자동 놓기 감지를 명시적 놓기 확인 입력으로 대체함. 손에 든 동안 마커로 목적지를 판정하고, 놓기 입력 뒤 같은 대상의 위치만 추적해 가상 유도 명령을 계산함. 실물 팬 출력은 없음.
단계:
1. core/presentation.py에서 영상 크기/중심 변화 기반 자동 FALLING 판정을 결정 경로에서 제거함. 놓기 입력 전에는 어떤 영상 변화에도 PRESENTED와 가상 OFF를 유지함.
2. tracker에 release(timestamp) 입력을 추가함. PRESENTED로 잠금되기 전 입력은 무시하고 로그에 남김. 잠금 뒤 입력부터 FALLING으로 전환함.
3. 놓기 뒤 위치는 같은 ID 마커 검출, 없으면 마지막 검출 후 0.35초 이내 optical flow로 얻음. 다른 ID·복수 마커·위치 불명·stale 프레임은 즉시 OFF 후 WAITING_CLEAR로 복귀함. 놓기 뒤 추적 시간 상한을 두어 초과 시 OFF로 마침.
4. tools/presentation_dry_run.py에 입력 경로를 추가함. 실시간은 터미널 Enter 또는 --show 창의 Space, 재생은 --release-frame N. 로그에 release 입력 시각/프레임과 무시 여부를 기록함. actuator none 고정, applied는 항상 0.
검증:
- 단위 테스트: 잠금 전 입력 무시, 입력 전 크기 증가·중심 이동이 있어도 OFF(153511 오판정 재현 조건), 입력 뒤 같은 ID 위치로 가상 명령 계산, 다른 ID·분실·stale에서 OFF, 전 구간 applied 0. 기존 pytest 전체 통과.
- 저장 영상 재생: 144446은 handoff의 손 분리 프레임 172, 153511은 PNG 육안 확인한 손 분리 프레임에 --release-frame을 줌(153511 프레임 번호는 가정으로 기록). 입력 전 가상 비영 0, 입력 뒤 추적 유지 프레임 수와 가상 비영 프레임 수, 분실 시점을 보고함. check_log PASS 확인.
- 학생 실물 카메라 확인(scout, n=3): 팬 전원 OFF, actuator none 상태에서 학생이 물체를 들고 판정 표시 확인 후 놓는 순간 Enter. 결과는 탐색 근거로만 사용함.
범위 밖: 실물 팬 출력, 실물 폐루프, 유도 성능 주장, 마커 없는 blob 추적 추가, 기존 live_dock 경로 및 방향 시험 증거 변경.
학생 실행: 계획 승인, 실물 카메라 dry run 실행(팬 전원 OFF), 결과 승인. 에이전트는 카메라·팬 실물 명령을 실행하지 않음.


### [16:08] plan-approval (student)
APPROVE

### [16:12] incident (agent)
저장 영상 재생 2건(144446 release-frame 172, 153511 release-frame 184)을 사전등재 커밋 전에 실행함. 1548과 달리 이번 세션에는 재생 사전등재가 없으므로 이 재생은 진단 참고 자료로만 남기며 실험 결론 근거로 쓰지 않음. 로그는 logs/raw/20261213-161051-release-replay-144446.jsonl, logs/raw/20261213-161103-release-replay-153511.jsonl로 보존함(check_log 20 Hz PASS 2건). 153511의 손 분리 프레임 184는 PNG 육안 판단에 의한 가정임.


### [16:36] result (agent)
코드: 자동 놓기 판정을 제거하고 명시적 release 입력(실시간 Enter/--show Space, 재생 --release-frame)으로 대체함. 놓기 후 추적 상한 3.0초, 입력 불가 실시간 실행 거부. pytest 123 passed.

저장 영상 재생(사전등재 전 실행, 진단 참고만): 153511 release-frame 184(가정)에서 놓기 전 PRESENTED 12프레임 가상 0, 놓기 후 FALLING 7프레임 가상 비영 7, 191 LOST(마커 흐림 후 193부터 화면 이탈). 144446은 170 잠금 직후 171 LOST로 release-frame 172 무시됨. check_log PASS 2건.

실물 카메라 scout(팬 전원 OFF, actuator none, 20 Hz, applied 비영 0, check_log PASS 9건):
| 런 | 조건 | PRESENTED 프레임(가상 비영) | release 입력 | FALLING |
|---|---|---|---|---|
| scout-1~3 | live-fan-off | 98(0)/91(0)/73(0) | 0건(실행 방식 미확인) | 0 |
| scout-4~6 | live-fan-off-no-enter | 6(0)/68(0)/39(0) | 0건(학생 확인: Enter 안 누름) | 0 |
| scout-7~9 | live-fan-off-enter | 47(0)/37(0)/50(0) | 수신 4건, 모두 LOST 뒤 도착해 ignored | 0 |

판정: 사전등재 acceptance 미충족(FAIL). 놓기 전 가상 OFF와 applied 0은 전 런에서 유지됨. scout-9의 LOST 직전 마커 이동량은 프레임당 1→6→14→29→51 px로 가속하여 실제 낙하로 보이며, 놓기 후 추적 가능 구간이 약 4~6프레임(0.2~0.3초)으로 사람의 Enter 입력보다 짧음. 놓을 때 Enter 방식은 현 구성에서 사용 불가로 판단함. 다음은 놓기 후 가시 시간 실측을 별도 세션으로 계획함.


### [16:37] result-approval (student)
APPROVE

## 결정 / 미결
계획·결과 승인과 별도 결정은 위 학생 기록을 참조함. 에이전트 가정은 승인으로 간주하지 않음.

## 프롬프트 기록
| # | 시각 | 프롬프트 (원문) |
|---|---|---|
| P1 | 미확보 | 지금 codex 가 작업하다 토큰량이 바닥이 났어 codex가 작업을 하던걸 이어서 마무리해놔 |
| P2 | 미확보 | ㅇㅇ |
| P3 | 미확보 | 했어 |
| P4 | 미확보 | log: /home/pi/vision-active-docking-hwp0/captures/hw/20261213-161740-presentation-dry-run.jsonl log: /home/pi/vision-active-docking-hwp0/captures/hw/20261213-161845-presentation-dry-run.jsonl log: /home/pi/vision-active-docking-hwp0/captures/hw/20261213-161930-presentation-dry-run.jsonl |
| P5 | 미확보 | 했어 |
| P6 | 미확보 | [질문 응답] Enter는 안 눌렀음 |
| P7 | 미확보 | 했어 |
| P8 | 미확보 | ㅇㅇ 실측 계획 올려 |

원문은 대응 JSON의 body에 보존함. 표에서는 줄바꿈·파이프를 이스케이프함.
누락/compaction 여부: complete

## 논의 흐름
P1(학생): Codex 중단 작업 이어받기 요청 → 에이전트가 1548 기록 푸시 상태를 확인하고 handoff 2단계 계획을 제안함. 이 프롬프트가 없었다면 Codex 세션 마무리 확인 없이 정지 상태였음. P2(학생) 계획 작성 승인 → 명시적 Enter 방식 계획. P6(학생 질문 응답 'Enter는 안 눌렀음') → scout 4~6의 원인을 코드 결함이 아닌 미입력으로 확정함. 이 응답이 없었다면 picamera 환경의 입력 결함 가설을 계속 추적했을 것임. scout 7~9 분석(에이전트): 놓기 후 가시 구간이 사람 입력보다 짧음을 발견하고 가시 시간 실측을 제안, P8(학생)이 승인함. 원래 입력 시각은 대화 도구에서 확보하지 못해 전부 미확보로 둠.

## 규칙 개정 후보
실물 확인 실행 전 학생이 해야 할 입력(키 등)을 실행 안내 첫 줄에 별도로 강조함. 사전등재 전 재생 실행 금지를 에이전트 체크리스트에 둠(이번 세션에서 재생 2건을 사전등재 전에 실행해 진단 참고로만 기록함).

## 다음 할 일 · 관련 커밋
2026-12-13-1637-release-visibility-window 실측 결과에 따라 장치 구성 변경 계획을 세움. 관련 커밋 63c75de, 805e728, 90ce02e, 8ef6def, 5c5e6f4, 5dc8969.

## 학생 검토
{"at": "2026-12-13T16:53:41+09:00", "scope": "APPROVE"}
