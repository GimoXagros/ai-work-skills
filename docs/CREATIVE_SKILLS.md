# 창작·시각화·쇼츠 스킬 사용법

2026-12-27에 검토한 5개 프로젝트의 스킬 8개를 [매니페스트](../skills-lock.json)에 등록했다. 설치기는 각 원본의 지정 커밋을 직접 내려받고 설치본에 로컬 사용 지침과 출처를 추가한다. 기존 웹 디자인 스킬 6개와 함께 선택할 수 있다.

| 프로젝트와 원본 | 호출 예시 | 실행 조건 |
|---|---|---|
| [Antialgorithm](https://github.com/mankidev/antialgorithm/tree/71e13cd50228f9191d941e969ed5cb4b3f952224) | `$antialgorithm 같은 콘셉트로 서로 다른 포스터 구도 세 가지를 제안해 줘` | Python의 `scripts/seed.py visual --no-log`로 기록 없이 시드 생성 |
| [Scrolltide AI Studio](https://github.com/scrolltide/ai-studio-skill/tree/c8c10b236cb6be5ad3bb30e31b51bfe521ad23a8) | `$scrolltide-ai-studio 스크롤에 따라 경로가 그려지는 페이지를 설계해 줘` | 화면 점검에는 Node, Playwright와 브라우저 필요 |
| [Visualize](https://github.com/Aaryan1524/Visualize/tree/7acb74bc8aa800a1290f4f4fcf1f7b352c13e29b) | `$visualize LRU 캐시에서 어떤 항목이 먼저 밀려나는지 보여 줘` | Node 24 이상. 브라우저 검사는 Chrome 또는 Chromium 사용 |
| [Shorts Studio](https://github.com/fahniazz/shorts-studio-skills/tree/63b9d9f9f1d3b43b1cd6a882bb12efff76cc15ee/skills) | `$captions` 단어별 자막, `$cartoon-3d-short` 3D 카툰, `$minecraft-shorts` 해설 대본, `$minecraft-story` 스토리보드 | 제작 방식에 따라 Remotion, three.js, FFmpeg와 별도 작업 프로젝트 필요 |
| [Sprite Stacking](https://github.com/danielwh2/sprite-stacking/tree/ff25a42226608bbe260a7e44b9a68554c56145b4/skills/sprite-stacking) | `$sprite-stacking 직접 그린 네 방향 도면을 16층 스프라이트로 변환해 줘` | Python, Pillow, NumPy. 입력은 위·옆·앞·뒤를 담은 그림 |

## 설치와 업데이트

저장소 루트에서 필요한 이름만 `--skill`로 선택한다. 아래 명령은 신규 8개를 함께 설치한다. 처음에는 GitHub 연결이 필요하다. 이후 원본 캐시가 있으면 `--offline`으로 재설치할 수 있다. 기존 파일이 바뀌면 설치기가 이전 버전을 백업한다.

```powershell
python -X utf8 install.py --skill antialgorithm --skill scrolltide-ai-studio --skill visualize --skill captions --skill cartoon-3d-short --skill minecraft-shorts --skill minecraft-story --skill sprite-stacking
```

Antialgorithm과 Visualize는 저장소 최상위에 스킬을 제공한다. 설치기는 두 원본의 이름과 경로를 확인한 뒤 허용 목록에 있는 파일과 폴더만 캐시에 남긴다. Visualize의 예제는 포함하고 갤러리와 저장소 관리 파일은 제외한다. 설치기 실행만으로 npm 패키지나 음성 모델, Claude 훅, MCP 서버가 설치되지는 않는다.

### Windows에서 선택 도구 준비

PowerShell에서는 아래와 같이 사용자별 환경을 분리할 수 있다. Sprite Stacking은 Python 3.14에서 아래 버전으로 확인했다.

```powershell
$root = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$pixel = Join-Path $root 'toolchains/sprite-stacking'
if (-not (Test-Path $pixel)) { python -m venv $pixel }
& "$pixel/Scripts/python.exe" -m pip install --only-binary=:all: numpy==2.5.5 pillow==13.0.0
& "$pixel/Scripts/python.exe" "$root/skills/sprite-stacking/scripts/views_to_slices.py" views.png slices.png --slices 16 --preview check.png --html viewer.html
```

Visualize는 관리 폴더 밖의 작업 복사본에서 의존성을 설치한다. 다음 예제는 음성 없이 미리보기를 만든다. 생성한 HTML은 복사본의 `dist`에 있다.

```powershell
$trial = Join-Path $env:TEMP ("visualize-" + [guid]::NewGuid())
Copy-Item -LiteralPath "$root/skills/visualize" -Destination $trial -Recurse
Push-Location $trial
try {
    node scripts/setup.mjs
    if ($LASTEXITCODE -eq 0) { node examples/lru-studio/build.mjs --no-voice --preview }
} finally { Pop-Location }
```

## 권한과 사용 범위

- [Scrolltide 라이선스](https://github.com/scrolltide/ai-studio-skill/blob/c8c10b236cb6be5ad3bb30e31b51bfe521ad23a8/LICENSE)는 지침과 스크립트에 MIT를 적용한다. 별도 조건이 적용되는 라이브러리 빌드와 에셋은 개인 및 고객 웹사이트 제작에 사용할 수 있다. 원본과 수정본 모두 템플릿·키트·프롬프트로 재배포하지 않는다. 캐시나 설치 폴더를 공유 패키지에 넣지 않는다.
- 나머지 네 프로젝트는 MIT다. [카툰 모듈의 별도 저작권 표시](https://github.com/fahniazz/shorts-studio-skills/blob/63b9d9f9f1d3b43b1cd6a882bb12efff76cc15ee/skills/cartoon-3d-short/LICENSE)도 유지한다. 게임 그래픽, 캐릭터, 폰트, 음성 등의 사용권은 따로 확인한다.
- Shorts Studio의 Claude 경로와 모델 지정은 Codex에서 설치 위치와 단계별 검토 절차로 해석한다. 개인 파일 경로, 계정 연동, 외부 전송, 유료 생성, 자동 게시는 따로 요청하고 승인한 경우에만 검토한다. 로컬 사용 지침은 스크립트의 실행 권한을 기술적으로 제한하지 않는다.

## 확인한 범위

Windows에서 시드 비기록 실행, Scrolltide의 로컬 시험 페이지 10장 캡처(데스크톱·모바일·모션 감소), Visualize의 LRU 예제 빌드와 모델 관련 테스트 3개, Shorts Studio의 스토리 모듈 테스트 54개, 합성 도형의 16층 변환과 미리보기 생성을 확인했다. Visualize 브라우저 검사도 6단계와 2개 변형을 통과했다. 예제 그림의 단순화 범위에 관한 설명을 추가하라는 권고가 1건 있었다. 쇼츠 전체 렌더링과 게시, 외부 음성 서비스, Linux 실행은 확인하지 않았다.
