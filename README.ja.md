<p align="center">
  <img src="docs/assets/logo.svg" alt="NodePulse ロゴ" width="96">
</p>

<h1 align="center">NodePulse</h1>

<p align="center"><b>30 分ごとに、生きているノードだけを残す。</b></p>

<p align="center">
  <a href="README.md">简体中文</a> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.en.md">English</a> · <b>日本語</b> · <a href="README.ko.md">한국어</a> · <a href="README.ru.md">Русский</a>
</p>

<p align="center">
  <a href="https://nodepulse.badhope.top/"><img alt="サイト公開中" src="https://img.shields.io/badge/site-online-17352d?style=flat-square"></a>
  <a href="https://github.com/badhope/nodepulse/releases"><img alt="Release" src="https://img.shields.io/github/v/release/badhope/nodepulse?style=flat-square&color=c45a38"></a>
  <a href="https://github.com/badhope/nodepulse/actions/workflows/refresh.yml"><img alt="30 分ごとに自動更新" src="https://img.shields.io/github/actions/workflow/status/badhope/nodepulse/refresh.yml?branch=main&style=flat-square&label=refresh"></a>
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-17352d?style=flat-square"></a>
</p>

<p align="center">
  <a href="https://nodepulse.badhope.top/"><img src="docs/screenshots/demo.gif" alt="NodePulse 実画面デモ：概要、ノード絞り込み、ヘルス詳細、サブスク作成、IP チェック" width="880"></a>
  <br>
  <sub>実際の画面：概要 → ノード絞り込み → ヘルス詳細 → サブスク作成 → IP・速度チェック</sub>
</p>

**NodePulse** は 30 分ごとに **370+ の公開サブスク源**から Clash ノードを集め、Mihomo で 1 つずつ実測し、まだ生きているものだけを残します。残ったノードには実際の出口 IP、純度、12 サービスの疎通、10 プラットフォームのアンロック、ダウンロード／アップロード速度、SSH 22、DNS リゾルバ地域のチェックを実施し、主要クライアントへそのまま取り込める **22 本のサブスク**を生成します。

流量の販売も、有料空港の紹介も、ノードのホスティングもありません。公開源で本当に使えるノードだけを、計測して整理します。

## いますぐ試す

| 入口 | URL |
| --- | --- |
| 🌐 ライブサイト | **<https://nodepulse.badhope.top/>**（ミラー：<https://nodepulse.pages.dev/>） |
| ⚡ スマートサブスク | `https://nodepulse.badhope.top/sub`（クライアントに合わせて自動選択、`?format=surge` で指定可） |
| 🧩 Clash / Mihomo | `https://nodepulse.badhope.top/clash.yaml` |
| 📦 sing-box | `https://nodepulse.badhope.top/singbox.json` |
| 🤖 Android アプリ | <https://github.com/badhope/nodepulse/releases/latest/download/nodepulse-android.apk>（v0.23.0、固定署名で上書きアップデート可） |

<details>
<summary><b>その他の固定プロファイル（12 形式 · 6 ルーティングテンプレート · ページ内ローカル作成）</b></summary>

| プロファイル | パス | 向いている用途 |
| --- | --- | --- |
| 軽量 | `/clash-lite.yaml` | 遅延が低い上位 30 ノード |
| 安定優先 | `/clash-stable.yaml` | 2 ラウンド以上連続で生存 |
| 純度優先 | `/clash-pure.yaml` | 純度 B 以上（≥ 60） |
| AI 全対応 | `/clash-ai.yaml` | ChatGPT 全解除 + Claude + Gemini 利用可 |
| メディア全対応 | `/clash-media.yaml` | Netflix + Disney+ 全解除 + YouTube + TikTok 利用可 |
| アジア専用 | `/clash-asia.yaml` | 香港 / 台湾 / 日本 / 韓国 / シンガポール / マカオ |
| 高速優先 | `/clash-fast.yaml` | ダウンロード速度 ≥ 1.5 MB/s |
| アジア高速 | `/clash-asia-fast.yaml` | アジアノードかつダウンロード速度 ≥ 1.5 MB/s |
| 汎用 Base64 | `/v2ray.txt` | v2rayN / Shadowrocket / NekoBox |
| クライアント別設定 | `/surge.conf`、`/surfboard.conf`、`/quantumultx.conf`、`/loon.conf`、`/shadowrocket.conf`、`/shadowrocket.txt`、`/stash.yaml`、`/egern.yaml`、`/xray.json`、`/uri.txt`、`/proxies.json` | 各クライアントへ直接取り込み |

