<p align="center">
  <img src="docs/assets/logo.svg" alt="NodePulse 로고" width="96">
</p>

<h1 align="center">NodePulse</h1>

<p align="center"><b>30분마다, 살아 있는 노드만 남깁니다.</b></p>

<p align="center">
  <a href="README.md">简体中文</a> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.en.md">English</a> · <a href="README.ja.md">日本語</a> · <b>한국어</b> · <a href="README.ru.md">Русский</a>
</p>

<p align="center">
  <a href="https://nodepulse.badhope.top/"><img alt="사이트 온라인" src="https://img.shields.io/badge/site-online-17352d?style=flat-square"></a>
  <a href="https://github.com/badhope/nodepulse/releases"><img alt="Release" src="https://img.shields.io/github/v/release/badhope/nodepulse?style=flat-square&color=c45a38"></a>
  <a href="https://github.com/badhope/nodepulse/actions/workflows/refresh.yml"><img alt="30분마다 자동 새로고침" src="https://img.shields.io/github/actions/workflow/status/badhope/nodepulse/refresh.yml?branch=main&style=flat-square&label=refresh"></a>
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-17352d?style=flat-square"></a>
</p>

<p align="center">
  <a href="https://nodepulse.badhope.top/"><img src="docs/screenshots/demo.gif" alt="NodePulse 실제 화면 데모: 개요, 노드 필터, 상태 상세, 구독 생성, IP 점검" width="880"></a>
  <br>
  <sub>실제 화면: 개요 → 노드 필터 → 상태 상세 → 구독 생성 → IP·속도 점검</sub>
</p>

**NodePulse**는 30분마다 **370+ 개 공개 구독 소스**에서 Clash 노드를 모으고, Mihomo로 하나씩 실측해 아직 살아 있는 노드만 남깁니다. 살아남은 노드는 실제 출구 IP, 순도, 12개 서비스 연결성, 10개 플랫폼 잠금 해제, 다운로드·업로드 속도, SSH 22, DNS 리졸버 지역까지 점검한 뒤 주요 클라이언트에 바로 불러올 수 있는 **22개 구독**으로 정리됩니다.

트래픽 판매도, 유료 공항 추천도, 노드 호스팅도 없습니다. 공개 소스에서 실제로 쓸 수 있는 노드만 측정해 정리합니다.

## 바로 사용해 보기

| 진입점 | 주소 |
| --- | --- |
| 🌐 라이브 사이트 | **<https://nodepulse.badhope.top/>** (미러: <https://nodepulse.pages.dev/>) |
| ⚡ 스마트 구독 | `https://nodepulse.badhope.top/sub` (클라이언트에 맞춰 자동 선택, `?format=surge`로 지정 가능) |
| 🧩 Clash / Mihomo | `https://nodepulse.badhope.top/clash.yaml` |
| 📦 sing-box | `https://nodepulse.badhope.top/singbox.json` |
| 🤖 안드로이드 앱 | <https://github.com/badhope/nodepulse/releases/latest/download/nodepulse-android.apk> (v0.23.0, 고정 서명으로 덮어쓰기 업그레이드 가능) |

<details>
<summary><b>고정 구독 더 보기 (12개 형식 · 6개 라우팅 템플릿 · 페이지 내 로컬 생성)</b></summary>

| 구독 | 경로 | 어떤 사용자에게 |
| --- | --- | --- |
| 라이트 | `/clash-lite.yaml` | 지연 시간이 가장 낮은 상위 30개 노드 |
| 안정 우선 | `/clash-stable.yaml` | 2회 연속 생존 이상 |
| 순도 우선 | `/clash-pure.yaml` | 순도 B 이상 (≥ 60) |
| AI 전부 통과 | `/clash-ai.yaml` | ChatGPT 전체 해제 + Claude + Gemini 사용 가능 |
| 미디어 전부 통과 | `/clash-media.yaml` | Netflix + Disney+ 전체 해제 + YouTube + TikTok 사용 가능 |
| 아시아 전용 | `/clash-asia.yaml` | 홍콩 / 대만 / 일본 / 한국 / 싱가포르 / 마카오 |
| 속도 우선 | `/clash-fast.yaml` | 다운로드 속도 ≥ 1.5 MB/s |
| 아시아 고속 | `/clash-asia-fast.yaml` | 아시아 노드이면서 다운로드 속도 ≥ 1.5 MB/s |
| 범용 Base64 | `/v2ray.txt` | v2rayN / Shadowrocket / NekoBox |
| 클라이언트별 설정 | `/surge.conf`, `/surfboard.conf`, `/quantumultx.conf`, `/loon.conf`, `/shadowrocket.conf`, `/shadowrocket.txt`, `/stash.yaml`, `/egern.yaml`, `/xray.json`, `/uri.txt`, `/proxies.json` | 해당 클라이언트에 바로 불러오기 |

