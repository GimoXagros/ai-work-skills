# ai-work-skills

<p align="center">
  <img src="logo.png" alt="AI Work Skills logo" width="560">
</p>

현재 Codex 환경에서 사용하는 **95개 스킬**(은퇴 항목 2개 제외)을 동일한 버전으로 설치하는 공개 저장소입니다.
매니페스트 갱신일은 **2026-12-28**이며, 전체 판정과 제한 사항은 [REVIEW.md](REVIEW.md)에 정리되어 있습니다.

**95개 모두 이 저장소의 관리 대상**입니다. 기존 스킬과 `free-llm-apis`, `humanize-korean`은 모두 [skills-lock.json](skills-lock.json)에 등록되어 기본 설치·업데이트·선택 설치·변경 전 백업에 같은 설치기를 사용합니다. 현재 구성은 저장소 번들 62개와 고정 upstream 33개이며, [전체 관리 목록](docs/MANAGED_SKILLS.md)에서 확인할 수 있습니다. `python install.py --list`는 저장소 관리 총수와 선택된 항목 수를 구분해서 표시합니다. 과거 문서의 15개와 28개는 각 검토 당시 수치입니다.

[HyperFrames Windows 개발자 모드와 Linux 검사](docs/HYPERFRAMES.md) · [영상 분석·효과음·제작 비용 및 QA](docs/MEDIA.md) · [소담이·소율이의 릴스 제작 흐름](docs/MEDIA_WORKFLOW.md)

[Windows 독립 CLI 설치와 훅 승인](docs/CODEX_WINDOWS.md) · [자동 훅 12개 실행 기록](docs/HOOK_VERIFICATION_2026-12-20.md)

공식 플러그인 5개·GSD 생성 스킬 73개·실행 도구는 별도 카탈로그로 함께 관리합니다. [외부 통합 설치와 검토 결과](docs/INTEGRATIONS.md)를 확인하세요.

다른 PC에서의 훅 의존성 설치, Claude-Mem·Headroom·Firecrawl·Whisper 설정과 사용자 신뢰 승인은 [추가 설정 안내](docs/ACTIVATION.md)에 정리했습니다.

스킬 목록 용량, Chrome DevTools 설치·도구 승인, CLI 시작 오류 해결은 [브라우저 설정 안내](docs/BROWSER_SETUP.md)를 확인하세요. 실행 도구 설치 후 `python -X utf8 configure_codex.py`로 설정하고 `pwsh -NoProfile -File ./verify_browser.ps1 -NoDaemon`으로 사용자 승인 검사를 진행할 수 있습니다.

## 현재 설치되는 스킬

| 분류 | 스킬 |
|---|---|
| 계획·요구사항 | `exec-plan`, `deep-interview` |
| [웹 디자인](docs/WEB_DESIGN.md) | `astryx`, `hallmark`, `21st-ui`, `hairline-create`, `hairline-adopt`, `unslop` |
| [창작·시각화·쇼츠](docs/CREATIVE_SKILLS.md) | `antialgorithm`, `scrolltide-ai-studio`, `visualize`, `captions`, `cartoon-3d-short`, `minecraft-shorts`, `minecraft-story`, `sprite-stacking` |
| 품질·분석 | `frontend-testing-debugging`, `log-analyzer` |
| 지식 관리 | `akm-workflow` |
| LLM API 설정 | `free-llm-apis` |
| 공개 질문에 대한 선택형 외부 자문 | [`antigravity-consult`](docs/ANTIGRAVITY.md) |
| SNS·Instagram | `ig-audit`, `ig-caption`, `ig-carousel`, `ig-comment`, `ig-dm`, `ig-human`, `ig-plan`, `ig-profile`, `ig-reel`, `ig-reply`, `ig-repurpose`, `ig-story`, `ig-viral` |
| 한국어 윤문 | `humanize-korean` |
| 패치 QA·프로젝트·실행 | `kr-patch-qa`, `create-kr-patch-template`, `emucap` |
| 역공학·한글화 | `create-kr-patch`, `binary-re`, `re`, `gba-pointer-fixer`, `encoding-mapper`, `image-glyph-generator`, `nftr-font-editor`, `ws-tile-compressor`, `retro-font-allocator`, `script-translator-limiter` |
| 에뮬레이터 공통 개발 | `emulator-regression-tester`, `cpu-isa-differential-analyzer`, `timing-interrupt-dma-analyzer`, `git-bisect-regression-debugger`, `nds-homebrew-build-validator`, `graphics-vram-pipeline-debugger`, `save-nvram-state-validator`, `cartridge-mapper-peripheral-analyzer` |
| GameYob | `sgb-host-debugger`, `gb-link-nifi-debugger` |
| GBARunner3 | `arm7-arm946-jit-analyzer` |
| NitroSwan | `v30mz-cpu-analyzer`, `wonderswan-hardware-analyzer` |
| 자동화·작업 관찰 | `claude-automation-recommender`, `task-observer`, `improve-system`, `karpathy-guidelines`, `find-skills`, `mcp-builder` |
| UI·브라우저 | `ui-ux-pro-max`, `agent-browser`, `design-taste-frontend`, `frontend-design` |
| 웹 수집 개발 | `firecrawl-build-interact`, `firecrawl-build-onboarding`, `firecrawl-build-scrape`, `firecrawl-build-search`, `firecrawl-build` |
| Remotion | `remotion-best-practices`, `remotion-captions`, `remotion-create`, `remotion-docs`, `remotion-interactivity`, `remotion-maps`, `remotion-markup`, `remotion-multimedia`, `remotion-render`, `remotion-saas`, `remotion-studio`, `remotion-upgrade` |
| 영상 분석·음성 합성 안내 | `media-review`, `edge-tts` |
| 외부 실행 도구 | `headroom`, `graphify`, `yt-dlp`, `whisper`, `ffmpeg-local` |