パスはすべて `https://nodepulse.badhope.top` の後ろに付きます。サイトの「サブスク」ページでは、地域・プロトコル・純度・プラットフォーム解除・速度・SSH 22・DNS 地域・キーワードで絞り込み、6 つのルーティングテンプレート（中国直通 / AI・メディア・SNS 分流 / AI のみ / メディアのみ / SNS のみ / 全グローバル）を適用し、名前を変更して 12 形式で書き出せます。変換はすべてブラウザ内で完結します。

</details>

## おすすめポイント

- **実際に計測**：すべてのノードを Mihomo から `generate_204` にアクセスして確認。名前から地域が分からないノードは実出口で判定し、前回の生存ノードと 6 ラウンド分の復活プールは再テストに合格してから一覧へ戻ります。
- **ヘルス情報が細かい**：実出口 IP、ISP / ASN、データセンターか住宅か、A–D 純度、12 サービス疎通、10 プラットフォーム解除、単一接続 1.5MB ダウンロードと 512KB アップロード、パケットロス、SSH 22、EDNS DNS 地域、48 ラウンドの生存・遅延履歴。申告地域と出口国が違う場合は個別に表示します。
- **完全自動・無人運用**：30 分ごとの更新、8 時間ごとの新規ソース探索。生成後に `selfcheck.py` が 22 本の成果物の件数とポリシーグループを検証し、失敗時はコミットを停止。成功時は Cloudflare Pages へ自動デプロイし、GitHub / Gitee / GitCode を同期します。
- **ブラウザ内でカスタマイズ**：シーンプリセット（AI 全対応 / 動画 / SNS / 高純度 / 安定 / 低遅延 / 高速 / 今回の新規）、複数選択フィルター、2 ノード × 15 指標の比較、JS フィルター式、共有リンクと QR コード。データはサーバーへ送信しません。
- **モバイルも一通り**：ライト／ダークテーマ、ノード・比較のボトムシート、オフライン再試行、シェル更新通知。Android WebView アプリ v0.23.0 は Clash のワンタップ起動、共有シート、カスタム設定の保存に対応します。

## スクリーンショット

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/overview.webp" alt="NodePulse 概要"><br><sub><b>概要</b> · 生存ノード、純度スコア、地域分布、48 ラウンド推移</sub></td>
    <td width="50%"><img src="docs/screenshots/nodes.webp" alt="NodePulse ノード一覧"><br><sub><b>ノード</b> · シーンプリセット、複数フィルター、各カードのヘルス要約</sub></td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/node-detail.webp" alt="NodePulse ノードヘルス詳細"><br><sub><b>ヘルス詳細</b> · 出口、純度、解除、速度、SSH 22、DNS、24h 推移</sub></td>
    <td><img src="docs/screenshots/subscribe.webp" alt="NodePulse サブスク作成"><br><sub><b>サブスク作成</b> · 12 形式、6 ルーティング、絞り込み、名前変更</sub></td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/ipcheck.webp" alt="NodePulse IP チェックとローカル速度再測定"><br><sub><b>IP チェック・速度再測定</b> · 出口を比較し、DL／UL／遅延を実測</sub></td>
    <td><img src="docs/screenshots/download.webp" alt="NodePulse Android アプリ"><br><sub><b>Android</b> · v0.23.0 軽量 WebView シェル、固定署名で更新</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/screenshots/mobile.webp" alt="NodePulse モバイル概要" width="260">
  &nbsp;&nbsp;&nbsp;
  <img src="docs/screenshots/mobile-node.webp" alt="NodePulse モバイルのノードボトムシート" width="260">
  <br>
  <sub>モバイル対応 · ノード詳細はボトムシート表示</sub>
</p>

## 仕組み

