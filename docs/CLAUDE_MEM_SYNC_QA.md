# Claude-Mem 선택 동기화 검증 기록

Windows 11 x64, Codex CLI 0.180.0, claude-mem 17.18.1, Python 3.14에서 확인했다. 검토 기준은 [공식 소스](https://github.com/thedotmack/claude-mem/tree/4e68cae8bef99984aeb44fea2e7a7d85d44276ad)와 설치된 같은 버전의 번들이다.

| 범위 | 확인 결과 |
| --- | --- |
| 단위·회귀 | Windows 전체 unittest 116개 통과. 신규 동기화 11개와 훅 설치 5개 포함 |
| 모의 두 PC | 별도 SQLite DB 두 개와 임시 공유 폴더. 양방향, 동일한 로컬 ID, 중복, 승인 후 변경, 미승인 프로젝트, 충돌, 재시도, 잠금과 롤백 통과 |
| 독립 QA | 설치된 공식 DataRoutes, SessionStore와 PaginationHelper를 격리된 Bun 임시 환경에서 합성 DB 두 개와 loopback 브리지로 실행. 실제 데몬 기동 및 클라우드 상태 응답은 모의 처리. 커밋 직후 응답을 끊고 다시 실행해 추가 POST 없이 복구했으며 DB 무결성과 외래 키 검사 통과 |
| 보안 | 잘못된 키와 손상된 암호문, 잘린 파일, 다른 스키마·워커 버전, 일부 거부를 포함한 HTTP 성공, 불명확한 세션 매핑 차단. Windows DPAPI 합성 키의 보호·복호화·손상 거부 확인 |
| 훅 | 독립적인 날짜 마커, startup·resume 중복 방지, plan·자식·fork·압축 제외, 옵션 종료 훅과 같은 날의 중복 종료 방지. 임시 Codex 홈에서 설치·재설치·삭제 검증 |
| 설치 PC | 로컬 워커의 버전·PID·초기화와 클라우드 복구 미구성 응답 확인. 기존 13개 신뢰 유지, 새 시작 훅만 미승인. 재설치 시 hooks.json 동일. 프로젝트·키 미설정, dry-run은 missing_key로 차단 |
| 공유 경로 | 전용 폴더에서 일회성 암호화 합성 파일의 발행, 재조회, 중복 덮어쓰기 거부와 해당 파일 제거 확인. 개인 자료는 조사하지 않음 |

## 재현

Windows x64에서 다음 명령은 독립적인 테스트용 가상환경을 사용한다. 해당 경로가 비어 있는지 확인하고 시작한다.

```powershell
python -m venv .venv-sync-test
$py = ".\.venv-sync-test\Scripts\python.exe"
& $py -m pip install --only-binary=:all: --require-hashes -r tools/claude_mem_sync/requirements.txt
& $py -X utf8 -m unittest discover -s tests -p "test_*mem_sync*.py" -v
& $py -X utf8 -m unittest discover -s tests -p "test_upskill_startup.py" -v
```

전체 회귀 검사는 저장소의 나머지 테스트 의존성, 글리프 도구와 고정 upstream 캐시를 준비한 뒤 같은 환경에서 `python -X utf8 -m unittest discover -s tests -v`를 실행한다. cryptography가 없으면 암호화 테스트가 생략되므로 결과의 skipped를 확인한다. 독립 QA의 임시 브리지와 외부 번들은 배포하지 않는다.

## 검증하지 않은 범위

- 실제 두 PC 사이의 동기화, 웹하드의 원격 복제 순서·잠금·오프라인 캐시와 지연 시간
- 실제 프로젝트 기록의 전송·가져오기, 사용자 공유 키 설정과 두 Windows 계정 간 키 전달
- 새 훅 신뢰 승인 후의 실제 Codex 세션 시작·종료 자동 실행과 검색 반영
- 승인한 제목의 개인정보 완전 탐지, 키를 가진 상대방에 의한 변조 방지, 기존 메모리의 삭제·복원

첫 실기 시험은 별도 합성 프로젝트에 서로 다른 무해한 제목을 하나씩 등록하고 진행한다. 두 PC에 같은 키를 직접 입력하고 각각 자기 기록을 승인한다. A에서 export 후 원격 동기화를 기다린 뒤 B에서 dry-run과 sync를 실행한다. 반대 방향까지 마친 뒤 양쪽에서 추가 건수가 0인지, 승인 외 필드가 비어 있는지, 같은 날 재개 시 처리 이력이 늘지 않는지 확인한다. 예외가 있으면 [중지와 복구](CLAUDE_MEM_SYNC.md#중지와-복구)를 따른다.
