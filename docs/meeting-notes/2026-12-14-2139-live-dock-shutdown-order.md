# 회의록: 2026-12-14-2139-live-dock-shutdown-order

**Date**: 2026-12-14 · **세션**: [21:39]–[21:44]
**Status**: 검토 완료
**작성**: Claude Code · Claude Opus 5.5
**시작 커밋**: b88e6f81dcf273573ead244d55b627c0dd73ce6f

## 진행
### [21:39] plan (agent)
목표: live_dock이 어떤 예외로 끝나도 팬 출력이 반드시 OFF가 되게 종료 순서를 고침. 판정·제어 동작은 바꾸지 않음.
근거: 2108 무효 런 2에서 낙하산이 카메라 위로 떨어진 뒤 로그가 close·summary 없이 끊기고 커널에 imx708_stop_streaming 실패가 남음. tools/live_dock.py finally가 source.close()를 먼저 부르고 예외를 잡지 않아, 팬 ON 런이었다면 actuator.close()가 실행되지 않아 마지막 듀티가 PCA9685에 남을 수 있음(하드웨어 워치독 없음). 학생 결정 "종료 순서 수정 계획 올려".
변경:
1. tools/live_dock.py finally: actuator.close()와 close 기록을 가장 먼저 실행(지금처럼 실패 시 ALL-OFF FAILED 경고), 그다음 source.close()를 try로 감싸 실패해도 오류를 로그에 남기고 계속, 마지막으로 summary·log.close()는 항상 실행.
2. 메인 루프의 예상하지 못한 예외(카메라 읽기 오류 등)도 잡아서 오류 기록({"type": "error"})과 종료 코드 4를 남기고 위 종료 경로로 감. 예외 내용은 터미널에 출력.
3. 다른 하드웨어 도구 점검: pca_fan_sweep·actuator_watchdog_check는 이미 actuator.close()를 먼저 부름(코드 확인), 변경 없음. 결과에 명시.
4. 테스트: 가짜 카메라 소스가 (a) 읽기 중 예외, (b) close에서 예외, (c) 둘 다를 낼 때, 팬 명령이 0이 아닌 상태에서도 종료 후 가짜 PCA9685 네 채널이 모두 0이고 로그에 close·summary가 남는지. 기존 pytest 전체.
검증: pytest, 합성 영상 fake 실행에서 기존과 같은 판정 순서. 실물 팬 시험은 하지 않음(가짜 보드로 검증, 필요하면 학생 결정으로 별도).
범위 밖: 모호성 규칙, 판정 조건, 하드웨어 워치독.
중단 기준: 기존 테스트가 깨지면 멈추고 보고.
학생 실행: 계획 승인, 결과 승인. 장치 구동 없음.


### [21:39] plan-approval (student)
APPROVE

### [21:43] result (agent)
결과. 코드 커밋(hw: turn live_dock fan outputs off before closing the camera).
변경: tools/live_dock.py finally에서 actuator.close()·close 기록을 먼저, 그다음 bus.close()와 source.close()를 각자 try로 감싸 실패를 error 기록으로 남김, summary·log.close는 항상 실행. 메인 루프의 예상 밖 예외는 traceback 출력·error(stage loop) 기록·종료 코드 4.
다른 도구: pca_fan_sweep·actuator_watchdog_check는 이미 actuator.close()를 먼저 부름(코드 확인), 변경 없음.
테스트 tests/test_live_dock_shutdown.py 3건(카메라 읽기 실패, 닫기 실패, 둘 다): 팬이 돌던 상태(force-target ACCEPT, 가짜 PCA9685)에서 종료 후 네 채널 0, close 기록 0, summary exit_code 4, error 단계 기록 확인. 새 코드 3/3 통과, 옛 코드 3/3 실패(음성 대조). 옛 코드 닫기 실패 재현에서 종료 후 듀티 N 0·S 51·E 0·W 86으로 남음(가짜 보드, 결함 실재 확인). 읽기 실패만인 경우 옛 코드도 OFF였음(닫기가 성공해서).
pytest 176 passed. 합성 영상 fake 실행 45프레임 판정·명령 순서 수정 전후 동일.
실물 팬 시험 없음(계획대로).


### [21:43] result-approval (student)
APPROVE

## 결정 / 미결
계획·결과 승인과 별도 결정은 위 학생 기록을 참조함. 에이전트 가정은 승인으로 간주하지 않음.

## 프롬프트 기록
| # | 시각 | 프롬프트 (원문) |
|---|---|---|
| P1 | 미확보 | 승인했어 종료 순서 수정 계획 올려\n |
| P2 | 미확보 | 승인했어 보류 규칙 검토 계획 올려\n |

원문은 대응 JSON의 body에 보존함. 표에서는 줄바꿈·파이프를 이스케이프함.
누락/compaction 여부: complete (학생 프롬프트 기록, 원래 입력 시각은 미확보).

## 논의 흐름
P1: 학생이 측정 결과 승인과 함께 안전 수정을 먼저 선택해, 팬 ON 런 재개 전에 결함이 제거됨.

## 규칙 개정 후보
안전 수정은 옛 코드에서 결함을 재현하는 음성 대조 테스트와 함께 넣음.

## 다음 할 일 · 관련 커밋
다물체 보류 규칙 재생 비교.

## 학생 검토
{"at": "2026-12-14T22:37:09+09:00", "scope": "APPROVE"}