모든 경로는 `https://nodepulse.badhope.top` 뒤에 붙입니다. 웹의 「구독」 페이지에서는 지역, 프로토콜, 순도, 플랫폼 해제, 속도, SSH 22, DNS 지역, 키워드로 자유롭게 필터링하고 6개 라우팅 템플릿(중국 직결 / AI·미디어·소셜 분리 / AI만 / 미디어만 / 소셜만 / 전체)을 적용해 이름을 바꾸고 12개 형식으로 내보낼 수 있습니다. 변환은 전부 브라우저 안에서 실행됩니다.

</details>

## 왜 써 볼 만한가

- **진짜로 측정**: 모든 노드를 Mihomo로 `generate_204`에 요청합니다. 이름에 지역이 드러나지 않으면 실제 출구로 확인하고, 이전 라운드 생존자와 6라운드 히스토리 회수 풀은 재시험을 통과해야 목록에 돌아옵니다.
- **상태 정보가 촘촘함**: 실제 출구 IP, ISP / ASN, IDC·주거용 여부, A–D 순도, 12개 서비스 연결성, 10개 플랫폼 잠금 해제, 단일 연결 1.5MB 다운로드·512KB 업로드, 패킷 손실, SSH 22, EDNS DNS 지역, 48라운드 생존·지연 기록을 제공하며 신고 지역과 출구 국가가 다르면 따로 표시합니다.
- **완전 자동 무인 운영**: 30분마다 갱신, 8시간마다 새 소스 탐색. 생성 후 `selfcheck.py`가 22개 산출물의 개수와 정책 그룹을 검증해 실패하면 커밋을 막고, 통과하면 Cloudflare Pages에 배포하며 GitHub / Gitee / GitCode를 동기화합니다.
- **브라우저에서 바로 맞춤 설정**: 장면 프리셋(AI 전부 / 스트리밍 / 소셜 / 고순도 / 안정 / 저지연 / 고속 / 이번 라운드 신규), 다중 선택 필터, 노드 2개 × 15개 지표 비교, JS 필터식, 공유 링크·QR 코드. 데이터는 서버로 보내지 않습니다.
- **모바일도 빈틈없이**: 라이트·다크 테마, 노드·비교 하단 시트, 오프라인 재시도, 셸 업데이트 안내. 안드로이드 WebView 앱 v0.23.0은 Clash 원탭 실행, 시스템 공유, 맞춤 설정 저장을 지원합니다.

## 실제 화면

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/overview.webp" alt="NodePulse 개요"><br><sub><b>개요</b> · 생존 노드, 순도 점수, 지역 분포, 48라운드 생존 추이</sub></td>
    <td width="50%"><img src="docs/screenshots/nodes.webp" alt="NodePulse 노드 목록"><br><sub><b>노드</b> · 장면 프리셋, 다중 선택 필터, 카드별 상태 요약</sub></td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/node-detail.webp" alt="NodePulse 노드 상태 상세"><br><sub><b>상태 상세</b> · 출구, 순도, 잠금 해제, 속도, SSH 22, DNS, 24h 추이</sub></td>
    <td><img src="docs/screenshots/subscribe.webp" alt="NodePulse 구독 생성"><br><sub><b>구독·맞춤 생성</b> · 12개 형식, 6개 라우팅, 필터, 이름 변경</sub></td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/ipcheck.webp" alt="NodePulse IP 점검과 로컬 속도 재측정"><br><sub><b>IP 점검·로컬 재측정</b> · 출구 비교 후 다운로드·업로드·지연 실측</sub></td>
    <td><img src="docs/screenshots/download.webp" alt="NodePulse 안드로이드 앱"><br><sub><b>안드로이드</b> · v0.23.0 경량 WebView 셸, 고정 서명 업그레이드</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/screenshots/mobile.webp" alt="NodePulse 모바일 개요" width="260">
  &nbsp;&nbsp;&nbsp;
  <img src="docs/screenshots/mobile-node.webp" alt="NodePulse 모바일 노드 하단 시트" width="260">
  <br>
  <sub>모바일 대응 · 노드 상세 하단 시트</sub>
</p>

## 작동 방식

