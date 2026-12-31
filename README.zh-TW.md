<p align="center">
  <img src="docs/assets/logo.svg" alt="NodePulse logo" width="112">
</p>

<h1 align="center">NodePulse · 節點脈搏</h1>

<p align="center">
  <a href="README.md">简体中文</a> · <b>繁體中文</b> · <a href="README.en.md">English</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.ru.md">Русский</a>
</p>

<p align="center">
  <a href="https://nodepulse.badhope.top/"><img alt="網站上線" src="https://img.shields.io/badge/site-online-17352d?style=flat-square"></a>
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-c45a38?style=flat-square"></a>
  <a href="https://github.com/badhope/nodepulse/actions/workflows/refresh.yml"><img alt="Refresh nodes" src="https://img.shields.io/github/actions/workflow/status/badhope/nodepulse/refresh.yml?branch=main&style=flat-square&label=refresh"></a>
  <a href="https://nodepulse.pages.dev/"><img alt="Cloudflare Pages" src="https://img.shields.io/badge/host-Cloudflare%20Pages-f38020?style=flat-square&logo=cloudflare&logoColor=white"></a>
</p>

**NodePulse · 節點脈搏** 每 30 分鐘從 300+ 個公開訂閱源收集 Clash 節點，用 Mihomo 逐節點實測，只留下還在呼吸的節點；順手做一次出口 IP、純淨度、12 項服務連通、10 項平台解鎖、下載/上傳速度、SSH 22 與 DNS 解析區域體檢，再產生可以直接匯入 Clash / Mihomo / sing-box / v2rayN / Shadowrocket / Surge / Loon / Quantumult X / Stash 的訂閱。

不賣流量，沒有機場推薦，也不託管節點；只整理公開來源裡還能用的那些。

## 線上入口

| 入口 | 地址 | 說明 |
| --- | --- | --- |
| 網站 | <https://nodepulse.badhope.top/> | Cloudflare Pages 主站；備用 <https://nodepulse.pages.dev/> |
| Clash / Mihomo | `https://nodepulse.badhope.top/clash.yaml` | 按實測出口地區分組，含 `PROXY` / `AUTO` |
| 輕量訂閱 | `https://nodepulse.badhope.top/clash-lite.yaml` | 延遲最低的前 30 個節點 |
| 穩定優先 | `https://nodepulse.badhope.top/clash-stable.yaml` | 連續存活 ≥ 2 輪 |
| 純淨優先 | `https://nodepulse.badhope.top/clash-pure.yaml` | 純淨度 B 級以上（≥ 60） |
| AI 全通 | `https://nodepulse.badhope.top/clash-ai.yaml` | ChatGPT 全解鎖 + Claude + Gemini 可用 |
| 流媒體全通 | `https://nodepulse.badhope.top/clash-media.yaml` | Netflix + Disney+ 全解鎖 + YouTube + TikTok 可用 |
| 亞洲專線 | `https://nodepulse.badhope.top/clash-asia.yaml` | 香港 / 台灣 / 日本 / 韓國 / 新加坡 / 澳門 |
| 高速優先 | `https://nodepulse.badhope.top/clash-fast.yaml` | 下載測速 ≥ 1.5 MB/s |
| 亞洲高速 | `https://nodepulse.badhope.top/clash-asia-fast.yaml` | 亞洲節點且下載測速 ≥ 1.5 MB/s |
| sing-box | `https://nodepulse.badhope.top/singbox.json` | 固定設定，mixed 入站 `127.0.0.1:2080` |
| 通用 Base64 | `https://nodepulse.badhope.top/v2ray.txt` | v2rayN / Shadowrocket / NekoBox 等 |
| 安卓用戶端 | <https://github.com/badhope/nodepulse/releases/latest/download/nodepulse-android.apk> | 固定簽章 APK，安裝說明見網站「安卓端」 |

## 截圖

| 總覽 | 節點 |
| --- | --- |
| ![總覽](docs/screenshots/overview.webp) | ![節點](docs/screenshots/nodes.webp) |
| **地區** | **體檢** |
| ![地區](docs/screenshots/regions.webp) | ![體檢](docs/screenshots/check.webp) |
| **訂閱與自訂匯出** | **安卓端** |
| ![訂閱](docs/screenshots/subscribe.webp) | ![安卓端](docs/screenshots/download.webp) |

<p align="center">
  <img src="docs/screenshots/mobile.webp" alt="行動端總覽" width="280">
  <br>
  <sub>行動端自適應版面</sub>
