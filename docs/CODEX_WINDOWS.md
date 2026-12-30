# Windows에서 독립 Codex CLI와 훅 설정하기

Windows x64, Git, Python 3.11 이상과 Codex 로그인이 필요합니다. 아래 예시는 기본 사용자 폴더를 사용합니다. 사용자 지정 CODEX_HOME을 쓴다면 같은 경로를 모든 단계에 적용합니다. ZIP은 계속 사용할 폴더에 풀고 그 폴더에서 PowerShell을 엽니다. 플러그인 마켓플레이스가 이 경로를 참조합니다.

HyperFrames 검사에서 파일 심볼릭 링크 생성이 `EPERM`으로 실패하면 [개발자 모드 설정과 검사 방법](HYPERFRAMES.md)을 참고합니다. 일반 스킬 설치에는 이 설정이 필요하지 않습니다.

## 새 PC 설치

```powershell
python -X utf8 install.py
python -X utf8 setup_tools.py
python -X utf8 setup_integrations.py --install --user-path
. "$env:USERPROFILE\.codex\toolchains\ai-work-skills-env.ps1"
python -X utf8 setup_local_cli.py
$localCLI = "$env:USERPROFILE\.codex\toolchains\ai-work-skills-cli\Codex-Local.cmd"
& $localCLI --version
```

설치기는 전용 폴더에 무결성 값이 고정된 Codex CLI 0.180.0을 설치합니다. 새 PowerShell에서는 환경 파일과 `$localCLI` 변수를 다시 불러옵니다. 기존 앱의 CLI가 없는 PC에서도 플러그인 설치에 이 실행 파일을 사용할 수 있도록 아래 명령으로 현재 창에서만 경로를 지정합니다.

```powershell
$cliDir = Split-Path $localCLI
$digest = (Get-FileHash ./tools/cli/package-lock.json -Algorithm SHA256).Hash.Substring(0, 16).ToLowerInvariant()
$cliBin = Get-Item (Join-Path $cliDir "$digest/node_modules/@openai/codex-win32-x64/vendor/x86_64-pc-windows-msvc/bin/codex.exe") -ErrorAction Stop
$env:Path = $cliBin.DirectoryName + ';' + $env:Path
& $localCLI login status
```

로그인이 필요하면 `& $localCLI login`을 실행합니다. 기존 PC의 인증 파일이나 훅 신뢰 기록을 복사하지 않습니다.

## 기존 PC에서 독립 CLI만 업데이트

이 체크아웃의 루트에서 아래 명령을 실행합니다. 기존 버전 폴더는 보존되며 새 창에서 `Codex-Local.cmd`를 사용하면 0.180.0이 실행됩니다. 이미 실행 중인 프로세스와 앱 내장 CLI는 별도로 관리됩니다.

```powershell
python -X utf8 setup_local_cli.py
$localCLI = "$env:USERPROFILE\.codex\toolchains\ai-work-skills-cli\Codex-Local.cmd"
& $localCLI --version
python -X utf8 verify_hook_trust.py
```

[첫 세션 Upskill](UPSKILL_STARTUP.md)을 사용 중이면 훅 명령에 이전 CLI의 절대 경로가 남을 수 있습니다. 기본 프로필은 기존 예약이 중지된 것을 확인한 뒤 `python -X utf8 setup_upskill.py --install --confirm-local-only`로 갱신합니다. 별도로 수정한 프로필은 기존 실행기와 프롬프트를 보존한 채 CLI 경로만 갱신하세요. 변경된 명령을 새 CLI의 `/hooks`에서 검토·승인하고 다시 신뢰 상태를 확인합니다. 이미 완료된 당일 보고서는 유지됩니다.

### 2026-12-24 Windows x64 검증 결과

- 독립 CLI 0.180.0의 새 프로세스에서 관리 스킬 80개를 모두 발견했습니다. 로드 오류는 없었고 ECC·Ponytail·Superpowers·HyperFrames·Claude-Mem 플러그인 5개가 활성화됐습니다. 각 스킬의 개별 기능 전체는 검증 범위에서 제외했습니다.
- 기존 동기 훅 12개와 선택형 비동기 Upskill 1개가 모두 활성화되고 신뢰됐습니다. 실제 명령 실행, 하위 에이전트 생성과 대화 압축을 거쳐 동기 훅 12종의 완료 이벤트 21건을 확인했습니다. 압축 후 시험용 표식도 회수했습니다.
- 새 세션에서 Upskill의 새 CLI 경로를 확인했습니다. 당일 이미 완료된 보고서는 그대로 유지됐습니다. 별도 상태 폴더에서 시작 이벤트를 입력해 실제 0.180.0으로 보고서 생성에 성공했고 같은 날 재개 시 중복 실행을 건너뛰었습니다. 검증 PC의 자체 스킬 30개 파일 비교는 로컬 프로필에만 포함됩니다.

## Claude-Mem과 검증 당시의 12개 구성

기존 공식 로컬 설치본이 활성화된 경우 설치기는 Claude-Mem 중복 설치를 건너뜁니다. 새 PC에서 메모리를 사용할 때는 공식 로컬 설치기로 계정과 제공자를 직접 설정하세요. 기존 사용자라면 `install` 대신 `npx.cmd --yes claude-mem@18.0.1 update`로 기존 설정을 유지합니다.