```mermaid
flowchart LR
    A["370+ 공개 소스<br/>GitHub / 웹 / 일일 글"] --> B["수집과 정리<br/>YAML · Base64 · 공유 링크"]
    B --> C["Mihomo 개별 실측<br/>지연 · 생존"]
    C --> D["실제 출구 정보<br/>지역 · 순도 · 해제 · 속도"]
    D --> E["스냅샷·22개 구독 생성<br/>data.json · 형식별 · 하위 집합"]
    E --> F["selfcheck 게이트<br/>개수 · 정책 그룹 · 스냅샷"]
    F --> G["Cloudflare Pages<br/>nodepulse.badhope.top"]
    F --> H["30분마다 자동 갱신<br/>GitHub / Gitee / GitCode 동기화"]
```

## 핵심 기능

| 영역 | 내용 |
| --- | --- |
| 수집·실측 | GitHub 저장소, 웹 직링크, 일일 글 소스를 병렬로 수집. Clash YAML, Base64, `vless` / `vmess` / `trojan` / `ss` / `hysteria2` / `tuic` 지원. 중복 제거와 사설 주소 필터링, Mihomo 지연 프로브, 실제 출구 기준 지역 분류, 지역별 하한·소프트 쿼터. |
| 노드 점검 | 출구 IP, 지역, ISP / ASN, IP 유형, 부정 점수 기반 A–D 순도, 12개 서비스 연결성, 10개 플랫폼 잠금 해제(지역·전체/부분 등급 포함), 다운로드·업로드 속도, 패킷 손실, SSH 22, EDNS DNS 지역, 지역 일치 여부, 48라운드 기록. |
| 구독·내보내기 | 고정 산출물 22개 + `/sub` 스마트 분배(21개 클라이언트 경로). 페이지 내 생성기는 12개 형식, 6개 라우팅 템플릿, 7개 정렬, 13개 자리표시자 이름 변경, JS 필터식, 사용자 지정 개수를 지원하며 모두 클라이언트에서 처리. URI·Base64는 원문 그대로 출력합니다. |
| 웹 앱 | 8개 뷰: 개요, 노드, 지역, 점검, 구독, IP 점검, 안드로이드, FAQ. 라이트·다크 테마, 장면 프리셋, 다중 필터, 노드 2개 × 15개 지표 비교, QR 코드, 공유 가능한 필터 링크, 하단 소스 상태. |
| 자동화·게이트 | 30분마다 갱신, 8시간마다 새 소스 탐색. 22개 산출물 모두 `selfcheck.py`(JSON·YAML 파싱, 정책 그룹·규칙, 실제 개수와 메타데이터 일치, 내장 스냅샷 일치)를 통과해야 배포합니다. 모든 소스가 실패하면 이전 공개본을 유지합니다. |
| 안드로이드 | 경량 WebView 셸 v0.23.0 (Android 8.0+): Clash 원탭 실행, 시스템 공유, 맞춤 설정을 다운로드 폴더에 저장, 오프라인 재시도, 셸 업데이트 안내. v0.11.0부터 고정 서명이라 덮어쓰기 설치가 됩니다. |

## 로컬 실행

**Python 3.11+**, **Node.js 18+**, 실행 가능한 **Mihomo**가 필요합니다. 오픈소스 변환 엔진은 `site/vendor/submorph/`에 포함되어 있어 `npm install`이 필요 없습니다.

```bash
python3 -m pip install -r collector/requirements.txt
python3 collector/collect.py --mihomo /path/to/mihomo --max-alive 200
python3 -m unittest discover -s collector/tests -v
python3 collector/selfcheck.py --site site
```

주요 인자: `--mihomo`(또는 `MIHOMO_BIN`), `--timeout-ms 4000`, `--workers 256`, `--max-alive 200`. 소스 목록, 구조, 오픈소스 비교는 아래 문서를 참고하세요.

## 문서

- [변경 기록 CHANGELOG](CHANGELOG.md)
- [데이터 소스 목록](docs/SOURCES.md)
- [오픈소스 비교·기능 매트릭스](docs/REFERENCES-PARITY.md)
- [자율 실행 계획](docs/PARITY-MASTER-PLAN.md)
- [MIT License](LICENSE)

## 면책 고지

무료 공용 노드는 매우 불안정하며 몇 분 만에 사라지는 것이 정상입니다. 민감한 계정 로그인, 비밀번호·인증 코드 입력, 카드 등록·결제에 사용하지 마세요. 이 프로젝트는 네트워크 도구와 자동화 학습용이며, 거주 지역의 법률과 네트워크 이용 규칙을 지켜야 합니다.
