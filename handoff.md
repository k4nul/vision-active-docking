# Handoff — 4팬 폐루프 가상 검증 완료
**브랜치** `hw/four-fan-bench` · **갱신 시각** 2026-12-13 12:48 +0900 (실측).
**근거** 가상 검증 사전등재 `22eef7f`, `logs/experiments/four-fan-closed-loop-virtual.md`, 이번 세션 회의록.

## 확인한 내용
- `config/hardware-rpi-pca9685-4fan.yaml`을 선택하면 N/S/E/W 벡터 제어, live_dock, watchdog 경로를 사용함. CH0=N·CH1=S·CH2=E·CH3=W, 최대 85%, timeout 300 ms, readback ON임.
- 합성 영상과 가상 PCA에서 기존 3팬과 4팬 각 n=1, 기록 45 프레임 중 비영 적용 36회씩, 두 로그 PASS, 종료 OFF 확인함. 가상 watchdog 252.9 ms, 전체 pytest 106 passed임.
- 후보 PUSH 방향과 실제 풍향의 일치, 기동·유지 Duty, 실물 watchdog과 폐루프 성능은 미검증임. 이전 실물 HW-P0 탐색 n=1에서는 4팬 모두 30%에서 회전 관찰함.
- 노트북의 기존 카메라 세션 JSON 편집을 보존함. 원격 push는 노트북의 별도 worktree를 사용함.

## 다음 작업 시퀀스
1. 4팬 기동 최저 Duty 계획 승인 후 정지 분리 격자 0 10 0 20 0 30 0을 course_harness로 사전등재·commit·push하고 ready를 확인함. 학생이 현장에서 실행하고 observation에 기록함.
2. 결과 승인 후 유지 Duty 계획을 별도 승인받고 진행함.
3. 실물 watchdog 계획을 별도 승인받고 진행함.
4. 조합 시험 계획을 별도 승인받고 진행함.
5. camera_check 재시험의 시작 구간 제외 기준을 사전 지정하고 기존 미결을 처리함.

## 확정 (재론 불요)
- 학생 결정(2026-12-13): 4팬 복귀 및 CH0=N·CH1=S·CH2=E·CH3=W.
- 학생 승인(2026-12-13 12:46:15 KST, Harness): 4팬 폐루프 가상 검증 결과.

## 미결 (결정할 사람)
- 학생: 브랜치 병합, 3팬 코드·설정 유지, Assisted-by 사용 여부.
- 학생: camera_check 간격 판정 개선 및 이전 세션 1512/1725 처리.
