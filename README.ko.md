<p align="center">
  <img src="docs/assets/logo.svg" alt="NodePulse logo" width="112">
</p>

<h1 align="center">NodePulse</h1>

<p align="center">
  <a href="README.md">简体中文</a> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.en.md">English</a> · <a href="README.ja.md">日本語</a> · <b>한국어</b> · <a href="README.ru.md">Русский</a>
</p>

<p align="center">
  <a href="https://nodepulse.badhope.top/"><img alt="사이트 온라인" src="https://img.shields.io/badge/site-online-17352d?style=flat-square"></a>
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-c45a38?style=flat-square"></a>
  <a href="https://github.com/badhope/nodepulse/actions/workflows/refresh.yml"><img alt="Refresh nodes" src="https://img.shields.io/github/actions/workflow/status/badhope/nodepulse/refresh.yml?branch=main&style=flat-square&label=refresh"></a>
  <a href="https://nodepulse.pages.dev/"><img alt="Cloudflare Pages" src="https://img.shields.io/badge/host-Cloudflare%20Pages-f38020?style=flat-square&logo=cloudflare&logoColor=white"></a>
</p>

**NodePulse**는 30분마다 300개 이상의 공개 구독 소스에서 Clash 노드를 모으고, Mihomo로 하나씩 실측해 아직 살아 있는 노드만 남깁니다. 이어서 출구 IP, 순도, 12개 서비스 연결, 10개 플랫폼 잠금해제, 다운로드 속도를 점검하고 Clash / Mihomo / sing-box / v2rayN / Shadowrocket / Surge / Loon / Quantumult X / Stash용 구독을 생성합니다.

트래픽을 팔지 않고, 유료 공항을 추천하지 않으며, 노드를 직접 호스팅하지도 않습니다. 공개 소스에서 쓸 수 있는 것만 정리합니다.

## 온라인 주소

| 항목 | 주소 | 설명 |
| --- | --- | --- |
| 웹사이트 | <https://nodepulse.badhope.top/> | Cloudflare Pages 본사이트, 예비 주소 <https://nodepulse.pages.dev/> |
| Clash / Mihomo | `https://nodepulse.badhope.top/clash.yaml` | 실측 출구 지역별 그룹, `PROXY` / `AUTO` 포함 |
| 라이트 구독 | `https://nodepulse.badhope.top/clash-lite.yaml` | 지연 시간이 가장 낮은 상위 30개 노드 |
| 안정 우선 | `https://nodepulse.badhope.top/clash-stable.yaml` | 2회 연속 생존 이상 |
| 순도 우선 | `https://nodepulse.badhope.top/clash-pure.yaml` | 순도 B 등급 이상(60 이상) |
| AI 전체 | `https://nodepulse.badhope.top/clash-ai.yaml` | ChatGPT 전체 + Claude + Gemini |
| 미디어 전체 | `https://nodepulse.badhope.top/clash-media.yaml` | Netflix + Disney+ 전체 + YouTube + TikTok |
| 아시아 전용 | `https://nodepulse.badhope.top/clash-asia.yaml` | 홍콩 / 대만 / 일본 / 한국 / 싱가포르 / 마카오 |
| 고속 우선 | `https://nodepulse.badhope.top/clash-fast.yaml` | 다운로드 ≥ 1.5 MB/s |
| 아시아 고속 | `https://nodepulse.badhope.top/clash-asia-fast.yaml` | 아시아 노드 및 다운로드 ≥ 1.5 MB/s |
| sing-box | `https://nodepulse.badhope.top/singbox.json` | 고정 설정, mixed 인바운드 `127.0.0.1:2080` |
| 범용 Base64 | `https://nodepulse.badhope.top/v2ray.txt` | v2rayN / Shadowrocket / NekoBox 등 |
| 스마트 구독 `/sub` | Cloudflare Worker가 User-Agent에 따라 Clash / Surge / Shadowrocket / Stash / Quantumult X / Loon / sing-box / v2rayN / Xray를 자동 반환, `?format=` 지원. 이전 라운드 생존 재검사 풀(최대 80개) 포함. 2개 노드 비교, 12가지 사용자 지정 내보내기 형식과 6가지 라우팅 규칙 프리셋도 지원합니다. 사용자 지정 JS 필터 표현식과 선택적 새로 고침 Webhook도 지원합니다. |
| Android APK | <https://github.com/badhope/nodepulse/releases/latest/download/nodepulse-android.apk> | 고정 서명 APK, 설치 방법은 사이트의 Android 탭 참고 |

## 스크린샷

| 개요 | 노드 |
| --- | --- |
| ![개요](docs/screenshots/overview.webp) | ![노드](docs/screenshots/nodes.webp) |
| **지역** | **상태 점검** |
| ![지역](docs/screenshots/regions.webp) | ![상태 점검](docs/screenshots/check.webp) |
| **구독 및 사용자 지정 내보내기** | **Android 클라이언트** |
| ![구독](docs/screenshots/subscribe.webp) | ![Android](docs/screenshots/download.webp) |

