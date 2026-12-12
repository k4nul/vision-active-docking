# Handoff — HW-P0 단독 팬 50% 격리 확인 완료
**브랜치** `codex/hw-p0-three-fan` · **근거** `f41d83b`(사전등재), `47946eb`(런·결과) 및 이번 종료 기록 커밋임.
**상태** F1/F2/F3 단독 50% 1초에서 선택 팬만 회전하고 종료 후 정지함을 n=1 진단으로 확인함. HW-P0 전체 판정은 미완료임.
**갱신 시각** 2026-12-12 23:48 +0900 (`date` 실측).

## 확인한 내용
- Pi 보드를 교체(이전 보드 CSI 불량)하고 Raspberry Pi OS Lite 64-bit Bookworm으로 재설치함. 복제본 `~/vision-active-docking-hwp0`를 백업에서 복원 후 ff-only pull함.
- 무구동 검증: pytest 97 passed, integration_dry_run rc=0, camera_check 20.01 fps PASS, PCA9685 0x40 ACK·16채널 0%를 확인함(근거 로그 아님).
- 단독 팬 시험 3런: 선택 채널 readback 50%, 다른 두 팬 채널 0%, 종료 후 16채널 0%, 학생이 선택 팬만 회전·전체 정지를 보고함.
- 펄스 중 CH3–CH15, 소음·열·냄새·공급 전압은 NOT VERIFIED임. check_log는 3런 모두 VOID(단계 이벤트 형식)임.
- 로그의 operator 입력이 비어 있어 물리 관찰 근거는 세션 프롬프트 기록임.

## 다음 작업 시퀀스
1. 학생이 이번 회의록과 세션 기록을 검토하고 `review`로 검토 범위를 기록함.
2. 학생이 9d576b7의 85% 상한 검사 삭제를 유지할지 복원할지 결정함.
3. 새 세션에서 F2/F3 기동 Duty와 세 팬 유지 Duty 진단을 사전등재하고, 학생이 `--ask` 관찰을 로그에 직접 입력하며 실행함.
4. 실물 timeout·Watchdog·종료·미사용 채널 OFF를 확인함.
5. 별도 승인 후 조합(동시) 시험을 진행함.

## 확정 (재론 불요)
- 학생 계획 승인 2026-12-12T23:13:06+09:00, 결과 승인 2026-12-12T23:48:17+09:00 기록됨.
- 채널 매핑 CH0=F1, CH1=F2, CH2=F3이며 각 단독 50% 명령은 해당 팬에만 적용됨(n=1 진단).
- 소프트웨어 최대 85%(YAML), command timeout 300ms를 유지함.

## 미결 (결정할 사람)
- 학생: 85% 상한 검사 삭제(9d576b7) 처리, AI 표기 trailer 사용 여부(§7.3/§9).
- 학생: 열린 이전 세션 2026-12-12-1512-three-fan-migration, 2026-12-12-1725-fan1-full-duty 처리.
- 학생: 회의록 검토, 열·전압·OE 관찰, 다음 실험 확증 기준.

## 환경과 근거
- Pi 접속은 노트북 공유 링크 `ssh pi@10.42.0.128`임(`rpi-docking` 별칭과 podman ROS 환경 없음).
- 근거: `logs/experiments/hwp0-single-fan-50-20261212.*`, `logs/raw/hwp0-single-fan-20261212-*`.
- 세션 기록: `docs/workflow/sessions/2026-12-12-2310-hwp0-single-fan.json`.
