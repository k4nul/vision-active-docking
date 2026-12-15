# 실험: hwp0-3fan-software-safety-20261212

## 1. 사전등재 (실행 전)
세션: 2026-12-12-1524-hw-p0-three-fan
- hypothesis: 실물PCA9685구동경로에서명령차단/명령timeout/잘못된Duty/정상종료가모든출력을OFF로설정함.
- baseline: 개별팬구동과정지/무간섭관찰을먼저확인하고 전체16채널OFF상태에서시작함.
- comparison: 기존 actuator_watchdog_check를선택팬F1에서시행하고,학생이실제회전과timeout후정지를관찰함. 첫실패에서중단함.
- matched_inputs: 같은Pi/드라이버/팬/공급/검증리비전,채널F1=0 및미사용CH3–15OFF를유지함.
- common_config: 시험Duty50%,max85%,명령timeout300ms,후보PWM200Hz,SWwatchdog스레드period10ms임.모든실물실행과ENABLE입력은학생이수행함.
- metric: 미enable차단,enabled50%readback,명령중단후OFF지연,재enable없이출력억제,86%입력거부,장애latch,종료후OFF와학생의정지관찰을기록함.내부검사OFF지연한계는기존도구의400ms를사용하며이를300ms실측이라고표시하지않음.
- acceptance: 기존도구모든검사와16채널OFF읽기,학생의실제정지관찰을충족한항목만PASS로표시함. 프로세스사망/Pi장애독립차단과열/전압안전은별도미검증임.
- stop: 최초FAIL/FAULT,실제정지실패·예상외회전·냄새·열·합선에서즉시외부팬전원차단하고원인을진단함.통합구동은선행검증과별도학생승인후에진행함.
- stage: diagnostic
- replicates: 1

## 2. 실행 기록
| 런 | 조건 | 로그 | 실제 적용값 | 무결성 |
|---|---|---|---|---|

## 3. 결과
미판정 — 결과 승인 전

## 4. 다음
실패/VOID를 삭제하지 않음.
