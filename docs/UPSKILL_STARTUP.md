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
- 설치 시 improve-system 지침을 실행기와 함께 버전별로 보관합니다. 매일 실행기가 관리 스킬의 폴더명과 선언 이름을 대조하고 같은 이름의 중복을 확인합니다. 파일 내용이나 실제 로드 여부는 별도 확인이 필요합니다.
- 로컬 logs_2.sqlite를 읽기 전용으로 열어 직전 24시간의 codex_hook_timing 표본을 집계합니다. 전체 호출 통계와 다를 수 있습니다. 로그 접근이 불가능하면 통계는 null로 남습니다.
- 지침과 집계만 분석 입력으로 전달합니다. 대화 원문과 외부 커넥터 기록을 분석하지 않으므로 사용자 교정이나 반복 질문은 판단할 수 없습니다. 모델 사용량이 발생하며 제안은 자동 적용되지 않습니다.
- 출력은 사용자 CODEX_HOME의 `ai-work-skills-upskill/runs/<현지 날짜>/`에 있는 `status.json`, 집계 파일 `evidence.json` 및 성공 시 `report.md`로 확인합니다. 저장소로 자동 복사하거나 전송하지 않습니다. 완료가 확인되지 않은 started/failed 상태는 성공이 아닙니다.
- `python install.py`만 실행하면 이 훅을 설치하거나 갱신하지 않습니다. 저장소 업데이트 후 훅 코드 변경을 적용하려면 설치 옵션을 다시 실행하고 새 명령을 신뢰 승인하세요.

```powershell
python -X utf8 setup_upskill.py --status
# 해제 (로그는 남김)
python -X utf8 setup_upskill.py --remove
```

실제 Windows 신뢰 승인과 첫 실행을 한 번 검증한 뒤 이전 시간 기반 예약을 계속 중지할지 결정하세요. 이전 예약에서 수행되던 자동 수정·원격 반영과 새 무인 읽기 전용 분석은 동일한 권한이 아닙니다.

## 설정 변경 후 다시 확인하기

`python verify_hook_trust.py`로 새 프로세스가 읽은 승인 상태와 Ponytail·ECC의 최근 24시간 실행 표본을 확인합니다. 이 명령은 설정을 바꾸거나 분석을 시작하지 않습니다.

- 승인 상태와 실행 결과를 따로 확인합니다. `modified`이면 설치된 명령을 검토하고 해당 훅만 다시 승인합니다. 이미 보고서가 있는 날에는 승인 후에도 자동 분석을 반복하지 않습니다.
- 24시간 합계에는 설정 변경 전 기록도 포함됩니다. 마지막 표본 시각이 변경 전이면 새 표본이 필요합니다. 변경 후 성공한 훅은 과거 실패만으로 재설치하지 않습니다.
- 같은 플러그인의 같은 이벤트가 성공 표본 없이 서로 다른 두 대화 이상에서 실패하면 `repeated failures across threads`로 표시합니다. 설정 변경 후에도 이 조건이 이어질 때 실행 환경과 오류를 조사합니다. 다른 이벤트의 성공은 이전 실패를 해제하지 않습니다.
- 중복 이름이 나오면 폴더별로 원본과 백업을 구별합니다. 사용 중인 원본을 확인한 뒤 백업만 스킬 검색 경로 밖으로 옮기고 보관합니다.
