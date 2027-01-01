<p align="center">
  <img src="docs/assets/logo.svg" alt="NodePulse · 節點脈搏" width="96">
</p>

<h1 align="center">NodePulse · 節點脈搏</h1>

<p align="center"><b>每 30 分鐘，只留下還活著的節點。</b></p>

<p align="center">
  <a href="README.md">简体中文</a> · <b>繁體中文</b> · <a href="README.en.md">English</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.ru.md">Русский</a>
</p>

<p align="center">
  <a href="https://nodepulse.badhope.top/"><img alt="網站上線" src="https://img.shields.io/badge/site-online-17352d?style=flat-square"></a>
  <a href="https://github.com/badhope/nodepulse/releases"><img alt="Release" src="https://img.shields.io/github/v/release/badhope/nodepulse?style=flat-square&color=c45a38"></a>
  <a href="https://github.com/badhope/nodepulse/actions/workflows/refresh.yml"><img alt="每 30 分鐘自動刷新" src="https://img.shields.io/github/actions/workflow/status/badhope/nodepulse/refresh.yml?branch=main&style=flat-square&label=refresh"></a>
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-17352d?style=flat-square"></a>
</p>

<p align="center">
  <a href="https://nodepulse.badhope.top/"><img src="docs/screenshots/demo.gif" alt="NodePulse 實拍示範：總覽、節點篩選、體檢詳情、訂閱定製與 IP 自檢" width="880"></a>
  <br>
  <sub>線上實拍：總覽 → 節點篩選 → 體檢詳情 → 訂閱定製 → IP 與網速自檢</sub>
</p>

**NodePulse** 每 30 分鐘從 **370+ 個公開訂閱源**收集 Clash 節點，用 Mihomo 逐一實測，只留下還活著的；再給出真實出口、純淨度、12 項服務連通、10 項平台解鎖、下載／上傳測速、SSH 22 與 DNS 解析區域體檢，最後產生 **22 份**可直接匯入常見用戶端的訂閱。

不賣流量，不推機場，也不代管節點。只把公開源裡真正還能用的節點整理出來。

## 立即試試

| 入口 | 位址 |
| --- | --- |
| 🌐 線上體驗 | **<https://nodepulse.badhope.top/>**（備用：<https://nodepulse.pages.dev/>） |
| ⚡ 智慧訂閱 | `https://nodepulse.badhope.top/sub`（依用戶端自動選格式，也可用 `?format=surge` 指定） |
| 🧩 Clash / Mihomo | `https://nodepulse.badhope.top/clash.yaml` |
| 📦 sing-box | `https://nodepulse.badhope.top/singbox.json` |
| 🤖 安卓用戶端 | <https://github.com/badhope/nodepulse/releases/latest/download/nodepulse-android.apk>（v0.23.0，固定簽章可直接覆蓋升級） |

<details>
<summary><b>更多固定訂閱（12 種格式 · 6 套分流範本 · 頁面內本機定製）</b></summary>

| 訂閱 | 路徑 | 適合誰 |
| --- | --- | --- |
| 精簡 | `/clash-lite.yaml` | 延遲最低的前 30 個節點 |
| 穩定優先 | `/clash-stable.yaml` | 連續存活 ≥ 2 輪 |
| 純淨優先 | `/clash-pure.yaml` | 純淨度 B 級以上（≥ 60） |
| AI 全通 | `/clash-ai.yaml` | ChatGPT 全解鎖 + Claude + Gemini 可用 |
| 串流全通 | `/clash-media.yaml` | Netflix + Disney+ 全解鎖 + YouTube + TikTok 可用 |
| 亞洲專線 | `/clash-asia.yaml` | 香港 / 台灣 / 日本 / 韓國 / 新加坡 / 澳門 |
| 高速優先 | `/clash-fast.yaml` | 下載測速 ≥ 1.5 MB/s |
| 亞洲高速 | `/clash-asia-fast.yaml` | 亞洲節點且下載測速 ≥ 1.5 MB/s |
| 通用 Base64 | `/v2ray.txt` | v2rayN / Shadowrocket / NekoBox |
| 固定用戶端設定 | `/surge.conf`、`/surfboard.conf`、`/quantumultx.conf`、`/loon.conf`、`/shadowrocket.conf`、`/shadowrocket.txt`、`/stash.yaml`、`/egern.yaml`、`/xray.json`、`/uri.txt`、`/proxies.json` | 對應用戶端直接匯入 |

