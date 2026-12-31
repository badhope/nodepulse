<p align="center">
  <img src="docs/assets/logo.svg" alt="NodePulse logo" width="112">
</p>

<h1 align="center">NodePulse · 节点脉搏</h1>

<p align="center">
  <a href="README.md">简体中文</a> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.en.md">English</a> · <b>日本語</b> · <a href="README.ko.md">한국어</a> · <a href="README.ru.md">Русский</a>
</p>

<p align="center">
  <a href="https://nodepulse.badhope.top/"><img alt="サイト公開中" src="https://img.shields.io/badge/site-online-17352d?style=flat-square"></a>
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-c45a38?style=flat-square"></a>
  <a href="https://github.com/badhope/nodepulse/actions/workflows/refresh.yml"><img alt="Refresh nodes" src="https://img.shields.io/github/actions/workflow/status/badhope/nodepulse/refresh.yml?branch=main&style=flat-square&label=refresh"></a>
  <a href="https://nodepulse.pages.dev/"><img alt="Cloudflare Pages" src="https://img.shields.io/badge/host-Cloudflare%20Pages-f38020?style=flat-square&logo=cloudflare&logoColor=white"></a>
</p>

**NodePulse** は 300 以上の公開購読ソースから 30 分ごとに Clash ノードを集め、Mihomo で 1 つずつ実測し、まだ生きているノードだけを残します。さらに出口 IP・純度・12 サービスの疎通チェックを行い、Clash / Mihomo / sing-box / v2rayN にそのまま読み込める購読ファイルを生成します。

回線の販売や有料プロバイダーの紹介、ノードのホスティングは行いません。公開ソースで使えるものを整理するだけです。

## 公開エンドポイント

| 入口 | URL | 内容 |
| --- | --- | --- |
| サイト | <https://nodepulse.badhope.top/> | Cloudflare Pages 本番。予備は <https://nodepulse.pages.dev/> |
| Clash / Mihomo | `https://nodepulse.badhope.top/clash.yaml` | 実測出口地域ごとのグループ、`PROXY` / `AUTO` 付き |
| 軽量プロファイル | `https://nodepulse.badhope.top/clash-lite.yaml` | レイテンシが低い上位 30 ノード |
| 安定優先 | `https://nodepulse.badhope.top/clash-stable.yaml` | 2 ラウンド以上連続で生存 |
| 純度優先 | `https://nodepulse.badhope.top/clash-pure.yaml` | 純度 B 以上（60 以上） |
| AI 全通 | `https://nodepulse.badhope.top/clash-ai.yaml` | ChatGPT 全解除 + Claude + Gemini |
| メディア全通 | `https://nodepulse.badhope.top/clash-media.yaml` | Netflix + Disney+ 全解除 + YouTube + TikTok |
| アジア専線 | `https://nodepulse.badhope.top/clash-asia.yaml` | 香港 / 台湾 / 日本 / 韓国 / シンガポール / マカオ |
| 高速優先 | `https://nodepulse.badhope.top/clash-fast.yaml` | ダウンロード ≥ 1.5 MB/s |
| アジア高速 | `https://nodepulse.badhope.top/clash-asia-fast.yaml` | アジアノードかつダウンロード ≥ 1.5 MB/s |
| sing-box | `https://nodepulse.badhope.top/singbox.json` | 固定設定、mixed 入力 `127.0.0.1:2080` |
| Base64 リンク | `https://nodepulse.badhope.top/v2ray.txt` | v2rayN / Shadowrocket / NekoBox など |
| スマート購読 `/sub` | Cloudflare Worker が User-Agent に応じて Clash / Surge / Shadowrocket / Stash / Quantumult X / Loon / sing-box / v2rayN / Xray を自動返却、`?format=` で強制指定可能。前ラウンド存活の再検査プール（最大 80 件）も搭載。 2 ノード比較、12 種類のカスタム出力と 6 種類のルールプリセットにも対応。 カスタム JS フィルター式とオプションの更新 Webhook にも対応。 |
| Android APK | <https://github.com/badhope/nodepulse/releases/latest/download/nodepulse-android.apk> | 固定署名 APK。手順はサイトの Android タブへ |

## スクリーンショット

| 概要 | ノード |
| --- | --- |
| ![概要](docs/screenshots/overview.webp) | ![ノード](docs/screenshots/nodes.webp) |
| **地域** | **ヘルスチェック** |
| ![地域](docs/screenshots/regions.webp) | ![ヘルスチェック](docs/screenshots/check.webp) |
| **購読とカスタム出力** | **Android クライアント** |
| ![購読](docs/screenshots/subscribe.webp) | ![Android](docs/screenshots/download.webp) |

