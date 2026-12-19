# Codex 자동 훅 검증 기록 · 2026-12-20 KST

Windows x64 유지보수 PC에서 앱과 별도로 실행한 Codex CLI 0.179.0의 새 프로세스를 사용했다. 최초 조회에서는 GSD 하나만 trusted, Claude-Mem 7개는 untrusted, ECC와 Ponytail 4개는 modified였다. 사용자가 대화형 화면에서 명령을 검토한 뒤 T로 승인했다. 이후 앱 내장 CLI와 독립 CLI의 hooks/list에서 12개 모두 enabled와 trusted를 확인했다. 승인 전의 저장 누락 원인을 특정할 만한 기록은 없었다.

## 실행 증거

아래 숫자는 서로 다른 훅 수다. 반복 호출은 한 번만 센다. 일반 세션과 특수 이벤트 세션의 결과를 합산했다.

| 이벤트 | 등록 출처 | 완료 | 확인 근거 |
|---|---|---:|---|
| SessionStart | GSD, Claude-Mem, ECC, Ponytail | 4 | 새 프로세스에서 시작 4건과 완료 4건 |
| UserPromptSubmit | Claude-Mem, Ponytail | 2 | 입력 전달 시 두 명령 완료 |
| PreToolUse | Claude-Mem | 1 | 읽기 전용 명령 직전 완료 |
| PostToolUse | Claude-Mem | 1 | Get-Location 성공 후 완료 |
| Stop | Claude-Mem | 1 | 응답 종료 시 완료 |
| SubagentStart | Claude-Mem, Ponytail | 2 | 실제 하위 에이전트 생성 시 실행 ID 2개에 대해 각각 시작과 완료 확인. 자식 응답 CHILD_OK와 부모의 대기 완료 확인 |
| PostCompact | Claude-Mem | 1 | 실제 대화 압축 완료 후 같은 실행 ID의 시작·완료 확인. 후속 질문에서 압축 전 표식 ZEBRA729 회수 |
| 합계 | 사용자 등록 8개, 플러그인 등록 4개 | **12** | 실패 0건 |

모의 입력 결과는 집계에서 제외했다. 표식 회수는 압축 직후 대화의 연속성을 확인한다. 별도 장기 기억 저장이나 외부 동기화의 성공 여부는 이 검사에서 판정하지 않았다.

## 배포 후보 재검사

- 새 설치기로 만든 실행기에서 신뢰 기록 12/12를 다시 읽었다. 별도 읽기 전용 세션에서 일반 훅 9개가 완료됐고 Get-Location은 188ms에 성공했다. 특수 훅 3개의 근거는 같은 날 진행한 위의 실제 이벤트 검사다.
- 이전 PC 설정에서 사용한 Claude-Mem 7개 정의를 고정 원본과 대조했다. 격리 폴더에서 GSD 설정을 백업하고 병합한 뒤 재실행해 중복이 없음을 확인했다.
- 검증 당시 실행 중인 GSD와 새 배포본의 GSD 설치 검사는 구분한다. 새 GSD 1.25.0은 별도 폴더에서 스킬 73개와 SessionStart 등록을 확인했다. 새 PC에서 모든 플러그인을 다시 설치하고 로그인한 상태의 종단 검사는 수행하지 않았다.

[다른 PC에서 재현하기](CODEX_WINDOWS.md) · [배포 기록](../RELEASE_NOTES_v2026.12.20.1.md)