</p>

## 它有什麼不同

- **真測，不擺樣子**：用 Mihomo 逐節點請求 `generate_204`，名字看不出地區的再用真實出口確認；不是把訂閱源裡寫的節點原樣轉發。
- **真體檢**：每個存活節點都有真實出口 IP、ISP / ASN、機房或代理標記、純淨度 A–D、12 項服務連通、10 項平台解鎖、單連接下載與上傳速度、SSH 22、EDNS DNS 解析區域、丟包率、48 輪存活與延遲歷史，地區不一致會單獨標出。
- **真自動**：每 30 分鐘刷新一次，每 8 小時自動發現新源，並在 GitHub Actions 裡完成解析、測速、體檢、產生，最後同步部署到 Cloudflare Pages 與 GitHub / Gitee / GitCode。
- **不依賴外部轉換服務**：分享連結解析、sing-box 出站與設定產生，採集器與頁面都使用倉庫內建的開源 [submorph](https://github.com/Juwan-Hwang/submorph)（Rust → WebAssembly，MIT）離線完成。

## 主要功能

| 模組 | 說明 |
| --- | --- |
| 採集與清洗 | 並行拉取 GitHub 倉庫、網頁直鏈與每日文章源；支援 Clash YAML、Base64 訂閱、`vless` / `vmess` / `trojan` / `ss` / `hysteria2` / `tuic` 分享連結；去重、過濾私網位址、清洗外掛與列舉欄位。 |
| 實測與篩選 | 逐節點延遲探測；按出口國家歸類（不是按節點名）；地區保底 + 軟配額，避免單一地區刷屏；記錄 `streak` 連存輪數；每輪最多保留 200 個節點。 |
| 節點體檢 | 出口 IP / 地區、ISP / ASN、IP 類型、純淨度 A/B/C/D、12 項服務連通、10 項平台實際解鎖（含地區與全解鎖/部分等級）、1.5MB 下載與 512KB POST 上傳測速、3 次延遲丟包率、SSH 22、EDNS DNS 解析區域，以及地區一致性。 |
| 訂閱與匯出 | `clash.yaml`、`clash-lite.yaml`、`clash-stable.yaml`、`clash-pure.yaml`、`clash-ai.yaml`、`clash-media.yaml`、`clash-asia.yaml`、`clash-fast.yaml`、`clash-asia-fast.yaml`、`v2ray.txt`、`shadowrocket.txt`、`surge.conf`、`surfboard.conf`、`quantumultx.conf`、`loon.conf`、`shadowrocket.conf`、`stash.yaml`、`egern.yaml`、`xray.json`、`uri.txt`、`singbox.json`、`proxies.json`；頁面「自訂訂閱」可按地區、協定、連存、純淨度、平台解鎖、名稱包含/排除關鍵詞、6 種分流規則範本與數量匯出 12 種用戶端格式（含 Clash / Mihomo、sing-box JSON、v2ray / Shadowrocket Base64 分享連結），URI 與 Base64 輸出保持純連結／純 Base64。 |
| 頁面 | 8 個視圖：總覽、節點、地區、體檢、訂閱、IP 自檢、安卓端、問答；多選篩選、情境預設（AI 助手 / 看串流 / 社群 / 高純淨 / 穩定 / 低延遲 / 本輪新增）、節點彈窗、24 小時存活條、可分享篩選 hash。 |
| 自動發現 | GitHub 倉庫 / 程式碼搜尋 + 非 GitHub 站點、Bing 搜尋與外鏈；候選來源要經過同一套解析與 Mihomo 抽樣實測，存活率達標才入庫；停更或失效的自動網頁源會自動清掉。 |
| 本機複測與來源健康 | IP 自檢新增瀏覽器端本機網路複測（3 次延遲/抖動、1.5MB 下載、512KB 上傳，對照本站節點均速並可複製）；頁尾來源健康顯示正常/網頁來源統計與上一輪新增失敗/恢復/持續失敗對比；行動端節點、對比與 QR 彈窗改為底部面板。 |
| 安卓端 | 獨立 WebView 用戶端 v0.14.0：一鍵喚起 Clash、系統分享訂閱、儲存自訂設定、離線重試與殼版本更新提示；v0.11.0 起使用固定發布簽章，可直接覆蓋升級。 |

## 資料流

```mermaid
flowchart LR
    A["公開訂閱源<br/>300+ GitHub / 網頁 / 每日文章"] --> B["採集與清洗<br/>YAML · Base64 · 分享連結"]
    B --> C["Mihomo 逐節點實測<br/>延遲 · 存活"]
    C --> D["真實出口歸屬<br/>Cloudflare trace"]
    D --> E["節點體檢<br/>出口 IP · 純淨度 · 12 項服務 · 10 項解鎖 · 下載速度"]
    E --> F["產生快照與訂閱<br/>data.json · clash*.yaml · singbox.json"]
    F --> G["Cloudflare Pages<br/>nodepulse.badhope.top"]
    F --> H["GitHub Actions<br/>每 30 分鐘刷新 · 三端同步"]
```

## 快速使用

1. 打開 <https://nodepulse.badhope.top/>，點「一鍵匯入 Clash」或複製訂閱地址到 Clash Verge Rev / Clash Meta for Android / FlClash。
2. sing-box 使用者直接匯入 <https://nodepulse.badhope.top/singbox.json>，或在「訂閱」頁按需自訂一份。
3. 安卓手機可在頁面「安卓端」下載 APK；WebView 用戶端只承載本站頁面與下載，不內建任何節點設定。

## 本地執行

需要 **Python 3.11+**、**Node.js 18+**（執行倉庫內建的 submorph 轉換引擎）與可執行的 **Mihomo**。`site/vendor/submorph/` 已隨倉庫提供，不需要 `npm install`，也不會聯網下載轉換元件。

```bash
python3 -m pip install -r collector/requirements.txt
python3 collector/collect.py --mihomo /path/to/mihomo --max-alive 200
python3 -m unittest discover -s collector/tests -v
```

常用參數：

| 參數 | 預設值 | 說明 |
| --- | --- | --- |
| `--project-root` | 腳本上層目錄 | 專案根目錄，輸出到其下的 `site/` |
| `--mihomo` | `MIHOMO_BIN` 環境變數 | Mihomo 執行檔路徑 |
| `--timeout-ms` | `4000` | 單節點延遲探測逾時 |
| `--workers` | `256` | 並行探測執行緒數 |
| `--max-alive` | `200` | 最多保留的存活節點數 |

如果所有來源都請求失敗，或沒有任何節點通過探測，腳本會保留上一版訂閱與頁面資料並回傳非零，不會用空結果覆蓋線上。

## 專案結構

```text
collector/                    採集、清洗、測速、體檢、自動發現
  collect.py                  採集入口與相容門面
  regions.py / sources.py / normalize.py / probes.py / quality.py / history.py / snapshot.py
                              地區判定、抓取/解析、正規化、延遲探測、深度體檢、歷史/回收池、快照與資源版本注入
  outputs.py                  22 個固定產物產生、共用策略組/規則與真實計數
  selfcheck.py                產物自檢門禁（解析、策略組/規則、數量、快照/資源版本一致）
  sources_builtin.json        290 個內建 GitHub 訂閱源
  submorph_client.py          常駐 Node/submorph 轉換用戶端
  version.py                  版本號單一真源
  discover.py                 GitHub 新源發現
  discover_web.py             網頁 / 每日文章源發現
  submorph_bridge.mjs         常駐 Node 橋（呼叫內建 submorph 引擎）
  tests/                      離線單元測試
site/                         靜態站點與產生產物（index.html、data.json、訂閱）
  assets/                     頁面樣式與 8 個依序載入的 classic 腳本模組（core/overview/nodes/node/ip/status/custom/shell），index.html 引用自動加上 ?v=<快照版本>
  vendor/submorph/            內建開源轉換引擎（MIT，WASM）
  _headers                    Cloudflare Pages 快取與安全回應標頭
android/                      安卓 WebView 用戶端（Gradle + Java）
.github/workflows/            refresh / discover / android / cloudflare 部署
ops/cloudflare-scheduler/    Cloudflare Worker Cron（每 30 分鐘觸發刷新、每天 3 次觸發發現）
docs/                         資料源清單、截圖與品牌素材
CHANGELOG.md                  更新記錄
```

## 文件與更多

- [資料源清單](docs/SOURCES.md)
- [更新記錄](CHANGELOG.md)
- [简体中文](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md)
- [MIT License](LICENSE)

## 免責聲明

- 免費公開節點極不穩定，可能幾分鐘後就失效，這是常態而不是故障。
- 不要在這些節點上登入敏感帳號、輸入密碼或驗證碼、綁卡或進行支付。
- 本專案僅用於學習網路工具與自動化採集，請遵守所在地區的法律法規與網路使用約定。

## 授權

[MIT](LICENSE) © 2026 badhope