```powershell
npx.cmd --yes claude-mem@18.0.1 install --ide codex
python -X utf8 setup_integrations.py --plugins
python -X utf8 configure_codex.py
python -X utf8 verify_hook_trust.py
```

기본 포트라면 `Invoke-RestMethod http://127.0.0.1:37753/api/health | Select-Object status,version`으로 서비스 응답을 확인합니다. 이 응답만으로 훅 실행을 판정할 수 없습니다.

검증 PC에서는 Claude-Mem 17.14.1 실행 도구와 [17.4.1의 훅 정의 7개](https://github.com/thedotmack/claude-mem/blob/b7bdad16b58dbafc71c90b993cfcb1de289ed808/plugin/hooks/codex-hooks.json)를 함께 사용했습니다. 17.14.1의 별도 정의에는 SubagentStop과 SessionEnd도 있고 PreToolUse 조건이 다릅니다. 이미 메모리 훅이 등록된 PC에서는 기존 구성을 확인하세요. 아래 명령은 메모리 훅이 없는 PC에서 검증 당시의 7개를 추가할 때만 사용합니다.

```powershell
python -X utf8 setup_local_cli.py --memory-hooks
```

원본 SHA-256을 대조하고 기존 hooks.json을 백업한 뒤 GSD 등 기존 항목을 유지합니다. 동일한 정의는 재등록하지 않습니다. 다른 Claude-Mem 사용자 훅이 발견되면 병합을 중단합니다. 플러그인 자체가 메모리 훅을 이미 제공하면 중복 추가하지 마세요.

## 승인과 재확인

1. `& $localCLI`로 대화형 창을 열고 `/hooks`를 입력합니다.
2. Enter로 출처와 명령을 검토합니다. 검증 PC는 GSD 1개가 이미 승인돼 있었고 Claude-Mem 7개, ECC 1개, Ponytail 3개가 검토 대상이었습니다.
3. Esc로 목록에 돌아갑니다. 검토 대상을 모두 신뢰할 때만 영문 T(`trust all`)를 누르고 확인합니다. 다른 사용자 훅도 함께 표시될 수 있습니다.
4. Review가 0인지 확인한 후 종료합니다. PowerShell에서 `python -X utf8 verify_hook_trust.py`를 실행합니다. 검증 구성에서는 새 프로세스가 12/12를 표시합니다. 구성에 따라 총수는 달라집니다. disabled는 비활성, untrusted는 신규 미승인, modified는 변경된 항목입니다.
5. 새 세션에서 아래 읽기 전용 검사를 실행합니다. 모델 사용량이 발생합니다.

```powershell
& $localCLI exec --ephemeral --skip-git-repo-check --sandbox read-only "Run Get-Location once. Reply READY only if successful."
```

SessionStart 4개, UserPromptSubmit 2개, PreToolUse·PostToolUse·Stop 각 1개의 Completed와 명령 성공을 확인합니다. 특수 훅은 별도 새 대화에서 실제 하위 에이전트 하나를 생성해 짧은 표식을 답하게 하고 결과를 기다립니다. 이어서 `/compact`를 실행하고 표식을 다시 묻습니다. 앱 서버 기록에서는 같은 실행 ID의 시작·완료 쌍과 하위 응답, contextCompaction 완료를 대조합니다. [검증 기록](HOOK_VERIFICATION_2026-12-20.md)

## 오류 진단

- `app runtime provisioning service is unavailable; refusing helper fallback`이 발생한 PC에서는 앱 전용 환경을 상속한 독립 CLI에서도 명령이 실패했습니다. 실행기는 자식 프로세스에서만 CODEX_WINDOWS_REGISTERED_CORE, CODEX_WINDOWS_SANDBOX_PACKAGE_FAMILY, CODEX_APP_RUNTIME_CLI_PATH, CODEX_APP_TOOLS_PIPE_PATH, CODEX_INTERNAL_ORIGINATOR_OVERRIDE를 비우고 `--no-daemon`으로 실행합니다. 원래 PowerShell 설정과 신뢰 정책은 유지됩니다.
- `this CLI has no complete local package`가 나타나면 독립 실행기 경로와 버전을 확인합니다. `codex`만 입력하면 앱 내장 실행 파일이 먼저 선택될 수 있습니다.
- 승인 후에도 상태가 다르면 실행한 계정, CODEX_HOME, 훅 출처와 명령 변경 여부를 비교합니다. 초기 승인 누락의 단일 원인은 확인되지 않았습니다. 검증 당시 T로 승인한 뒤 앱과 독립 CLI 양쪽에서 신뢰 상태가 유지됐습니다.
- 기존 도구를 찾지 못해 `Executables already exist`가 나오면 `uv tool list`로 실제 도구 목록을 확인합니다. Windows 앱의 LocalCache 아래에 기존 uv 도구가 있다면 그 PC의 실제 `uv/tools` 경로를 현재 PowerShell의 `$env:UV_TOOL_DIR`에 지정하고 목록이 일치할 때 설치를 다시 실행합니다.