以上路徑都接在 `https://nodepulse.badhope.top` 後面。網頁「訂閱」頁還能依地區、協定、純淨度、平台解鎖、測速、SSH 22、DNS 區域與關鍵字自由篩選，套用 6 種分流規則範本（國內直連 / AI·串流·社群分流 / 僅 AI / 僅串流 / 僅社群 / 全域），重新命名並匯出 12 種格式；轉換全部在瀏覽器本機完成。

</details>

## 為什麼值得一試

- **真測，不玩虛的**：每個節點都由 Mihomo 請求 `generate_204`，名稱看不出地區的再查真實出口；上一輪存活名單與 6 輪歷史回收池還會複測召回，通過才回到列表。
- **體檢項目拉滿**：真實出口 IP、ISP / ASN、機房或住宅、A–D 純淨度、12 項服務連通、10 項平台解鎖、單連線 1.5MB 下載與 512KB 上傳、丟包、SSH 22、EDNS DNS 區域、48 輪存活與延遲歷史，地區與出口不一致會單獨標出。
- **全自動無人值守**：每 30 分鐘刷新、每 8 小時自動發現新源；產生後由 `selfcheck.py` 檢查 22 份產物數量與策略組，失敗直接阻斷提交；通過後自動部署 Cloudflare Pages 並同步 GitHub / Gitee / GitCode。
- **在瀏覽器裡就能定製**：場景預設（AI 全通 / 看串流 / 社群 / 高純淨 / 穩定 / 低延遲 / 高速 / 本輪新增）、多選篩選、節點對比（2 個節點 × 15 項指標）、JS 過濾表達式、分享連結與 QR Code；資料不上傳伺服器。
- **手機端也完整**：亮／暗主題、節點與對比底部面板、離線重試、殼版本更新提示；安卓 WebView 用戶端 v0.23.0 支援一鍵喚起 Clash、系統分享與儲存定製訂閱。

## 實拍截圖

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/overview.webp" alt="NodePulse 總覽"><br><sub><b>總覽</b> · 存活節點、純淨分、地區分布與 48 輪存活趨勢</sub></td>
    <td width="50%"><img src="docs/screenshots/nodes.webp" alt="NodePulse 節點列表"><br><sub><b>節點</b> · 場景預設、多選篩選與每個節點的體檢摘要</sub></td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/node-detail.webp" alt="NodePulse 節點體檢詳情"><br><sub><b>體檢詳情</b> · 出口、純淨度、解鎖、測速、SSH 22、DNS 與 24h 趨勢</sub></td>
    <td><img src="docs/screenshots/subscribe.webp" alt="NodePulse 訂閱與定製匯出"><br><sub><b>訂閱與定製</b> · 12 種格式、6 套規則範本、篩選與重新命名</sub></td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/ipcheck.webp" alt="NodePulse IP 自檢與本機網速複測"><br><sub><b>IP 自檢與本機複測</b> · 出口對照，真實測下載／上傳／延遲</sub></td>
    <td><img src="docs/screenshots/download.webp" alt="NodePulse 安卓用戶端"><br><sub><b>安卓端</b> · v0.23.0 輕量 WebView 殼，固定簽章覆蓋升級</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/screenshots/mobile.webp" alt="NodePulse 手機端總覽" width="260">
  &nbsp;&nbsp;&nbsp;
  <img src="docs/screenshots/mobile-node.webp" alt="NodePulse 手機端節點底部面板" width="260">
  <br>
  <sub>手機端自適應 · 節點詳情底部面板</sub>
</p>

## 它是怎麼運作的