<p align="center">
  <img src="docs/screenshots/mobile.webp" alt="モバイル概要" width="280">
  <br>
  <sub>モバイル向けレスポンシブ表示</sub>
</p>

## 特徴

- **実際に計測**：Mihomo で全ノードを `generate_204` へ疎通させ、名前から地域が分からないノードは実際の出口国で判定します。購読元の記載をそのまま転載しません。
- **本物のヘルスデータ**：生存ノードごとに出口 IP、ISP / ASN、データセンター / プロキシ種別、A〜D の純度、12 サービスの疎通、10 プラットフォームの実アクセス解放判定（地域・完全/一部付き）、単一接続のダウンロード速度、48 ラウンドの生存・遅延履歴を記録し、申告地域と実際の出口国が違う場合は別途表示します。
- **完全自動**：30 分ごとの更新、8 時間ごとの新規ソース探索、解析 → 実測 → チェック → 生成 → デプロイまで GitHub Actions で実行し、Cloudflare Pages に公開。`main` は GitHub / Gitee / GitCode に同期します。
- **外部変換サービス不要**：共有リンクの解析、sing-box の outbound と設定生成は、同梱のオープンソース [submorph](https://github.com/Juwan-Hwang/submorph)（Rust → WebAssembly、MIT）でコレクターとブラウザーの両方がローカル処理します。

## 主な機能

| 分野 | 内容 |
| --- | --- |
| 収集と正規化 | GitHub リポジトリ、Web の直接購読、日次記事ソースを並列取得。Clash YAML・Base64 購読・`vless` / `vmess` / `trojan` / `ss` / `hysteria2` / `tuic` の共有リンクに対応。重複除去、プライベート IP の除外、プラグインや enum の正規化を行います。 |
| 実測と選別 | ノード単位の遅延計測。地域は名前ではなく実際の出口国から判定。地域ごとの最低枠と上限枠、`streak` の連続生存ラウンド数を記録し、1 ラウンド最大 200 ノードを保持します。 |
| ヘルスチェック | 出口 IP / 国、ISP / ASN、IP 種別、不正スコアから算出した純度（A/B/C/D）、Google / YouTube / GitHub / ChatGPT / Claude / Gemini / Netflix / Disney+ / TikTok / Spotify / Telegram / X の 12 サービス疎通、申告地域との一致チェック。 |
| 購読と出力 | `clash.yaml`、`clash-lite.yaml`、`clash-stable.yaml`、`clash-pure.yaml`、`clash-ai.yaml`、`clash-media.yaml`、`clash-asia.yaml`、`clash-fast.yaml`、`clash-asia-fast.yaml`、`v2ray.txt`、`shadowrocket.txt`、`surge.conf`、`surfboard.conf`、`quantumultx.conf`、`loon.conf`、`shadowrocket.conf`、`stash.yaml`、`egern.yaml`、`xray.json`、`uri.txt`、`singbox.json`、`proxies.json`。ページ内の「カスタム購読」は地域・プロトコル・連続生存・純度・名前条件・6 種類のルールプリセット・件数を指定し、Clash / Mihomo、sing-box JSON を含む 12 種類のクライアント形式にブラウザー内で出力できます。 |
| Web 画面 | 概要・ノード・地域・チェック・購読・IP チェック・Android・FAQ の 8 ビュー。複数選択フィルター、用途別プリセット（AI アシスタント / 動画配信 / SNS / 高純度 / 安定 / 低遅延 / 新規）、ノード詳細ダイアログ、24 時間生存バー、共有可能なフィルターハッシュ。 |
| 自動探索 | GitHub のリポジトリ / コード検索と、非 GitHub サイト・Bing 検索結果・外部リンクを巡回。候補は同じパーサーと Mihomo のサンプル実測を通ったものだけを採用し、更新停止や壊れた記事ソースは自動で削除します。 |
| ローカル速度再計測とソース健全性 | IP チェックにブラウザー側の再計測を追加（3 回の遅延・ジッター、1.5MB ダウンロード、512KB アップロードを Cloudflare 公開エンドポイントで計測し、収集機の平均と比較・コピー可能）。フッターのソース健全性は正常/Web ソース数と前回比の新規失敗・復旧・継続失敗を表示。モバイルのノード・比較・QR ダイアログはボトムシート化。 |
| Android | 独立した WebView クライアント v0.14.0：Clash ワンタップ起動、Android 共有シート、カスタム設定保存、オフライン再試行、シェル更新通知。v0.11.0 以降は固定署名のため上書きインストール可能です。 |

## データフロー

```mermaid
flowchart LR
    A["公開ソース<br/>300+ GitHub / Web / 日次記事"] --> B["収集と正規化<br/>YAML · Base64 · 共有リンク"]
    B --> C["Mihomo でノード実測<br/>遅延 · 生存"]
    C --> D["実際の出口地域<br/>Cloudflare trace"]
    D --> E["ヘルスチェック<br/>出口 IP · 純度 · 12 サービス"]
    E --> F["スナップショットと購読を生成<br/>data.json · clash*.yaml · singbox.json"]
    F --> G["Cloudflare Pages<br/>nodepulse.badhope.top"]
    F --> H["GitHub Actions<br/>30 分ごとに更新 · 3 ミラー"]
```

## クイックスタート

1. <https://nodepulse.badhope.top/> を開き、「Clash にワンクリック追加」を押すか、購読 URL を Clash Verge Rev / Clash Meta for Android / FlClash にコピーします。
2. sing-box は <https://nodepulse.badhope.top/singbox.json> を直接読み込むか、「購読」タブでカスタム設定を作成します。
3. Android は「Android」タブから APK をダウンロードします。WebView クライアントはサイトとダウンロードのみを扱い、ノード設定は内蔵しません。

## ローカル実行

**Python 3.11+**、**Node.js 18+**（同梱の submorph エンジン用）、実行可能な **Mihomo** が必要です。`site/vendor/submorph/` はリポジトリに含まれており、`npm install` や変換コンポーネントのダウンロードは不要です。

```bash
python3 -m pip install -r collector/requirements.txt
python3 collector/collect.py --mihomo /path/to/mihomo --max-alive 200
python3 -m unittest discover -s collector/tests -v
```

主なオプション：

| オプション | 既定値 | 説明 |
| --- | --- | --- |
| `--project-root` | スクリプトの親ディレクトリ | プロジェクトルート。出力は配下の `site/` |
| `--mihomo` | 環境変数 `MIHOMO_BIN` | Mihomo 実行ファイルのパス |
| `--timeout-ms` | `4000` | ノードごとの遅延計測タイムアウト |
| `--workers` | `256` | 並列計測ワーカー数 |
| `--max-alive` | `200` | 保持する生存ノードの最大数 |

すべてのソースが失敗した場合や生存ノードが 1 つもない場合は、既存の購読とページスナップショットを残して非ゼロで終了し、空のデータで本番を上書きしません。

## プロジェクト構成

```text
collector/                    収集、正規化、実測、ヘルスチェック、自動探索
  collect.py                  収集パイプラインと購読生成
  outputs.py                  22 個の固定成果物生成・共通ポリシー/ルール・実数メタデータ
  selfcheck.py                生成後セルフチェック（解析・ポリシー/ルール・件数・スナップショット一致）
  sources_builtin.json        内蔵 GitHub ソース 290 件
  submorph_client.py          常駐 Node/submorph クライアント
  version.py                  バージョンの単一情報源
  discover.py                 GitHub ソース探索
  discover_web.py             Web / 日次記事ソース探索
  submorph_bridge.mjs         同梱エンジンを呼ぶ常駐 Node ブリッジ
  tests/                      オフライン単体テスト
site/                         静的サイトと生成物
  assets/                     ページ CSS と 8 つの順次読込 classic JS モジュール（core/overview/nodes/node/ip/status/custom/shell）、index.html の参照には ?v=<スナップショット版> を自動付与
  vendor/submorph/            同梱オープンソース変換エンジン（MIT、WASM）
  _headers                    Cloudflare Pages のキャッシュ・セキュリティヘッダー
android/                      Android WebView クライアント（Gradle + Java）
.github/workflows/            refresh / discover / android / cloudflare デプロイ
ops/cloudflare-scheduler/    Cloudflare Worker Cron（30 分ごとの更新、1 日 3 回の探索）
docs/                         ソース一覧、スクリーンショット、ブランド素材
CHANGELOG.md                  更新履歴
```

## ドキュメント

- [ソース一覧](docs/SOURCES.md)
- [更新履歴](CHANGELOG.md)
- [简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [한국어](README.ko.md) · [Русский](README.ru.md)
- [MIT License](LICENSE)

## 免責事項

- 無料の公開ノードは不安定で、数分で使えなくなることもあります。これは異常ではなく通常の状態です。
- こうしたノードで機密アカウントにログインしたり、パスワードや認証コードを入力したり、カードを登録したり支払いをしたりしないでください。
- 本プロジェクトはネットワークツールと自動化の学習目的です。利用地域の法令とネットワークポリシーに従ってください。

## ライセンス

[MIT](LICENSE) © 2026 badhope
