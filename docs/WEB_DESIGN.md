# 웹 디자인 스킬 선택과 설치

[릴스](https://www.instagram.com/reels/DhAI98ooevc/)에 소개된 도구 5종을 2026-12-27에 검토했다. Hairline이 작업에 따라 두 스킬로 나뉘어 총 6개를 관리한다. 기존 프로젝트에서는 먼저 디자인 시스템과 컴포넌트를 확인하고, 필요한 스킬만 선택한다.

| 요청 예시 | 설치 내용과 원본 |
|---|---|
| `$astryx 기존 React 폼을 Astryx 컴포넌트에 대응시켜 줘` | [Meta Astryx](https://github.com/meta/astryx/tree/ee049cfd2b2846ce46bf9e89be9e9b0d0337e2c7) · MIT. 프로젝트 로컬 CLI를 쓰는 자체 안내서 |
| `$hallmark 사진 없이 기술 블로그에 맞는 테마를 골라 줘` | [Hallmark](https://github.com/Nutlope/hallmark/tree/04977e15f3dfd6ee4b74c887dac3eb52665d6c92/skills/hallmark) · MIT. 50개 테마, 로컬 검사 도구 |
| `$21st-ui 요금 카드 검색어를 먼저 보여 줘` | [21st MCP](https://github.com/21st-dev/magic-mcp/tree/d64bbc3047ffab8e35991da70fbccb271f5d9b34) · ISC. 검색과 선택을 위한 자체 안내서 |
| `$hairline-create 포인터에 반응하는 선으로 상자를 그려 줘` | [Hairline Create](https://github.com/lucasmarkes/hairline/tree/034f4bf9902c6adcf3cf39d82f85e6010cb4e094/skills/hairline-create) · MIT. HTML 생성과 검증 |
| `$hairline-adopt 내가 만든 mark.svg를 선 그림으로 바꿔 줘` | [Hairline Adopt](https://github.com/lucasmarkes/hairline/tree/034f4bf9902c6adcf3cf39d82f85e6010cb4e094/skills/hairline-adopt) · MIT. Create도 함께 설치 |
| `$unslop 대시보드의 간격과 색부터 모션까지 검수해 줘` | [Unslop](https://github.com/heydamir/unslop/tree/86c7e48a902b3ebab404a79489efdf16ae068773/skills/unslop) · Damir Sokolovsky, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). 9단계 화면 검토 |

## 설치와 업데이트

저장소 루트에서 아래 명령을 실행한다. 재실행하면 변경된 스킬만 백업 후 교체한다. 원본을 한 번 받아 두었다면 `--offline`을 붙일 수 있다.

```powershell
python -X utf8 install.py --skill astryx --skill hallmark --skill 21st-ui --skill hairline-adopt --skill unslop
```

[매니페스트](../skills-lock.json)에 검토한 커밋을 기록했다. 설치기는 Hallmark, Hairline 두 항목과 Unslop의 지정 폴더를 내려받고 설치본의 SKILL.md 앞부분에 출처와 로컬 우선 지침을 추가한다. 원본 캐시와 실행 스크립트는 그대로 둔다. 이 지침은 에이전트가 따를 절차이며 스크립트의 네트워크 권한을 차단하지 않는다.

## 선택 도구와 주의점

- **Astryx**는 프로젝트의 Core와 CLI 버전을 맞춘다. Windows에서 Node 24.22.0과 Core·CLI 0.7.36으로 `Button` 문서를 조회했다. 이 CLI는 Node 22.13 이상이 필요하다. 두 패키지가 명시된 `package.json`이 있는 프로젝트에서 로컬 실행 파일을 사용한다. 프로젝트 밖에서는 단순 조회도 사용자 홈에 별도 스킬과 Claude 링크를 만들 수 있다. 중복되면 경로와 직접 편집 여부를 먼저 확인한다. CLI가 만든 사본만 백업하고 삭제를 결정한 경우 공식 `astryx init --user --remove-agents`로 자동 관리를 끌 수 있다. 다른 에이전트의 링크도 제거되므로 설치기가 이 명령을 실행하지 않는다.
- **21st.dev**는 구 Magic 서버를 대체한 [공식 원격 MCP](https://github.com/21st-dev/magic-mcp)를 사용한다. 연결을 원하는 사용자만 `codex mcp add 21st --url https://21st.dev/api/mcp` 실행 후 `codex mcp login 21st`로 직접 OAuth를 승인한다. 기존 연결이 있다면 재사용한다. [제공자 안내](https://github.com/21st-dev/magic-mcp/blob/d64bbc3047ffab8e35991da70fbccb271f5d9b34/skills/21st/SKILL.md)에 따르면 검색과 미리보기는 무료다. 코드 조회는 할당량을 차감하므로 사용 전 현재 한도와 비용을 확인하고 승인을 받는다. 공개 검색어만 보내며 비공개 코드, 화면, 토큰을 보내거나 디자인을 게시하지 않는다. 각 결과의 사용권을 따로 확인한다.
- **로컬 도구**는 Node를 사용한다. Hallmark의 Together AI 이미지 생성, Hairline의 브라우저 도구 설치, Unslop의 외부 리소스 캡처는 사전 확인이 필요하다. 출처를 검토한 SVG와 페이지를 사용하고 모션을 줄인 환경과 키보드 동작도 확인한다. 기존 화면 회귀 검사는 `frontend-testing-debugging`으로 이어 간다.

## 검증 범위

Windows에서 선택 설치, 오프라인 재설치, Hallmark 테마 50개 조회, Hairline 예제 HTML 생성과 정적 검사, 오프라인 Chrome에서 포인터 이동 전후의 SVG 화면 변화, 합성 SVG 도형 판독, Unslop의 로컬 페이지 HTML·PNG 캡처를 확인했다. 캡처에는 임시 Playwright Core와 Chrome을 사용했다. 실제 서비스 디자인 품질, Astryx 앱 전체 빌드, 21st.dev 로그인 및 원격 검색, 유료 생성은 검증 범위에서 제외했다.