<p align="center">
  <img src="docs/screenshots/mobile.webp" alt="모바일 개요" width="280">
  <br>
  <sub>모바일 반응형 레이아웃</sub>
</p>

## 다른 점

- **정말 측정합니다**: Mihomo로 모든 노드를 `generate_204`에 연결해 보고, 이름으로 지역을 알 수 없는 노드는 실제 출구로 확인합니다. 구독 소스에 적힌 내용을 그대로 퍼 나르지 않습니다.
- **실제 점검 데이터**: 생존 노드마다 출구 IP, ISP / ASN, 호스팅·프록시 여부, A–D 순도, 12개 서비스 연결, 10개 플랫폼 잠금해제(지역·전체/부분 단계 포함), 단일 연결 다운로드 속도, 48회 생존·지연 기록을 남기고, 표기 지역과 실제 출구 국가가 다르면 따로 표시합니다.
- **완전 자동**: 30분마다 갱신, 8시간마다 새 소스 탐색, 파싱 → 실측 → 점검 → 생성 → 배포까지 GitHub Actions에서 처리하고 Cloudflare Pages에 올립니다. `main`은 GitHub / Gitee / GitCode에 함께 동기화됩니다.
- **외부 변환 서비스 없음**: 공유 링크 파싱, sing-box 아웃바운드와 설정 생성은 저장소에 포함된 오픈소스 [submorph](https://github.com/Juwan-Hwang/submorph)(Rust → WebAssembly, MIT)로 수집기와 브라우저 모두에서 로컬 처리합니다.

## 주요 기능

| 영역 | 내용 |
| --- | --- |
| 수집과 정리 | GitHub 저장소, 웹 직링크, 일일 게시글 소스를 병렬로 수집. Clash YAML, Base64 구독, `vless` / `vmess` / `trojan` / `ss` / `hysteria2` / `tuic` 공유 링크 지원. 중복 제거, 사설 IP 필터, 플러그인·열거형 필드 정리. |
| 실측과 선별 | 노드별 지연 측정. 지역은 이름이 아니라 실제 출구 국가 기준. 지역별 최소·최대 할당으로 한 지역 독점 방지. `streak` 연속 생존 횟수 기록, 회차당 최대 200개 노드 유지. |
| 상태 점검 | 출구 IP / 국가, ISP / ASN, IP 유형, 사기 점수 기반 순도(A/B/C/D), Google / YouTube / GitHub / ChatGPT / Claude / Gemini / Netflix / Disney+ / TikTok / Spotify / Telegram / X 12개 서비스 연결, 표기 지역 일치 여부. |
| 구독과 내보내기 | `clash.yaml`, `clash-lite.yaml`, `clash-stable.yaml`, `clash-pure.yaml`, `clash-ai.yaml`, `clash-media.yaml`, `clash-asia.yaml`, `clash-fast.yaml`, `clash-asia-fast.yaml`, `v2ray.txt`, `shadowrocket.txt`, `surge.conf`, `surfboard.conf`, `quantumultx.conf`, `loon.conf`, `shadowrocket.conf`, `stash.yaml`, `egern.yaml`, `xray.json`, `uri.txt`, `singbox.json`, `proxies.json`. 사용자 지정 구독에서 지역·프로토콜·연속 생존·순도·플랫폼 잠금해제·이름 포함/제외 키워드·개수를 선택해 Clash / Mihomo 또는 sing-box JSON 생성. |
| 웹 화면 | 개요, 노드, 지역, 점검, 구독, IP 점검, Android, FAQ 8개 화면. 다중 선택·플랫폼 잠금해제·속도 필터, 용도 프리셋(AI 전체 / 스트리밍 / 소셜 / 고순도 / 안정 / 저지연 / 고속 / 신규), 노드 상세 창(속도·잠금해제 상세), 24시간 생존 막대, 공유 가능한 필터 hash. |
| 자동 탐색 | GitHub 저장소·코드 검색과 비 GitHub 사이트, Bing 검색, 외부 링크를 수집. 후보는 같은 파서와 Mihomo 샘플 실측을 통과해야 등록되며, 갱신이 멈췄거나 깨진 자동 게시글 소스는 자동 삭제. |
| 로컬 속도 재측정과 소스 상태 | IP 점검에 브라우저 기반 로컬 네트워크 재측정 추가(3회 지연·지터, 1.5MB 다운로드, 512KB 업로드, Cloudflare 공개 엔드포인트 직접 호출, 수집기 평균과 비교 및 결과 복사). 푸터 소스 상태는 정상/웹 소스 수와 이전 대비 신규 실패·복구·지속 실패를 표시. 모바일 노드·비교·QR 대화상자는 하단 시트로 전환. |
| Android | 독립 WebView 클라이언트 v0.14.0: Clash 원탭 실행, Android 공유 시트, 사용자 설정 저장, 오프라인 재시도, 셸 업데이트 안내. v0.11.0부터 고정 서명이라 덮어쓰기 설치가 됩니다. |

## 데이터 흐름

```mermaid
flowchart LR
    A["공개 구독 소스<br/>300+ GitHub / 웹 / 일일 게시글"] --> B["수집 및 정리<br/>YAML · Base64 · 공유 링크"]
    B --> C["Mihomo 노드 실측<br/>지연 · 생존"]
    C --> D["실제 출구 지역<br/>Cloudflare trace"]
    D --> E["노드 상태 점검<br/>출구 IP · 순도 · 12개 서비스"]
    E --> F["스냅샷과 구독 생성<br/>data.json · clash*.yaml · singbox.json"]
    F --> G["Cloudflare Pages<br/>nodepulse.badhope.top"]
    F --> H["GitHub Actions<br/>30분마다 갱신 · 3곳 미러"]
```

## 빠른 시작

1. <https://nodepulse.badhope.top/>에 접속해 **Clash에 바로 추가**를 누르거나 구독 주소를 Clash Verge Rev / Clash Meta for Android / FlClash에 복사합니다.
2. sing-box 사용자는 <https://nodepulse.badhope.top/singbox.json>을 바로 불러오거나 구독 탭에서 사용자 지정 설정을 만듭니다.
3. Android는 사이트의 Android 탭에서 APK를 받습니다. WebView 클라이언트는 사이트와 다운로드만 담당하며 노드 설정을 내장하지 않습니다.

## 로컬 실행

**Python 3.11+**, **Node.js 18+**(내장 submorph 엔진용), 실행 가능한 **Mihomo**가 필요합니다. `site/vendor/submorph/`는 저장소에 포함되어 있어 `npm install`이나 변환 엔진 다운로드가 필요 없습니다.

```bash
python3 -m pip install -r collector/requirements.txt
python3 collector/collect.py --mihomo /path/to/mihomo --max-alive 200
python3 -m unittest discover -s collector/tests -v
```

주요 옵션:

| 옵션 | 기본값 | 설명 |
| --- | --- | --- |
| `--project-root` | 스크립트 상위 디렉터리 | 프로젝트 루트, 출력은 그 아래 `site/` |
| `--mihomo` | `MIHOMO_BIN` 환경 변수 | Mihomo 실행 파일 경로 |
| `--timeout-ms` | `4000` | 노드별 지연 측정 시간 제한 |
| `--workers` | `256` | 동시 측정 작업 수 |
| `--max-alive` | `200` | 유지할 생존 노드 최대 개수 |

모든 소스가 실패하거나 생존 노드가 하나도 없으면 기존 구독과 페이지 스냅샷을 유지하고 0이 아닌 코드로 종료합니다. 빈 결과로 운영 데이터를 덮어쓰지 않습니다.

## 프로젝트 구조

```text
collector/                    수집, 정리, 측정, 상태 점검, 자동 탐색
  collect.py                  수집 파이프라인과 구독 생성
  outputs.py                  22개 고정 산출물 생성, 공용 정책/규칙 및 실제 개수 메타데이터
  selfcheck.py                생성 후 자체 검증(파싱, 정책/규칙, 개수, 스냅샷 일치)
  sources_builtin.json        내장 GitHub 소스 290개
  submorph_client.py          상주 Node/submorph 변환 클라이언트
  version.py                  버전 단일 소스
  discover.py                 GitHub 소스 탐색
  discover_web.py             웹 / 일일 게시글 소스 탐색
  submorph_bridge.mjs         내장 엔진을 호출하는 상주 Node 브리지
  tests/                      오프라인 단위 테스트
site/                         정적 사이트와 생성 결과물
  assets/                     page stylesheet and 8 ordered classic script modules (core/overview/nodes/node/ip/status/custom/shell); index.html references auto-stamped with ?v=<snapshot version>
  vendor/submorph/            내장 오픈소스 변환 엔진(MIT, WASM)
  _headers                    Cloudflare Pages 캐시·보안 헤더
android/                      Android WebView 클라이언트(Gradle + Java)
.github/workflows/            refresh / discover / android / cloudflare 배포
ops/cloudflare-scheduler/    Cloudflare Worker Cron(30분마다 갱신, 하루 3회 탐색)
docs/                         소스 목록, 스크린샷, 브랜드 자산
CHANGELOG.md                  업데이트 기록
```

## 문서

- [소스 목록](docs/SOURCES.md)
- [업데이트 기록](CHANGELOG.md)
- [简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [Русский](README.ru.md)
- [MIT License](LICENSE)

## 면책 고지

- 무료 공개 노드는 매우 불안정하며 몇 분 만에 끊길 수 있습니다. 이는 고장이 아니라 정상입니다.
- 이런 노드에서 민감한 계정에 로그인하거나 비밀번호·인증 코드를 입력하거나 카드를 등록하거나 결제하지 마세요.
- 이 프로젝트는 네트워크 도구와 자동화 학습용입니다. 거주 지역의 법률과 네트워크 정책을 지켜 주세요.

## 라이선스

[MIT](LICENSE) © 2026 badhope
