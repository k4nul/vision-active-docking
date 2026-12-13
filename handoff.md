# Handoff — 4팬 기동 Duty 격자 탐색 완료
**브랜치** hw/four-fan-bench · **갱신 시각** 2026-12-13 13:03 +0900 (실측).
**근거** 사전등재 0f6369c, logs/experiments/four-fan-start-duty-grid.md, logs/raw/20261213-125831-four-fan-start-duty-grid.jsonl.

## 확인한 내용
- 학생이 N/S/E/W 각 팬의 0/10/0/20/0/30/0% 스윕을 1회 실행함. 학생 채팅 관찰에서 각 0%에서 정지, 10·20·30%에서 네 팬 모두 회전함. 로그 observation은 공란임.
- 28단계 1120 tick PASS, 최장 단계 내 시간 간격 50.20 ms, 최대 readback 오차 0.01%p, 비대상 0%, fault·watchdog 만료 0건, 종료 OFF임. 실제 PWM 196.89 Hz임.
- 10%는 최초 양의 시험 격자임. 정확한 기동 Duty와 유지 Duty는 미측정임.
- 4팬 폐루프 가상 검증 완료 상태임. 4팬 설정 config/hardware-rpi-pca9685-4fan.yaml, CH0=N·CH1=S·CH2=E·CH3=W임. 실제 PUSH 방향과 폐루프 성능은 미검증임.
- 노트북의 카메라 세션 JSON 편집을 보존함. Push는 노트북 별도 worktree 사용함.

## 다음 작업 시퀀스
1. 4팬 유지 Duty 시험 계획을 별도 승인받고 사전등재한 뒤 현장에서 학생이 실행함.
2. 실물 Watchdog 시험을 별도 승인받고 진행함.
3. 조합 시험을 별도 승인받고 진행함.
4. camera_check 재시험의 시작 구간 제외 기준을 사전 지정하고 기존 미결을 처리함.

## 확정 (재론 불요)
- 학생 결정(2026-12-13): 4팬 복귀 및 CH0=N·CH1=S·CH2=E·CH3=W.
- 학생 승인: 4팬 기동 Duty 탐색 결과를 Harness에 기록함.

## 미결 (결정할 사람)
- 학생: 브랜치 병합, 3팬 코드·설정 유지, Assisted-by 사용 여부.
- 학생: camera_check 간격 판정 및 이전 세션 1512/1725 처리.