```mermaid
flowchart LR
    A["370+ の公開ソース<br/>GitHub / Web / 日次記事"] --> B["収集と整形<br/>YAML · Base64 · 共有リンク"]
    B --> C["Mihomo で実測<br/>遅延 · 生存"]
    C --> D["実出口の情報<br/>地域 · 純度 · 解除 · 速度"]
    D --> E["スナップショットと 22 本のサブスク<br/>data.json · 各形式 · サブセット"]
    E --> F["selfcheck ゲート<br/>件数 · グループ · スナップショット"]
    F --> G["Cloudflare Pages<br/>nodepulse.badhope.top"]
    F --> H["30 分ごとに自動更新<br/>GitHub / Gitee / GitCode 同期"]
```

## 主な機能

| 分野 | 内容 |
| --- | --- |
| 収集と実測 | GitHub リポジトリ、Web 直リンク、日次記事ソースを並行取得。Clash YAML、Base64、`vless` / `vmess` / `trojan` / `ss` / `hysteria2` / `tuic` に対応。重複排除と私有アドレス除外、Mihomo 遅延プローブ、実出口による地域判定、地域ごとの下限とソフトクォータ。 |
| ヘルスチェック | 出口 IP、地域、ISP / ASN、IP 種別、不正スコアから換算した A–D 純度、12 サービス疎通、10 プラットフォーム解除（地域と全解除／一部解除を含む）、DL／UL 速度、パケットロス、SSH 22、EDNS DNS 地域、地域整合性、48 ラウンド履歴。 |
| サブスクと書き出し | 22 本の固定成果物 + `/sub` スマート配信（21 クライアント経路）。ページ内ビルダーは 12 形式、6 ルーティング、7 並び順、13 プレースホルダーの名前変更、JS フィルター式、件数指定に対応し、すべてクライアント側で処理。URI／Base64 は生のまま出力します。 |
| Web アプリ | 8 ビュー：概要、ノード、地域、ヘルスチェック、サブスク、IP チェック、Android、FAQ。ライト／ダークテーマ、シーンプリセット、複数フィルター、2 ノード × 15 指標比較、QR コード、共有可能なフィルター URL、フッターのソース健全性。 |
| 自動化とゲート | 30 分ごとの更新、8 時間ごとのソース探索。22 本すべてが `selfcheck.py`（JSON／YAML 解析、ポリシーグループ／ルール、実件数とメタデータ、埋め込みスナップショットの一致）を通過しないとデプロイしません。全ソース失敗時は前回の公開内容を保持します。 |
| Android | 軽量 WebView シェル v0.23.0（Android 8.0+）：Clash ワンタップ起動、共有シート、カスタム設定の Downloads 保存、オフライン再試行、更新通知。v0.11.0 から固定署名のため上書きインストール可能。 |

## ローカルで動かす

**Python 3.11+**、**Node.js 18+**、実行可能な **Mihomo** が必要です。オープンソースの変換エンジンは `site/vendor/submorph/` に同梱済みで、`npm install` は不要です。

```bash
python3 -m pip install -r collector/requirements.txt
python3 collector/collect.py --mihomo /path/to/mihomo --max-alive 200
python3 -m unittest discover -s collector/tests -v
python3 collector/selfcheck.py --site site
```

主な引数：`--mihomo`（または `MIHOMO_BIN`）、`--timeout-ms 4000`、`--workers 256`、`--max-alive 200`。ソース一覧、構成、オープンソース比較の詳細は下記ドキュメントを参照してください。

## ドキュメント

- [更新履歴 CHANGELOG](CHANGELOG.md)
- [データソース一覧](docs/SOURCES.md)
- [オープンソース比較・機能マトリクス](docs/REFERENCES-PARITY.md)
- [自律実行計画](docs/PARITY-MASTER-PLAN.md)
- [MIT License](LICENSE)

## 免責事項

無料の公共ノードは非常に不安定で、数分で使えなくなるのが普通です。敏感なアカウントへのログイン、パスワードや認証コードの入力、カード登録、支払いには使わないでください。本プロジェクトはネットワークツールと自動化の学習を目的としています。お住まいの地域の法令とネットワーク利用ルールを守ってください。