`create-plan`은 설치하지 않습니다. 짧은 계획은 Codex 내장 `/plan`, 장기 다단계 작업은 `exec-plan`을 사용합니다.
외부 OMX용 `code-review`도 설치하지 않습니다. 현재 Codex의 전용 `/review` 기능으로 대체합니다.
`log-analyzer v3.1.0`은 근거 중심의 정상/실패 로그 비교, 최초 차이 추적, signature 보조 분류와 여러 로그·실행 비교를 지원하는 분석 지침입니다. 에뮬레이터와 일반 build/test/runtime 로그에 사용하며 MCP·외부 LLM·고정 로그 형식을 요구하지 않습니다.

## 반복 업무 개선

`$improve-system`으로 허가된 사용자 메시지·익명화된 작업 기록의 반복 패턴을 분석하고, 개선 후보·검증 방법·되돌리기 기준을 제안합니다. `task-observer`는 단일 작업 회고에 사용합니다. 승인된 변경만 적용하며 저장된 전체 대화나 비공개 기록을 자동 수집하거나 새로운 예약을 만들지 않습니다. 선택 설치: `python install.py --skill improve-system`.

## 설치

Git과 Python 3.10 이상을 준비합니다. 선택 사항인 글리프 생성 도구(`setup_tools.py`)에는 HarfBuzz를 위해 Python 3.11 이상이 필요합니다. 공개 저장소이므로 GitHub 로그인은 필요하지 않습니다.

```powershell
git clone --branch main https://github.com/GimoXagros/ai-work-skills.git
cd ai-work-skills
python install.py
python setup_tools.py
# 외부 실행 도구·공식 플러그인도 설치할 경우 (Windows x64):
python setup_integrations.py --install --plugins --user-path
```

