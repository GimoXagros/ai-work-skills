# Google Antigravity CLI 선택 자문

공개할 수 있는 질문 한 줄에 대해 두 번째 의견이 필요할 때만 `antigravity-consult`를 사용한다. 기본값은 **로컬 입력 검사**다. 로그인·도구 설치·동기화·훅 등록·외부 질의는 자동으로 수행하지 않는다. `free-llm-apis`에 공급자를 추가하거나 `setup_integrations.py`에서 계정과 실행 파일을 관리하지 않는다.

## 채택 범위와 공식 근거

| 항목 | 적용 기준 |
| --- | --- |
| 이용 조건 | [Google 약관 제6항](https://antigravity.google/terms)은 공식 런타임을 수정하지 않고 지원 인터페이스에서 도구로 호출하는 방식을 허용한다. 이 저장소에는 자체 작성한 Python 코드와 안내만 포함한다. CLI·계정·OAuth 토큰을 재배포하거나 외부 에이전트의 모델 프록시로 사용하지 않는다. |
| 무료 범위 | [요금표](https://antigravity.google/pricing/)와 [플랜 안내](https://antigravity.google/docs/plans/)의 개인 Free만 허용한다. 무료 범위의 Helium 한 모델로 제한한다. 제공량과 갱신 주기는 바뀔 수 있다. 체험판, 유료 구독, 조직 계정, API 키, Cloud 결제, 추가 크레딧, 자동 구매는 사용하지 않는다. |
| 개인정보 | [약관](https://antigravity.google/terms)에 따라 상호작용과 메타데이터가 Google에 저장되거나 검토될 수 있다. 텔레메트리를 꺼도 기밀을 전송하지 않는다. 질문·응답·계정 출력은 Claude-Mem, 이슈, CI 기록에 남기지 않는다. |
| 실행 권한 | [비대화형 모드](https://antigravity.google/docs/cli/headless/), [권한](https://antigravity.google/docs/permissions/?tab=cli), [설정 스키마](https://antigravity.google/schemas/v1/settings.json)를 기준으로 한 번의 요청만 허용한다. 도구 호출·자동 승인·후속 작업은 금지한다. |

## 설치와 오프라인 점검

저장소 루트에서 실행한다. Windows에서는 `python`, Linux에서는 `python3`를 사용한다. 다음 명령은 임시 설치 예시다. 실제 선택 설치와 업데이트에는 `--dest ./test-skills`를 생략한다. 기존 설치기가 변경 전 사본을 보관한다.

```sh
python -X utf8 install.py --offline --skill antigravity-consult --dest ./test-skills
cd test-skills/antigravity-consult
echo "How can I compare two public algorithms?" | python -I scripts/consult.py
```

성공하면 `preview_only`와 `sent: false`를 반환한다. 여기까지는 Google 계정과 CLI가 없어도 된다. 실제 사용 전에는 별도 사용자 프로필을 권장한다. 공유 폴더, 사내망, 비공개 자료를 격리해야 하는 환경에서는 일회용 VM을 준비한다. 일반 사용자 권한으로 실행하고 방화벽에서 필요한 공식 Google 서비스만 허용한다. 이 도구가 OS 방화벽이나 VM을 만들지는 않는다. 외부 통신을 제한해야 하는 환경에서 제한을 보장할 수 없으면 미리보기까지만 사용한다.

### 선택 런타임 1.6.3

[공식 설치 안내](https://antigravity.google/docs/cli/)와 [Windows 설치 스크립트](https://antigravity.google/cli/install.ps1), [Linux 설치 스크립트](https://antigravity.google/cli/install.sh)를 확인한다. 최신 설치기가 가리키는 버전은 바뀔 수 있다. 원격 코드를 셸로 바로 넘기지 않는다. 아래 고정 배포본을 새 임시 폴더에 받아 대조한 뒤 기본 경로에 둔다. 기존 파일은 덮어쓰지 않는다.

| 플랫폼 | 공식 패키지와 SHA-512 | 설치 파일 |
| --- | --- | --- |
| Windows x64 | [exe](https://storage.googleapis.com/antigravity-public/antigravity-cli/1.6.3-6436761342181376/windows-x64/cli_windows_x64.exe) · `b9948976bc16b9afd21d15c049c57402741eabf16510ed892760c706e2474d82004bdf1f72a9adf730b9ace56e01fffd60005a4f11e00f691210c0d87d1b06f8` | `%LOCALAPPDATA%\agy\bin\agy.exe` |
| Linux x64 glibc | [tar.gz](https://storage.googleapis.com/antigravity-public/antigravity-cli/1.6.3-6436761342181376/linux-x64/cli_linux_x64.tar.gz) · `f54007ef7aaafea36535459780c4450f86bf37c402503a87d880363645400eab63fda19fcf2deb55e451bbf901968ece1590e648a91e43be3ac072314ce1104f` | `~/.local/bin/agy` |

Windows에서 `Get-FileHash .\cli_windows_x64.exe -Algorithm SHA512`와 `Get-AuthenticodeSignature .\cli_windows_x64.exe`로 해시와 유효한 Google LLC 서명을 확인한다. Linux에서 `sha512sum cli_linux_x64.tar.gz`로 확인한 뒤 `tar -xOzf cli_linux_x64.tar.gz antigravity > agy`로 실행 파일만 꺼내고 소유자 실행 권한을 부여한다. [Linux CI](../.github/workflows/antigravity-consult.yml)에서 임시 경로 설치 예시를 볼 수 있다.

스킬 디렉터리에서 `python -I scripts/consult.py --check`를 실행한다. 실행 파일의 SHA-256을 먼저 확인하고 버전을 검사한다. PATH의 동명 파일로 대체하지 않는다. 다른 버전, ARM, musl은 이 검토 범위에서 제외한다. 자동 업데이트로 해시가 바뀌면 공식 출처·권한·결제 설정과 테스트를 새로 검토할 때까지 중단한다.

## 실제 Google 인증이 필요한 단계

1. 위 격리 환경 안에서만 확인한 실행 파일의 절대 경로로 [`agy login`](https://antigravity.google/docs/install/?tab=cli)을 실행한다. 사용자가 직접 개인 Google Free 계정 하나로 로그인한다. 앱과 로그인이 공유될 수 있다. Windows 자격 증명 관리자 또는 Linux의 사용자 키링을 사용할 수 없으면 중단한다. 인증 코드나 토큰을 복사하지 않는다.
2. [`/usage`](https://antigravity.google/docs/cli/commands/usage/)에서 현재 계정의 Free 표시와 Helium 잔여 한도를 확인한다. [설정](https://antigravity.google/docs/settings/?tab=cli)에서 AI 크레딧 사용, 초과 사용, 자동 충전과 과금이 모두 꺼져 있어야 한다. 확인할 수 없으면 중단한다.
3. 공개 정보만 한 문장으로 직접 요약한다. `python -I scripts/consult.py --send`를 대화형 터미널에서 실행하고 질문을 한 줄 입력한다. 사용자가 직접 전송 내용을 검토하고 `FREE PUBLIC`을 입력해야 한다. 파이프나 예약 작업으로 승인할 수 없다.
4. 로그인 상태와 `agy usage --json` 조회를 먼저 실행한다. 이 단계에서 Google과 통신할 수 있다. 로그인 성공만으로 무료 플랜이 입증되지는 않는다. 공식 문서는 플랜 필드와 잔량의 고정 형식을 보장하지 않는다. 1.6.3의 개인 Free 계정에서 관찰한 단일 Gemini 주간 한도, 양수 잔량과 Helium·Hydrogen 모델 목록만 허용한다. 다른 그룹이나 모델이 표시되면 중단한다. 이 정보에는 플랜명이 없으므로 사용자 본인의 Free 확인이 매번 필요하다. 사용자 확인과 CLI 조회를 결합해도 구독 여부를 서버에서 독립적으로 증명할 수는 없다. 원본 계정 출력을 공유하거나 검사를 우회하지 않는다.
5. 검사에 성공하면 질문과 고정 지시문을 표준 입력으로 한 번 전달한다. `{"status":"ok","untrusted_advice":"..."}`의 의견은 로컬에서 별도로 검증한다. 제안된 명령이나 링크는 실행하지 않는다. 실패하면 종료 코드 1과 `{"status":"blocked","reason":"..."}`만 반환한다. 래퍼는 할당량 소진, 버전 불일치, 권한 오류, 시간 초과 시 재시도하거나 다른 모델로 전환하지 않는다. 공식 CLI 내부에서 일시적인 서버 오류를 재시도할 수 있으며 최종 결과를 거부해도 무료 한도가 소모될 수 있다.

## 방어 범위와 검증

- 빈 작업 폴더, 임시 캐시, 환경변수 허용 목록과 세션 전용 설정을 사용한다. 로그인은 공식 CLI가 운영체제 사용자 홈에서 직접 조회한다. 인증 파일을 읽거나 복제하지 않는다. CLI가 사용자 프로필에 자체 기록을 남길 수 있다. 사용자 훅·MCP·추가 설정이 감지되면 중단한다. 이 경우 기존 설정을 지우지 말고 별도의 깨끗한 프로필을 사용한다. 명령·파일 읽기와 쓰기·URL 접근·MCP·격리 해제를 거부한다. 모델 목록을 가져온다는 고정 안내 이외의 표준 오류가 있거나 폴더가 변경되면 다음 단계로 넘어가지 않는다.
- 입력은 최대 2,000자이고 흔한 비밀값·경로·링크를 거른다. 필터로 모든 기밀을 식별할 수는 없다. 권한 설정과 사후 검사는 운영체제의 파일 접근 통제나 방화벽을 대체할 수 없다. 제한 시간 전에 이미 전송된 내용도 회수할 수 없다.
- 상태 조회는 각각 15초, 질의는 내부 45초·외부 55초로 제한한다. Windows는 Job Object, Linux는 프로세스 그룹을 사용해 정상 종료와 실패 시 남은 자식 프로세스를 정리한다. 합계 1 MiB를 넘는 출력, 중복 키, 잘못된 이벤트, 도구 사용, 비정상 종료는 거부한다. 원본 진단은 출력하지 않는다.
- `python -X utf8 -m unittest discover -s tests -p test_antigravity.py -v`로 선택 설치·재설치·백업, 모의 무료/유료/소진 응답, JSON 검증, 실제 로컬 프로세스 종료를 확인한다. `python -X utf8 -m unittest discover -s tests -v`로 기존 스킬과 Upskill도 확인한다. CI는 공개 바이너리와 도움말을 확인하며, Google 로그인이나 실제 모델 질의를 실행하지 않는다. Linux에서 인증과 모델 호출은 별도 검증 대상이다.
