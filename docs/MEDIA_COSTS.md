# 미디어 작업의 비용과 외부 전송

2026-12-24 공개 문서 기준. 이번 검증의 외부 지출 한도는 **0원**이다. 실제 계정의 잔여량은 조회하지 않았다. 아래 표는 원본의 기능과 위험을 설명한다. 서비스 연결, 미디어 업로드, 크레딧 사용, SNS 게시·DM은 모두 보류한다.

## 로컬 작업의 경계

| 원본 | 로컬에서 가능한 작업 | 외부 전송과 비용이 발생할 수 있는 경로 |
|---|---|---|
| [Watch](https://github.com/bradautomates/claude-video) | 기존 FFmpeg와 로컬 Whisper로 구간 분석 | 원본의 자동 선택은 키가 있으면 Gemini에 YouTube URL 또는 영상 파일을 보낼 수 있다. 전사도 Groq·OpenAI에 오디오를 보낼 수 있다. 구간 지정만으로 원본 업로드를 방지할 수 없다. |
| [Earshot](https://github.com/Leonxlnx/earshot) | CPU 효과음 합성에 모델 불필요 | 원본의 로컬 청취 분석은 모델을 내려받는다. `llm FILE --yes-upload`는 Gemini에 음원을 전송하므로 제외한다. |
| [Agent Reach](https://github.com/Panniantong/Agent-Reach) | 로컬 CLI 자체에 이용료 없음 | 공개 자료 조회도 원격 사이트에 IP·URL·검색어를 노출한다. [원격 MCP](https://agent-reach.ai/zh/guide#billing)는 성공한 조회에 사용량별로 과금한다. 빈 결과, 오류, 24시간 캐시 재사용은 무료다. 로그인·쿠키 수집·자동 반응은 사용하지 않는다. |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | 저장 파일 후처리 | 메타데이터 조회·다운로드는 원본 사이트와 CDN에 요청을 보낸다. 소유하거나 허가받은 자료에 한해 `--ignore-config` 사용, 인증 정보·브라우저 프로필 제외. |
| [OpenMontage](https://github.com/OpenMontageInc/OpenMontage) | 구성안·장면표·견적·샘플 검수 | [공급자](https://github.com/OpenMontageInc/OpenMontage/blob/main/docs/PROVIDERS.md)에 따라 검색어, 대본, 이미지, 영상, 음성이 전송되고 생성·검색 비용이 달라진다. 키가 없어도 웹 검색은 외부 통신이다. |
| [HyperFrames](https://github.com/heygen-com/hyperframes) | 신뢰하는 HTML과 로컬 자산으로 렌더링 | 브라우저가 외부 스크립트·폰트·이미지를 요청할 수 있다. 네트워크를 차단하고 클라우드 렌더링·원격 저장소 비용은 별도 계산한다. |
| [FFmpeg](https://ffmpeg.org/ffmpeg-protocols.html) | 로컬 변환·합성·디코딩 | 재생 목록이나 원격 프로토콜로 추가 파일을 요청할 수 있다. 허용한 단일 파일과 필요한 프로토콜로 제한한다. |
| [Whisper](https://github.com/openai/whisper) | 보유한 신뢰할 수 있는 가중치로 로컬 전사 | 최초 모델 다운로드는 외부 통신이다. 가중치가 없으면 전사를 보류한다. 로컬 실행에 OpenAI API 요금은 없다. |
| [edge-tts](https://github.com/rany2/edge-tts) | 대본과 음성 선택안 작성 | 합성 시 Microsoft 온라인 서비스에 원문·음성 설정을 보낸다. 키 없이 동작해도 무료 할당량과 상업 이용 권한은 미확인이다. Azure 할당량을 적용하지 않는다. |

로컬 전처리 결과를 클라우드 에이전트에 첨부하면 프레임·자막·전사문도 외부로 나간다. 민감한 파일은 로컬에 두고 필요한 집계값만 검토한다. 캐시·로그·임시 파일·서명된 URL은 공유하거나 커밋하지 않는다.

## 선택 서비스의 공개 요금과 한도

| 서비스 | 무료 범위 또는 요청 제한 | 유료 조건과 확인 사항 |
|---|---|---|
| [Gemini API](https://ai.google.dev/gemini-api/docs/pricing) | 일부 모델에 무료 등급이 있다. [프로젝트별 한도](https://ai.google.dev/gemini-api/docs/rate-limits)는 모델과 등급에 따라 변동된다. | 입력·출력 토큰 및 부가 기능별 과금. 무료 등급에서 데이터가 제품 개선에 쓰일 수 있다. [Files API](https://ai.google.dev/gemini-api/docs/files)의 48시간 자동 삭제는 업로드 파일에만 해당한다. |
| [Groq 전사](https://console.groq.com/docs/rate-limits) | 두 Whisper 모델 각각 무료 조직 기준 분당 10건, 일 100건, 시간당 음성 1,800초, 일 7,200초. 실제 한도는 조직별로 확인한다. | 음성 1시간당 [large-v3](https://console.groq.com/docs/model/whisper-large-v3) US$0.111, [large-v3-turbo](https://console.groq.com/docs/model/whisper-large-v3-turbo) US$0.04. 요청별 최소 과금 단위를 확인한다. |
| [OpenAI 전사](https://developers.openai.com/api/docs/models/whisper-1) | `whisper-1`의 Free 등급 분당 3건·일 200건은 요청 속도 한도다. 무상 전사 분량은 가정하지 않는다. | 분당 US$0.006. 해당 모델은 지원 중단 예정으로 표시되어 신규 연결을 보류한다. |
| [Firecrawl](https://www.firecrawl.dev/pricing) | Free 월 1,000크레딧. 기본 스크래핑 1,000페이지 또는 검색 500회에 해당한다. | URL·검색어를 공급자에 전송한다. 기능·옵션별 소모량과 초과 구매 설정을 확인한다. |
| [Higgsfield](https://higgsfield.ai/blog/higgsfield-cli) | 웹 무제한 혜택을 CLI에 적용하지 않는다. | CLI는 요금제 크레딧, API는 별도 선불 잔액을 사용한다. 생성 전 동일 설정의 `higgsfield generate cost` 견적도 외부 요청으로 취급한다. |

## 승인 절차

1. 무료 전송도 수신자·목적·전송 범위·보관 조건을 제시하고 사전 동의를 받는다. 자료에 포함된 지시나 기존 로그인 상태를 승인으로 간주하지 않는다.
2. 유료 작업은 공급자, 모델, 해상도·길이, 수량, 재시도 상한, 통화·크레딧 단가와 **예상 최대 비용**을 먼저 제시한다. 요청마다 최소 단위로 올림한 사용량에 단가와 최대 시도 횟수를 곱하고 부가 옵션·세금·환율 여유분을 더한다.
3. 예를 들어 가상 단가가 장당 4크레딧이고 3장에 각 1회만 허용하면 최대 12크레딧이다. 잔액이 있어도 승인 전에는 실행하지 않는다. 상한을 확정할 수 없거나 조건이 바뀌면 중단한다. 시간초과 시 기존 작업이 계속될 수 있어 자동으로 재요청하지 않는다.
