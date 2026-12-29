# HyperFrames 파일 심볼릭 링크와 미디어 입력 검사

2026-12-29에 [이전 배포본](https://github.com/GimoXagros/ai-work-skills/releases/tag/v2026.12.27.1)의 HyperFrames 0.10.63과 [현재 매니페스트](../integrations-lock.json)의 0.10.79를 같은 원본 테스트로 확인했다. Windows에서 파일 링크를 만들 때 `EPERM`이 발생하면 아래 설정을 확인한다. POSIX 전용 검사는 Windows 개발자 모드를 켜도 건너뛰므로 Linux에서 실행한다.

## Windows에서 일반 사용자로 검사하기

1. Windows 설정에서 **시스템 → 고급 → 개발자용 → 개발자 모드**를 찾는다. Windows 11 25H2 이전 버전에서는 **시스템 → 개발자용**을 연다. 설정 검색창에 ‘개발자 모드’를 입력해도 된다.
2. 파일 심볼릭 링크 생성이 필요한 PC에서만 개발자 모드를 켜고 관리자 확인을 완료한다. 장치 포털과 장치 검색은 필요 없다. 조직에서 관리하는 설정이 잠겨 있으면 관리자에게 문의한다.
3. 일반 권한 PowerShell에서 아래 명령을 실행한다. 개발자 모드는 PC 전체에 적용된다. 검사가 끝난 뒤 같은 위치에서 끌 수 있으며, 이 경우 일반 권한의 링크 생성이 다시 거부될 수 있다. 설치기는 이 설정을 변경하지 않는다.

[Microsoft 개발자 모드 안내](https://learn.microsoft.com/en-us/windows/apps/get-started/enable-your-device-for-development) · [일반 권한의 파일 링크 생성 조건](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-createsymboliclinkw)

### 설치된 플러그인에서 재현

Node.js 24, FFmpeg와 FFprobe를 PATH에서 사용할 수 있어야 한다. 두 링크 검사를 모두 실행하려면 FFmpeg의 `drawtext` 필터가 필요하다. 전체 검사에는 Python 3와 NumPy도 필요하다. 아래 명령은 설치 폴더를 읽고, 테스트는 임시 폴더에 합성 미디어를 만든다.

```powershell
$root = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$version = '0.10.79'  # 이전 설치본은 '0.10.63'
$scripts = Join-Path $root "plugins/cache/ai-work-skills/hyperframes/$version/skills/hyperframes/scripts"
node --test --test-name-pattern="mark replaces a link|overlay and region replace links" "$scripts/locate.test.mjs"
node --test "$scripts/locate.test.mjs" "$scripts/literal-media-paths.test.mjs"
```

첫 명령은 **2개 통과, 실패 0개, 건너뜀 0개**여야 한다. 두 번째 명령에서 Windows는 POSIX 항목 1개만 건너뛴다. 다른 항목도 건너뛰면 출력된 사유와 도구 경로를 확인한다. 버전별 설치 경로를 찾지 못할 때는 플러그인이 설치된 경로나 원본 체크아웃의 `skills/hyperframes/scripts`를 지정한다.

## 실행 결과

| 고정 원본 | Windows 11 x64 | Ubuntu 24.04 x64 | Linux 실행 근거 |
|---|---|---|---|
| [0.10.63](https://github.com/heygen-com/hyperframes/tree/78f4432694ed91817a9be6b62e2c02fb46026855) | 16 통과, 1 건너뜀 | 17 통과, 0 건너뜀 | [이전 배포본 검사](https://github.com/GimoXagros/ai-work-skills/actions/runs/52539710311/job/162554061563) |
| [0.10.79](https://github.com/heygen-com/hyperframes/tree/dab047359998ab4202982707096d40d4f28e1cd0) | 16 통과, 1 건너뜀 | 17 통과, 0 건너뜀 | [현재 고정 원본 검사](https://github.com/GimoXagros/ai-work-skills/actions/runs/52539710311/job/162554061910) |

네 실행 모두 실패는 0개였다. Windows에서는 기존 설치본 0.10.63과 별도 체크아웃 0.10.79를 사용했다. 두 버전 모두 Node.js 24.22.0에서 실행했다. Windows는 NTFS, FFmpeg 9.0.2와 임시 Fontconfig 설정을 사용했다. Linux는 GitHub Actions에서 FFmpeg·FFprobe 6.1.1, NumPy 1.26.4로 실행했다.

- [파일 링크 검사](https://github.com/heygen-com/hyperframes/blob/dab047359998ab4202982707096d40d4f28e1cd0/skills/hyperframes/scripts/locate.test.mjs#L75-L111)에서 개발자 모드를 켜기 전 0.10.63은 두 테스트 모두 링크 생성 시 `EPERM`으로 중단됐다. 설정 후 두 버전에서 `mark`, `overlay`, `region`은 링크 대상의 내용을 보존하고 출력 위치의 링크를 일반 PNG로 교체했다. 0.10.63에서는 별도로 `check.png`, `gv.png`, `gh.png`, `gc.png`의 링크 태그 `0xA000000C`, 원래 대상의 SHA-256 일치와 결과 PNG 디코딩을 확인했다.
- [POSIX 검사](https://github.com/heygen-com/hyperframes/blob/dab047359998ab4202982707096d40d4f28e1cd0/skills/hyperframes/scripts/literal-media-paths.test.mjs#L321-L457)는 임시 셸 스크립트로 FFmpeg·FFprobe 호출 인자를 기록하고 실제 실행 파일로 전달한다. 합성 영상과 이미지 처리, 자막 기반 자르기, 모션 비교, 영역 표시, 오디오 추출을 실행했다. 원본 테스트는 입력을 읽는 호출이 10건 이상이고 각 입력 앞에 파일 프로토콜과 허용 형식 목록 제한이 지정됐는지 확인한다.
- [GitHub Actions 워크플로](../.github/workflows/hyperframes.yml)는 두 원본을 따로 받아 실행한다. POSIX 검사 통과 기록이 없거나 건너뛴 항목이 있으면 실패 처리한다. GitHub의 **Actions → HyperFrames media checks → Run workflow**에서 다시 실행할 수 있다.

검증 범위는 위 원본 테스트 두 파일이다. WSL은 설치하지 않았으며 전체 영상 제작이나 외부 API 호출은 수행하지 않았다.