```mermaid
flowchart LR
    A["370+ 公開訂閱源<br/>GitHub / 網頁 / 每日文章"] --> B["採集與清洗<br/>YAML · Base64 · 分享連結"]
    B --> C["Mihomo 逐節點實測<br/>延遲 · 存活"]
    C --> D["真實出口歸屬<br/>地區 · 純淨度 · 解鎖 · 測速"]
    D --> E["產生快照與 22 份訂閱<br/>data.json · 多格式 · 子集"]
    E --> F["selfcheck 門禁<br/>數量 · 策略組 · 快照一致"]
    F --> G["Cloudflare Pages<br/>nodepulse.badhope.top"]
    F --> H["每 30 分鐘自動刷新<br/>GitHub / Gitee / GitCode 同步"]
```

## 核心能力

| 模組 | 說明 |
| --- | --- |
| 採集與實測 | 並行拉取 GitHub 儲存庫、網頁直鏈與每日文章源；支援 Clash YAML、Base64、`vless` / `vmess` / `trojan` / `ss` / `hysteria2` / `tuic`；去重、過濾私網位址；Mihomo 延遲探測，依真實出口歸類，地區保底 + 軟配額。 |
| 節點體檢 | 出口 IP、地區、ISP / ASN、IP 類型、由詐欺分換算的 A–D 純淨度、12 項服務連通與 10 項平台解鎖（含地區與全解鎖／部分等級）、下載／上傳測速、丟包、SSH 22、EDNS DNS 解析區域、地區一致性、48 輪歷史。 |
| 訂閱與匯出 | 22 份固定產物 + `/sub` 智慧分發（21 種用戶端分流）；頁面內定製支援 12 種格式、6 種分流範本、7 種排序、13 個佔位符重新命名、JS 過濾表達式與自訂數量，全部瀏覽器本機完成；URI／Base64 輸出保持純連結，避免用戶端解析失敗。 |
| 頁面體驗 | 8 個視圖：總覽、節點、地區、體檢、訂閱、IP 自檢、安卓端、問答；亮／暗主題、場景預設、多選篩選、2 節點 × 15 項對比、QR Code 與可分享篩選連結、頁尾源健康對比。 |
| 自動化與門禁 | 每 30 分鐘刷新、每 8 小時發現新源；22 份產物先過 `selfcheck.py`（JSON／YAML 可解析、策略組／規則完整、真實數量與中繼資料一致、內嵌快照一致），異常阻斷提交與部署；全源失敗時保留上一版不覆蓋線上。 |
| 安卓用戶端 | 輕量 WebView 殼 v0.23.0（Android 8.0+）：一鍵喚起 Clash、系統分享訂閱、儲存定製設定到下載目錄、離線重試、殼版本更新提示；v0.11.0 起固定發布簽章，可直接覆蓋升級。 |

## 本機執行

需要 **Python 3.11+**、**Node.js 18+** 與可執行的 **Mihomo**；`site/vendor/submorph/` 已內建開源轉換引擎，無需 `npm install`。

```bash
python3 -m pip install -r collector/requirements.txt
python3 collector/collect.py --mihomo /path/to/mihomo --max-alive 200
python3 -m unittest discover -s collector/tests -v
python3 collector/selfcheck.py --site site
```

常用參數：`--mihomo`（或 `MIHOMO_BIN`）、`--timeout-ms 4000`、`--workers 256`、`--max-alive 200`。更完整的資料源、架構與開源參考對標見下方文件。

## 文件

- [更新記錄 CHANGELOG](CHANGELOG.md)
- [資料源清單](docs/SOURCES.md)
- [開源參考對標與能力矩陣](docs/REFERENCES-PARITY.md)
- [自主執行計畫](docs/PARITY-MASTER-PLAN.md)
- [MIT License](LICENSE)

## 免責聲明

免費公共節點極不穩定，幾分鐘後失效是常態。請不要在這些節點上登入敏感帳號、輸入密碼或驗證碼、綁卡或付款。本專案僅用於學習網路工具與自動化採集，請遵守所在地區的法律法規與網路使用約定。
