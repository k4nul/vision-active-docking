# Handoff — 4팬(N/S/E/W) 벤치 모드 구현, HW-P0 스윕 4팬 모두 30%부터 회전
**브랜치** `hw/four-fan-bench` (← `codex/hw-p0-three-fan`) · **근거** `4976008`(4팬 벤치 모드·사전등재) 및 이번 종료 커밋임.
**상태** 배선 Pi → PCA9685(0x40) → MOSFET → 팬 4개, CH0=N·CH1=S·CH2=E·CH3=W(학생 결정 2026-12-13). 4팬은 벤치 도구에서만 동작하고 폐루프(`live_dock`)는 아직 3팬 코드이며 4팬 config를 거부함.
**갱신 시각** 2026-12-13 12:33 +0900 (`date` 실측).

## 확인한 내용
- F1 재결선 후 3팬 설정 스윕(11:26) readback 정상, 학생 구두 확인으로 회전함.
- 4팬 스윕(12:25, n=1): N/S/E/W 모두 readback 오차 ≤ 0.01, fault·WD 없음, 종료 시 OFF, 학생 관찰 30%부터 회전.
- 사용법: `python3 -m tools.pca_fan_sweep --config config/hardware-rpi-pca9685-4fan.yaml --channel N|S|E|W|ALL` 또는 `--combo N=40,W=40`. 실출력은 `--enable-output` + 학생이 ENABLE 입력.
- 이번 세션은 course_harness를 쓰지 않았고 런 등록이 없음(회의록에 명시).

## 다음 작업 시퀀스
1. (완료) 학생 회의록 검토 APPROVE 2026-12-13T12:36:44+09:00 기록됨.
2. 2단계 계획 보고·승인: 폐루프 제어 4팬 전환(`core/three_fan.py` 벡터 분배→N/S/E/W, `control`/`runtime`/`live_dock`, `fan_geometry`, `actuator_watchdog_check`, 문서 AGENTS.md §0 포함)을 course_harness 사전등재로 진행함.
3. 4팬 기동 최저 Duty를 정지 분리 격자(0 10 0 20 0 30 0)로 사전등재 후 학생이 실행함(관찰은 observation 칸에 기록).
4. 이어서 유지 Duty, 실물 Watchdog, 조합 시험을 별도 승인 후 진행함.
5. 카메라 camera_check 재시험(시작 구간 제외 기준 사전 지정)은 이전 handoff 항목으로 유지함.

## 확정 (재론 불요)
- 학생 결정: 4팬 N/S/E/W 복귀, 채널 매핑 CH0=N, CH1=S, CH2=E, CH3=W.
- 4팬 HW-P0 스윕 결과 승인(학생 "ㅇㅇ", 2026-12-13 12:33 이전, 정확한 시각 미확보).

## 미결 (결정할 사람)
- 학생: `hw/four-fan-bench`를 `codex/hw-p0-three-fan`에 병합할지, 3팬 config/코드 유지 여부.
- 학생: AI trailer 사용 여부, Pi 저장소 로컬 git identity(k4nul noreply) 설정 확인.
- 학생: camera_check 간격 판정 개선, 이전 세션 1512/1725 처리.

## 환경과 근거
- Pi 접속 `ssh pi@10.42.0.128`(노트북 공유 링크), 실출력은 `ssh -t`.
- 근거: `logs/raw/four-fan-bench-20261213-*.jsonl`, 회의록 `docs/meeting-notes/2026-12-13-1122-four-fan-bench.md`.
