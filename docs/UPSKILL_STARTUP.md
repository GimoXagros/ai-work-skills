# 로컬 Codex 첫 실행 Upskill (Windows)

매일 지정 시각에 PC를 켜둘 필요 없이, 로컬 Codex의 처음 시작/재개한 세션에서 한 번만 실행하는 선택 기능입니다. [Codex SessionStart 훅](https://learn.chatgpt.com/docs/hooks#sessionstart)을 사용합니다.

## 설치 및 전환

안정적으로 보존할 Git 체크아웃, Python 3.10+, 정상 로그인된 로컬 Codex CLI가 필요합니다. [Windows CLI 설치 안내](CODEX_WINDOWS.md)를 먼저 확인하세요. 기존 Codex 자동 예약과 새 훅은 서로 다른 실행 경로여서 서로의 상태를 자동 판별하지 못합니다. 중복 방지를 위해 **이전 Upskill 예약을 일시 중지하고 한 PC에서만 활성화**합니다. 다른 컴퓨터의 예약을 임의로 끄거나 바꾸지 않습니다.

```powershell
git pull --ff-only
python -X utf8 install.py --startup-upskill --confirm-local-only
# 이미 스킬이 설치되어 있다면 아래 명령만
python -X utf8 setup_upskill.py --install --confirm-local-only
```

기존 `hooks.json`을 백업하고 기존 훅은 그대로 보존합니다. 중복 등록되지 않으며, 변경된 실행 파일은 새 버전 경로에 둡니다. 새로 등록한 **AIWorkSkills daily Upskill**의 명령을 Codex의 `/hooks`에서 검토하고 해당 훅만 신뢰 승인하세요. 승인 없이는 실행되지 않습니다. 신뢰 파일 복사, 우회 옵션, 관리자 권한, Windows 작업 스케줄러가 필요하지 않습니다.

## 실행과 한계

- 해당 Windows 사용자와 CODEX_HOME의 로컬 날짜 기준으로 첫 startup/resume에만 시작합니다. 자식 Upskill, 반복 재개, 압축, fork 또는 plan 모드에서는 추가 실행하지 않습니다.
- 첫 세션에서 비동기 훅을 호출합니다. 동일 날짜의 동시 실행을 방지하고 실패해도 같은 날 반복 호출하지 않습니다. 앱을 열기만 하고 로컬 세션을 시작하지 않은 경우, 또는 실행 중 세션을 닫은 경우 완료가 보장되지는 않습니다.
- 최초 실행 때 직전 24시간의 허가된 범위에서 분석하고, 기존 스킬과 중복 없는 결함 및 개선안을 한국어로 요약합니다. 무인 실행은 읽기 전용으로 제한되어 있습니다. 변경 적용, 커밋·푸시·승인·설정 변경은 별도 승인된 일반 Codex 작업에서 진행합니다. 모델 사용량은 발생합니다. 사용자가 열람을 허락하지 않은 대화나 접근 제한 기록은 수집하지 않습니다.
- 출력은 사용자 CODEX_HOME의 `ai-work-skills-upskill/runs/<현지 날짜>/`에 있는 `status.json` 및 성공 시 `report.md`로 확인합니다. 저장소로 자동 복사하거나 전송하지 않습니다. 완료가 확인되지 않은 started/failed 상태는 성공이 아닙니다.
- `python install.py`만 실행하면 이 훅을 설치하거나 갱신하지 않습니다. 저장소 업데이트 후 훅 코드 변경을 적용하려면 설치 옵션을 다시 실행하고 새 명령을 신뢰 승인하세요.

```powershell
python -X utf8 setup_upskill.py --status
# 해제 (로그는 남김)
python -X utf8 setup_upskill.py --remove
```

실제 Windows 신뢰 승인과 첫 실행을 한 번 검증한 뒤 이전 시간 기반 예약을 계속 중지할지 결정하세요. 이전 예약에서 수행되던 자동 수정·원격 반영과 새 무인 읽기 전용 분석은 동일한 권한이 아닙니다.