이 체크아웃은 95개 스킬을 관리합니다. [최신 배포 기록](https://github.com/GimoXagros/ai-work-skills/releases/latest)에서 태그별 변경 내용과 검증 범위를 확인할 수 있습니다. 기존 작업 브랜치를 사용 중이라면 작업 내용을 보존한 뒤 `main`으로 전환하고 아래 업데이트 절차를 실행합니다.

기본 설치 위치는 `$CODEX_HOME/skills`이며, 환경 변수가 없으면 `~/.codex/skills`입니다.
`setup_tools.py`는 글리프 생성에 필요한 uharfbuzz, PyPNG와 fontTools를 저장소의 `.venv`에 설치합니다.
[Pillow 보안 공지](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)에 따라 글리프 도구 1.1.0에서 Pillow 의존성을 제거했습니다. 이전 환경에 설치된 Pillow는 자동으로 삭제되지 않습니다. 새 체크아웃에서 전용 환경을 만들거나 기존 전용 환경에서 다른 패키지가 사용하지 않는지 확인한 뒤 제거합니다. 새 렌더러는 글자 모양과 폭이 달라질 수 있으므로 기존 아틀라스와 픽셀을 비교한 뒤 교체합니다.
설치 후 목록이 바로 갱신되지 않으면 Codex를 다시 시작합니다.

다른 위치에 설치하려면 다음처럼 지정합니다.

```powershell
python install.py --dest "$env:USERPROFILE/.agents/skills"
```

## Windows PC 간 Claude-Mem 개발 기록 공유

[Claude-Mem 선택 동기화](docs/CLAUDE_MEM_SYNC.md)는 승인한 개인 프로젝트에서 직접 검토한 관찰 제목만 암호화해 공유합니다. 일반 설치는 동기화를 설정하지 않습니다. 별도 설치 후에도 키 등록과 프로젝트 승인, 신규 훅 신뢰가 필요합니다. [검증 및 제한 사항](docs/CLAUDE_MEM_SYNC_QA.md)을 먼저 확인하세요.

## Windows: 매일 첫 Codex 세션에서 Upskill

새벽 시간 예약 대신, 최초 로컬 Codex 새 세션 또는 재개 시 하루 한 번 개선 분석을 실행하도록 선택 설치할 수 있습니다. 일반 설치는 훅을 등록하지 않습니다. 기존 자동 Upskill을 중지한 뒤 신규 훅만 직접 신뢰 승인하세요. [설치·상태 확인·해제 안내](docs/UPSKILL_STARTUP.md).

## 업데이트

```powershell
git pull --ff-only
python install.py
python setup_tools.py
# 외부 실행 도구·공식 플러그인도 설치할 경우 (Windows x64):
python setup_integrations.py --install --plugins --user-path
```

- 설치기는 [skills-lock.json](skills-lock.json)에 기록된 고정 커밋과 번들 스킬만 사용합니다.
- 같은 내용은 건너뛰고, 변경된 기존 스킬은 `skill-backups/<UTC 시각>/`에 보존합니다.
- 확인된 구형 `create-plan`과 OMX `code-review`만 안전하게 은퇴시키며, 사용자가 수정한 동명 스킬은 보존합니다.
- `install.py`는 `.system`, 플러그인 캐시, 인증 정보, Codex 전체 설정을 변경하지 않습니다. 별도 `setup_integrations.py`의 GSD 설치는 백업 후 Codex 설정·에이전트·훅을 추가하고, 공식 플러그인은 Codex 설치기로 관리합니다.
- 오프라인 재설치: `python install.py --offline`
- 목록 확인: `python install.py --list`
- 선택 설치: `python install.py --skill emulator-regression-tester` (여러 `--skill` 지정 가능)

## 이름과 제공 방식

- `binary-parser`의 실제 설치 이름은 `binary-re`입니다.
- `create-retro-game-kr-patch`의 실제 설치 이름은 `create-kr-patch`입니다.
- `hex-analyzer` 요청은 실제 설치 이름 `re`로 연결됩니다.
- `create-kr-patch`는 매니페스트의 고정 upstream에서 설치합니다. 기본 설치에서 동일 커밋의 Codex 플러그인이 발견되면 캐시를 수정하지 않고 그대로 사용합니다.
- `deep-interview`의 기본 질문 흐름은 사용할 수 있지만 OMX 상태 저장과 자동 인계는 별도 OMX 런타임이 필요합니다.
- `frontend-testing-debugging`은 현재 브라우저 도구를 우선 사용하고, 허용된 경우 프로젝트 Playwright 환경으로 대체합니다.

## 검증 명령

검사가 필요할 때 다음 명령을 사용할 수 있습니다.

```powershell
python install.py
python setup_tools.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
```

검사는 합성 데이터와 설치 동작을 대상으로 하며 실제 게임별 호환성을 보장하지 않습니다. 신규 13개는 실행 파일이나 런타임 의존성 없이 분석·검증 지침만 제공합니다.

프로젝트별 [라우팅·중복 감사](docs/EMULATOR_SKILL_AUDIT.md)와 [합성 요청 예시](tests/fixtures/emulator-routing.json)를 제공합니다. 문서 예시 검사는 실제 Codex 자동 선택이나 DS/DSi/WonderSwan 실기 정확도 검증이 아닙니다. 진행 중 작업에 새 스킬이 이미 적용되었다고 보장할 수 없으며, 다음 턴 또는 Codex 재시작 후 필요하면 `$skill-name`으로 명시 호출합니다.

## 라이선스

외부 스킬은 각 원본의 라이선스와 이용 조건을 따릅니다. 다운로드 전용 원본은 이 저장소에서 재배포하지 않습니다.
`skills/binary-re`와 `skills/re`는 각 MIT 원본의 저작권 및 라이선스를 보존한 Codex용 수정본입니다.
`vendor/skill-installer`는 Apache-2.0 라이선스를 보존합니다.
직접 제작한 스킬은 OpenAI 또는 외부 프로젝트의 공식 배포물로 표시하지 않습니다.


`humanize-korean`은 epoko77-ai/im-not-ai 2.5.5 코드 기준의 MIT 원본을 Codex용 독립 복사 번들로 제공합니다. 한국어 의미·수치·인용을 보존하며 진단, 윤문, 변경률 및 보존 검사를 실행합니다. Python 표준 라이브러리만 사용하며 `$humanize-korean`으로 호출할 수 있습니다.

새 3개는 고정 원본 안내에 연결하는 Codex용 번들 스킬입니다. kr-patch-qa의 상세 QA 표준은 사용 시 원본에서 읽으며, 템플릿 파일과 emucap MCP·에뮬레이터 설치는 해당 작업을 요청할 때 수행합니다. 스킬 설치만으로 런타임 설치나 게임 검증을 완료하지 않습니다.

SNS 운영 흐름과 기존 미디어·윤문 스킬의 구분은 [SNS 스킬 묶음](docs/SNS_SKILLS.md)을 확인하세요. 새 13개는 계정 연결 없이 초안을 작성하며 게시·DM을 자동 전송하지 않습니다.
