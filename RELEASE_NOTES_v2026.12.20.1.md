# AI Work Skills v2026.12.20.1

Windows 앱에서 실행한 독립 CLI가 명령 실행 환경을 찾지 못하는 문제를 해결했습니다. 새 실행기는 앱 전용 환경 변수를 자식 프로세스에서만 정리하고 고정 버전 Codex를 실행합니다. 훅 승인 여부는 새 프로세스에서 확인합니다.

## 설치와 승인

- [다른 PC 설치 및 업데이트 안내](https://github.com/GimoXagros/ai-work-skills/blob/v2026.12.20.1/docs/CODEX_WINDOWS.md)에 따라 실행 도구를 설치하고 `python setup_local_cli.py`를 실행하세요.
- 대화형 창에서 `/hooks`를 열고 Enter로 각 명령을 검토합니다. 전체를 신뢰할 때 T로 승인한 뒤 `python verify_hook_trust.py`로 저장 여부를 확인하세요.
- [실제 훅 검증 기록](https://github.com/GimoXagros/ai-work-skills/blob/v2026.12.20.1/docs/HOOK_VERIFICATION_2026-12-20.md)에 일반 9개, 하위 에이전트 시작 2개, 대화 압축 후 1개의 실행 근거를 정리했습니다. 검증 PC에서 사용한 Claude-Mem 7개 정의는 선택 설치입니다. 다른 PC의 등록 수는 달라질 수 있습니다.

## 스킬과 플러그인

- 관리 스킬 77개를 유지합니다. Remotion 12개를 4.0.550으로 갱신하고 find-skills와 Taste 2.6을 반영했습니다. Taste의 Claude 전용 Stop 명령은 Codex 설치본에서 제외합니다.
- log-analyzer 3.1.0에 훅 승인·호출·완료 판단과 CLI 환경 비교 절차를 추가했습니다. 한국어 윤문은 원문 쉼표 보존 규칙을 개선했습니다. UI UX Pro Max는 23개 스택과 UX 지침 141개를 포함합니다. 무료 API 등록 링크도 갱신했습니다.
- 공식 안정 릴리스 기준으로 Claude-Mem 17.14.1과 HyperFrames 0.10.52를 반영했습니다. ECC 2.2.3, Ponytail 5.4.0, Superpowers 7.1.0은 기존 고정 버전이 최신이었습니다.
- GSD 1.25.0, Agent Browser 0.45.1, Firecrawl CLI 1.32.0, Chrome DevTools MCP 1.17.0, Graphify 0.9.131, Headroom 0.46.0, yt-dlp 2026.12.12를 반영했습니다. Chrome DevTools의 새 실행 경로와 기존 설치 경로를 모두 지원합니다.

## 검증 범위

저장소 테스트 64개와 한국어 쉼표 테스트 20개가 통과했습니다. UI UX Pro Max는 고정 원본의 저장소용 도구를 함께 둔 환경에서 302개 중 301개 통과, 1개 건너뜀입니다. 독립 번들에서는 279개 중 271개 통과, 8개 건너뜀입니다. 두 환경 모두 실패는 0건입니다.

Hugging Face UPskill 0.2.1로 새 폴더에 설치한 77개 스킬의 로드, 이름 일치, 본문 유무를 확인했습니다. 모델 간 성능 비교와 원격 학습은 수행하지 않았습니다. 두 npm 잠금 파일에서 운영 의존성 보안 경고는 0건이었습니다. HyperFrames는 격리된 플러그인 실행기로 버전을 확인했습니다. 영상 전체 렌더링과 별도 실물 PC 검사는 포함하지 않았습니다.

ZIP에는 소스와 설치 도구가 포함됩니다. 최초 설치에는 네트워크 연결이 필요합니다. 계정 정보와 신뢰 승인 내역은 배포하지 않습니다.
