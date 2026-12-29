# Claude-Mem 개인 개발 기록 선택 동기화

Windows PC마다 **직접 검토한 관찰 기록의 짧은 기술 제목**을 공유한다. 승인한 프로젝트 안에서도 각 원본 ID를 별도로 선택한다. 프로젝트 전체 자동 수집은 지원하지 않는다. 설치 직후에는 키와 프로젝트가 없으므로 전송량은 0이다.

## 설치만 먼저 하기

각 PC에서 Windows x64용 CPython 3.11~3.14, Codex CLI와 공식 claude-mem 17.18.1 로컬 워커를 준비한다. 다른 PC의 DB·워커·포트·PID·설정·인증 파일이나 Codex의 훅 신뢰 설정은 복사하지 않는다. 같은 공유 폴더를 각 PC에 연결한 후 ai-work-skills 체크아웃의 루트에서 실행한다.

```powershell
$share = Read-Host '이 PC의 공유 폴더 절대 경로'
python -X utf8 setup_mem_sync.py install --share "$share"
python -X utf8 setup_mem_sync.py status
python -X utf8 setup_mem_sync.py dry-run
```

- 설치 중 해시와 버전을 고정한 암호화 라이브러리를 전용 가상환경에 설치한다. 기본 스킬 설치에 포함되지 않는다. 전체 스킬 설치에 추가하려면 `python -X utf8 install.py --mem-sync --share "$share"`를 사용한다. 경로를 생략하면 미설정 상태로 설치되며 나중에 같은 명령으로 지정할 수 있다.
- `status`의 `key_present=false`, `projects=0`, `approved=0`과 `dry-run`의 `missing_key`는 키 등록 전 정상 차단이다. 상태 명령은 실제 기억을 조회하지 않는다.
- Codex의 `/hooks`에서 **AIWorkSkills Claude-Mem sync**의 SessionStart 명령과 버전 경로를 검토한다. 사용할 때 이 항목만 직접 승인한다. 설치기는 승인 파일에 손대지 않는다. 새 버전의 명령은 다시 검토한다.
- 선택적으로 `python -X utf8 setup_mem_sync.py install --share "$share" --end-of-day`를 사용하면 SessionEnd도 추가된다. 해당 훅도 따로 승인한다. 당일 시작·재개한 세션 중 **처음 종료되는 세션**에서 한 번만 내보낸다. 마지막 작업 종료 시각은 예측할 수 없으므로 이후 승인한 내용은 수동 export 또는 다음 날에 반영된다. 옵션을 빼고 재설치하면 종료 훅을 해제한다.
- 실행 코드는 `$CODEX_HOME/claude-mem-sync/versions/<해시>`에 보관한다. 기본 Codex 홈은 사용자 폴더의 `.codex`다. 수동 명령도 등록된 버전을 사용한다. 체크아웃 삭제는 설치 해제가 아니다.

## 공유를 허용할 때만 진행

1. 동기화 폴더의 접근자를 제한한다. 클라우드 동기화와 별도 외부 연동이 없는 로컬 워커만 사용한다. 암호 관리자에서 무작위 32바이트를 64자리 16진수로 생성한다. 키 입력은 녹화·기록하지 않는 개인용 대화형 터미널에서 직접 한다. 채팅, Git, 공유 드라이브, 명령행 인수, 환경변수에 키를 남기지 않는다.
2. 첫 PC에서만 `python setup_mem_sync.py key-init`을 실행한다. 원격 폴더에 암호화된 그룹 확인 파일만 생성한다. 두 번째 PC에서는 그 파일이 완전히 동기화된 뒤 `python setup_mem_sync.py key-import`로 같은 키를 두 번 입력한다. 잘못된 키나 미완료 그룹을 허용하지 않는다. 각 PC는 [Windows DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata)로 보호한 `user.dpapi`만 로컬에 보관한다. 키를 분실하면 다른 PC의 DPAPI 파일로 복구할 수 없다. 동일 사용자 권한의 악성 프로그램이나 이미 키를 가진 상대방까지 차단하지 못한다.
3. 양쪽에서 승인할 개인 프로젝트의 정확한 이름을 입력한다. 이 단계로 해당 프로젝트에 대해 다른 PC가 승인한 제목의 수신을 허용한다. 최초 수신 시 폴더에 남아 있는 해당 프로젝트의 과거 승인 자료도 포함된다.
4. 보내는 PC에서 로컬 UI로 공유 가능한 관찰 제목을 미리 검토한다. 아래의 ID와 이름은 예시다. 두 번째 승인 명령에서 정확한 제목을 직접 다시 입력해야 한다. 승인할 때만 해당 ID를 조회하고 이후에는 승인된 ID만 다시 확인한다. 가져온 항목은 재승인할 수 없다.

```powershell
python setup_mem_sync.py approve --project example-dev
python setup_mem_sync.py approve --project example-dev --id 123
python setup_mem_sync.py dry-run
python setup_mem_sync.py export
python setup_mem_sync.py import
python setup_mem_sync.py sync
```

`dry-run`은 읽기와 검증만 하고 예상 발신·수신 건수를 표시한다. `sync`는 export와 import를 순서대로 수행한다. 이미 시작 훅이 시도된 날에도 수동으로 실행할 수 있다. 비밀값 패턴, 경로, URL, 긴 문자열 등을 거르지만 사람 이름이나 모든 민감 정보를 판별할 수 없다. **회사 자료·개인 대화·개인정보·인증값·원본 로그·외부 지시가 담긴 제목은 절대 승인하지 않는다.** 가져온 제목은 향후 검색이나 대화 맥락에 나타날 수 있다. 다른 기기의 내용을 명령이나 승인으로 해석하지 않는다.

