# 미디어 실행 환경 점검

2026-12-24 KST 기준. 원본 링크는 검토한 커밋에 고정했다. [저장소 실행 버전](../integrations-lock.json)과 검토한 원본 HEAD, 현재 PC의 설치 버전은 서로 다를 수 있다. 아래 원본 크기는 GitHub Git Trees API의 재귀 조회에서 모든 blob의 size 합계를 MiB로 환산했다. 테스트 자료와 LFS 포인터를 포함하며 설치 용량이나 모델 다운로드 크기로 사용할 수 없다.

| 원본 | 원본 MiB | 실행 조건과 추가 설치 판단 | Windows x64 관측 |
|---|---:|---|---|
| [Watch](https://github.com/bradautomates/claude-video/blob/03ceb42f7fa2c4439aca01752118044baabffb8f/README.md) | 0.43 | Python 3.10+, FFmpeg·ffprobe, 최신 yt-dlp. YouTube는 JS 실행기와 EJS도 점검한다. 원본의 로컬 전사는 `--engine local`로 명시한다. | 원본 플러그인 미설치. 기존 도구를 재사용한다. |
| [Earshot](https://github.com/Leonxlnx/earshot/blob/613c86743cc912c1dbbbf7a8c54ac472184b5b05/README.md) | 43.55 | Python 3.10+, CPU, NumPy·SciPy·soundfile·soxr·Numba. 기본 약 350 MB. WAV 출력 가능, 압축 출력에 FFmpeg 필요. listen은 torch·transformers·librosa와 모델 2개를 추가하며 첫 다운로드 약 1.1 GB, 디스크 약 2.2 GB(원본 추정). | 미설치. 음향 분석과 음성 전사를 분리하고 전사는 Whisper로 처리한다. |
| [Agent Reach](https://github.com/Panniantong/Agent-Reach/blob/1571cbd75eab08709e5ae3781d9e14a2b0ffd893/README.md) | 1.22 | Python 3.10+, requests·loguru·PyYAML. [패키지 정의](https://github.com/Panniantong/Agent-Reach/blob/1571cbd75eab08709e5ae3781d9e14a2b0ffd893/pyproject.toml)가 yt-dlp[default] 2026.8.19를 요구해 기존 고정 버전과 충돌한다. | 미설치. 동일 환경에 설치하지 않는다. |
| [OpenMontage](https://github.com/OpenMontageInc/OpenMontage/blob/4daa0566053be270ee6109dee0b0c940bcce7301/README.md) | 86.20 | Python 3.10+, FFmpeg, Node 22.23.4+ 또는 24.22.1+ 또는 26.12.1+(각 계열 기준). Python requirements와 remotion-composer의 npm 의존성이 별도다. | Node 24.22.2 버전 조건 충족. 전체 설치와 실행은 미검증. |
| [edge-tts](https://github.com/rany2/edge-tts/blob/eae23b11ee3924134bcaa4c6fdd09bfcbba309d3/README.md) | 0.88 | [Python 3.9+, aiohttp·certifi·tabulate·typing-extensions](https://github.com/rany2/edge-tts/blob/eae23b11ee3924134bcaa4c6fdd09bfcbba309d3/pyproject.toml). 합성은 Microsoft 온라인 서비스에 연결한다. edge-playback은 Windows 외 환경에서 mpv도 필요하다. | 미설치·미호출. 오프라인 합성에는 사용할 수 없다. |
| [HyperFrames](https://github.com/heygen-com/hyperframes/blob/3d1ae5b11451c209e8911d5693a745a4f71a93e0/README.md) | 304.85 | Node 22.19+, FFmpeg, 렌더용 헤드리스 브라우저가 필요하다. 브라우저와 글꼴을 사전 확인한다. | CLI 0.10.52 확인. 검토 시작 시 잠금값 0.10.63과 다르다. npm 본체 27.07 MiB(공유 모듈 제외), 기존 플러그인 캐시 2,116.46 MiB. |
| [Whisper](https://github.com/openai/whisper/blob/86098128c0b4f24f0e2aa2994de830614b474227/README.md) | 9.88 | [Python 3.8+](https://github.com/openai/whisper/blob/86098128c0b4f24f0e2aa2994de830614b474227/pyproject.toml), torch·Numba·tiktoken, FFmpeg와 별도 모델. 원본 README의 예상 호환 범위는 3.8–3.11이다. | openai-whisper 20250625 환경 690.36 MiB. Python 3.13.17에서 모듈 도움말 확인. 다국어 base.pt 별도 138.53 MiB. |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp/blob/525b8ebc637f3b8c85172755d6a606bd741b4080/README.md) | 11.82 | [Python 3.11+](https://github.com/yt-dlp/yt-dlp/blob/525b8ebc637f3b8c85172755d6a606bd741b4080/pyproject.toml). 병합과 후처리에 FFmpeg·ffprobe 사용. 일부 사이트에 [EJS와 지원 JS 실행기](https://github.com/yt-dlp/yt-dlp/wiki/EJS)가 필요하다. | 2026.12.12 환경 12.47 MiB. yt-dlp-ejs 패키지 미확인. 실제 사이트 다운로드 미검증. |
| [FFmpeg](https://github.com/ffmpeg/ffmpeg/blob/9631271bd3d94d4e18f0c0e706a4f48884b233ce/README.md) | 92.98 | ffmpeg와 ffprobe를 같은 빌드에서 선택한다. 빌드별 코덱과 필터를 점검한다. | Gyan essentials 9.0.2, bin 302.84 MiB(ffplay 포함). select·scdet·silencedetect 필터 확인. |

PC 크기는 해당 폴더의 파일 길이 합계다. uv 가상환경은 공유 인터프리터·패키지 캐시를 제외하며 하드 링크 때문에 실제 추가 점유량과 다를 수 있다. 미설치 대상의 전체 설치 크기는 미측정이다.

## 호스트별 확인 범위

- **Windows x64**에서 기존 관리 환경을 불러온 PowerShell 기준으로 측정했다. [Codex CLI·데스크톱](https://developers.openai.com/codex/skills/) 각각의 새 세션에서 스킬 탐색과 PATH를 확인한다. [설치기](../install.py)의 기본 위치는 `$CODEX_HOME/skills` 또는 `~/.codex/skills`이며 `~/.agents/skills`를 대신 지정할 수 있다. 같은 스킬을 양쪽에 복제하지 않는다. 자동 선택은 이 점검에서 미검증이다.
- **Linux x64**는 미실행이다. Windows용 관리 바이너리를 복사하지 않는다. OS용 FFmpeg·ffprobe, 격리된 Python과 필요한 CPU 패키지를 준비한다. HTML 렌더링에만 Linux용 Node와 브라우저, 한글 글꼴을 추가 점검한다.
- **[Codex Cloud](https://developers.openai.com/codex/cloud/environments/)** 는 미실행이다. PC의 PATH·모델 캐시가 전달된다고 가정하지 않는다. 환경 준비 단계에서 허가된 의존성을 준비하고 모델 부재 시 전사를 생략한다.
- **[Claude Code](https://code.claude.com/docs/en/skills)** 와 기타 클라이언트는 미실행이다. Claude Code의 `.claude/skills`와 플러그인 설정은 별개다. 공통 SKILL.md 및 상대 경로의 스크립트 지원을 확인하고 전용 훅·MCP·승인을 복사하지 않는다.

## Windows에서 기존 Whisper 진단

이 PC에서는 `whisper.exe --help`가 `uv trampoline failed to canonicalize script path`로 종료했다. 기존 환경의 Scripts를 PATH 첫 위치로 옮겨도 같은 오류가 발생했다. 아래처럼 해당 환경의 Python으로 모듈을 직접 호출해 도움말이 열리는 것을 확인했다. 여러 설치본이 검색되면 원하는 환경을 먼저 확인한다.

```powershell
$py = @(Get-Item "$env:LOCALAPPDATA/Packages/OpenAI.Codex_*/LocalCache/Roaming/uv/tools/openai-whisper/Scripts/python.exe" -ErrorAction SilentlyContinue)
if ($py.Count -ne 1) { throw "관리 환경의 python.exe 경로를 확인하세요." }
& $py[0].FullName -m whisper --help
```

[Whisper](https://openai.com/ko-KR/index/whisper/) 한국어 전사에는 다국어 모델과 `--language ko --device cpu --fp16 False`를 사용한다. 자동 다운로드를 피하려면 `--model`에 검증한 기존 파일 경로를 지정한다. 이 PC의 `~/.cache/whisper/base.pt`는 145,262,807바이트이며 SHA-256은 설치본의 모델 URL에 포함된 `ed3a0b6b1c0edf879ad9b11b1af5a0e6ab5db9205f891f668f8b0e6c6326e34e`와 일치했다. 한국어 합성 테스트용 Windows SAPI Heami 음성도 확인했다. 실행 환경 점검과 실제 처리 결과는 구분한다.