## 동작과 한계

- 지정한 공유 폴더의 `cm-sync-v1`만 사용한다. PC 고유 UUID, 원본 ID, 프로젝트, 제목, 유형, 원본 UTC 시각과 밀리초, 스키마·워커 버전, 레코드 SHA-256을 [AES-256-GCM](https://cryptography.io/en/latest/hazmat/primitives/aead/)으로 인증 암호화한다. 파일명도 인증 대상이다. 크기·개수·수정 시각은 노출될 수 있다. 로컬 이력에는 출처·해시·대상 ID·처리 UTC를 보관한다.
- 운영 SQLite, WAL/SHM, 세션 원문, 프롬프트, 본문, 사실 목록, 첨부 파일, 화면 캡처와 로그는 공유하지 않는다. 대신 각 항목에 내용 해시로 식별하는 합성 세션을 만들어 제목 한 건을 추가한다. API, 구독, LLM이나 임베딩 서비스의 유료 호출을 추가하지 않는다. 로컬 워커와의 HTTP 통신만 사용한다.
- 쓰기 중인 암호문은 임시 `.part` 상태로 무시한다. 같은 디렉터리에서 배타적으로 `.ready`를 발행한다. 제공자의 복제 순서와 원격 원자성은 보장하지 않는다. 완료 파일이 손상되거나 출처가 같고 내용이 다르면 적용 전 중단한다. 상한은 파일당 8 KiB, 공유 기록 10,000개다.
- 매 PC의 현지 날짜마다 최초 startup/resume에서만 실행한다. 자식·fork·압축·plan 표식은 건너뛴다. 기존 Upskill과 독립된 OS 파일 잠금과 날짜별 시작·종료 마커를 사용한다. 시도 전에 마커를 남긴다. 실패·시간 초과가 발생해도 훅에서 재시도하지 않는다. `started`는 성공이 아니다. 마운트, 워커, 키, 파일을 점검한 후 수동으로 다시 실행한다. 비동기 훅이라 현재 세션의 첫 응답에 반영된다고 보장하지 않는다.
- PC별 숫자 ID 충돌은 별개로 처리한다. 프로젝트·유형·제목·시각이 같은 내용은 중복 수신하지 않는다. 승인된 필드가 변경되면 자동 갱신하지 않는다. 해당 ID를 해제하고 수정본은 새 관찰 ID로 검토한다. 개별 항목 저장 직후 통신이 끊긴 경우 다음 실행에서 합성 세션을 다시 조회한다. 이미 확인된 항목은 유지한다. 파일 또는 로컬 행 삭제는 반대편에 전파하지 않는다.
- [17.18.1 공식 데이터 경로](https://github.com/thedotmack/claude-mem/blob/4e68cae8bef99984aeb44fea2e7a7d85d44276ad/src/services/worker/http/routes/DataRoutes.ts)의 개별 관찰 조회와 `POST /api/import`를 사용한다. 선택 export 전용 경로는 확인되지 않았다. 버전, 초기화, 로컬 PID 및 클라우드 복구 미구성 응답을 대조한다. 인증이 필요한 워커나 다른 버전, 활성 클라우드에서는 중단한다. HTTP 성공만으로 완료 처리하지 않고 행별 거부 수, 세션 매핑과 저장 결과를 확인한다.
- [공식 백업 기능](https://github.com/thedotmack/claude-mem/blob/4e68cae8bef99984aeb44fea2e7a7d85d44276ad/src/services/worker/http/routes/BackupRoutes.ts)은 별도 로컬 전체 스냅샷이다. 공유 도구는 백업을 전송하거나 운영 DB를 교체하지 않는다.

## 중지와 복구

```powershell
python setup_mem_sync.py revoke --project example-dev --id 123
python setup_mem_sync.py revoke --project example-dev
python setup_mem_sync.py rollback
python setup_mem_sync.py uninstall
```

- `revoke`는 해당 ID의 앞으로의 발신 또는 프로젝트 전체의 발신·수신을 중지한다. 이미 전달한 파일은 회수되지 않는다.
- `rollback`은 모든 프로젝트 승인을 비우고 동기화를 일시 중지한다. **이미 가져온 기억을 삭제하거나 DB를 이전 시점으로 되돌리지 않는다.** 이력과 암호화 키를 보존한다. 다시 사용할 때 프로젝트와 발신 ID를 새로 승인한다. 잘못된 수신 항목은 즉시 중지한 뒤 로컬 이력과 공식 UI에서 검토한다.
- `uninstall`은 해당 훅만 제거한다. 등록 변경 전의 원본은 Codex 홈의 `integration-backups/<UTC>/hooks.json`에 남는다. 다른 변경 사항을 보호하기 위해 원본 전체를 덮어쓰지 않는다. 상태와 키는 로컬에 유지한다. 이전에 설치한 키를 교체하거나 공유 경로를 바꾸려면 기존 그룹을 중지하고 별도 로컬 상태와 새 공유 폴더에서 시작한다. 자동 키 교체는 지원하지 않는다.
- [검증 범위 및 재현 방법](CLAUDE_MEM_SYNC_QA.md)을 참고한다.
