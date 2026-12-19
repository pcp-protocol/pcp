---
lang: ja
title: Portable Context Protocol
description: 自分で管理する AI コンテキストのための、オープンで独立したプロトコルです。プロフィール、メモリー、接続を 1 つの URL にまとめ、どの MCP クライアントからも使えます。
---

<div align="center" markdown="1">

<img src="../assets/banner.svg" alt="PCP（Portable Context Protocol）: 自分で管理する 1 つの URL で、持ち運べる AI コンテキスト" width="100%">

<p>
  <a href="https://github.com/pcp-protocol/pcp/blob/main/SPEC.md"><img src="https://img.shields.io/badge/spec-v0.4--rc1-C8341C?style=flat-square&labelColor=17130E" alt="仕様 v0.4、リリース候補 1"></a>
  <a href="#status"><img src="https://img.shields.io/badge/status-release%20candidate-8A7F6C?style=flat-square&labelColor=17130E" alt="リリース候補、コメント受付中"></a>
  <a href="https://github.com/pcp-protocol/pcp/actions/workflows/check.yml"><img src="https://img.shields.io/github/actions/workflow/status/pcp-protocol/pcp/check.yml?branch=main&style=flat-square&labelColor=17130E&label=conformance%20suite" alt="リファレンスサーバーでの適合性テストスイート"></a>
  <a href="https://modelcontextprotocol.io"><img src="https://img.shields.io/badge/built%20on-MCP%20·%20OAuth%202.1%20·%20Markdown-C8341C?style=flat-square&labelColor=17130E" alt="MCP、OAuth 2.1、Markdown の上に構築"></a>
  <a href="https://github.com/pcp-protocol/pcp/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-Apache%202.0-6F6657?style=flat-square&labelColor=17130E" alt="Apache 2.0 ライセンス"></a>
</p>

<div class="pcp-lang" markdown="1">

[English](../README.md) · [Español](../es/index.md) · [Deutsch](../de/index.md) · [Français](../fr/index.md) · **日本語** · [한국어](../ko/index.md)

</div>

# Portable Context Protocol

**自分で所有する AI コンテキストのための、オープンなプロトコルです。**

プロフィール、メモリー、接続を、自分で管理する 1 つの URL にまとめます。<br>どの AI アシスタントからも、どのデバイスからも、どのベンダーの製品からも使えます。

[仕様を読む](../SPEC.md) · [適合性テストスイート](https://github.com/pcp-protocol/pcp/tree/main/conformance) · [スキーマ](https://github.com/pcp-protocol/pcp/tree/main/schemas/0.4) · [実装](#implementations) · [ロードマップ](../ROADMAP.md) · [参加する](#get-involved)

*仕様、スキーマ、適合性テストスイートは英語で書かれています。このページは翻訳です。英語版と内容が異なる場合は、英語版が正しいものとします。*

</div>

**15** の標準 MCP ツール · **292** のテスト可能な要件 · **3** 種類のコンテキスト · **1** つの URL · 新しいトランスポートは **0**

PCP はオープンで独立したプロトコルです。どの企業にも製品にも属しません。誰でも無料で、どんな目的でも、許可なく実装できます。変更は公開の場で提案され、決定されます。詳しくは [`GOVERNANCE.md`](../GOVERNANCE.md) をご覧ください。

---

## 課題

どの AI アシスタントも、あなたについてのメモリーを作っています。そして、それぞれが自分のサイロに閉じ込めています。Claude が知っていることを ChatGPT は知りません。コーディングエージェントが先週学んだことを、スマートフォンのアシスタントは見たことがありません。プロバイダーを乗り換えると、コンテキストは置き去りになります。

メールは何十年も前にこの問題を解決しました。オープンなプロトコルのおかげで、好きなクライアントと好きなサーバーを選び、その間を移動できます。**PCP は AI コンテキストに同じことをします。**

## 仕組み

> MCP に対応したアシスタントを開きます。コンテキストの URL を貼り付けます。1 つの同意画面で、共有する内容を選びます。これでアシスタントはあなたの好みや履歴を把握します。アクセスはいつでも取り消せますし、監査することも、別の場所へ持ち出すこともできます。

PCP サーバーは、well-known URL で自身の情報を公開します。

```http
GET /.well-known/pcp.json
```

```json
{
  "pcp_version": "0.4",
  "kind": "personal",
  "controller_type": "human",
  "mcp_endpoint": "https://ctx.example.com/mcp",
  "resource_metadata": "https://ctx.example.com/.well-known/oauth-protected-resource/mcp",
  "connection_types": ["notes", "mail"],
  "features": ["changes"],
  "export": true,
  "encryption": { "key_custody": "user", "readable_by": ["principals", "host_in_request"] }
}
```

あとはどの MCP クライアントも、許可されたスコープの範囲内で標準ツール（`context_brief`、`profile_get`、`memory_search`、`memory_write` など）を使えます。コーディングアシスタントには `memory:read` が与えられます。あなたが許可しない限り、`profile.health` を見ることはありません。

## MCP だけでは足りないのか

MCP は、AI がツールを呼び出すための仕組みです。どのクライアントもどのサーバーのツールでも呼び出せ、モデルは見つけたスキーマに合わせて動きます。PCP はこの呼び出しを変えません。MCP が決めていない部分を補います。

- **移行。** あるサーバーからコンテキスト全体をエクスポートし、別のサーバーにインポートします。アーカイブは誰でも検証できる形式です（SPEC §8）。MCP は保存されたデータについては何も定めていません。
- **権限。** どのサーバーでも同じスコープ、パーティション、機密度、レビューを使います（SPEC §5、§7）。そのため、サードパーティのエージェントにメモリーの一部を渡しても、何を読めるのかを正確に把握できます。
- **どこでも同じ意味。** メモリーページはどのサーバーでも、種類、レビュー状態、日付を持ちます。PCP を知っているエージェントは、ツールごとに覚え直す必要がありません。

MCP はプラグです。PCP は、データが何を意味し、誰が読めて、どう移動するかを定めます。

## 2 分で試す

自分のマシンで、リファレンスサーバーを起動し、適合性テストスイート一式を実行します。

```bash
git clone https://github.com/pcp-protocol/pcp && cd pcp
python3 -m venv .venv && . .venv/bin/activate
pip install -r conformance/requirements.txt
conformance/run-reference.sh .venv/bin/python
```

小さなインメモリの v0.4 サーバーが起動し、個人用、仕事用、チーム用の 3 つのコンテキストを提供します。スイートはこの 3 つをすべて検査し、続いて意図的に壊した 11 のビルドを検査して、それぞれが失敗することを確認します。次に、スイートを自分のサーバーに向けてみてください。デフォルトでは読み取り専用です。

```bash
cd conformance
python3 -m pcp_conformance run --endpoint https://ctx.example.com/mcp
```

Python 3.10 以降が必要です。各結果には検査した要件 ID が付くので、レポートは「AUTH-25 pass, SEC-10 fail」のように読めます。書き込み、OAuth、アーカイブ検査を有効にするオプションについては、[適合性テストスイート](https://github.com/pcp-protocol/pcp/tree/main/conformance)をご覧ください。

## 仕様が定めること

PCP は小さな仕様で、すでに使われている標準だけで成り立っています。[MCP](https://modelcontextprotocol.io)、OAuth 2.1、そしてプレーンな Markdown です。コンテキストの持ち主は、1 人の個人（`personal`）、1 人の仕事上の活動（`work`）、または人とエージェントのグループ（`team`）のいずれかです。

### 01 · ディスカバリー

`/.well-known/pcp.json` にある 1 つの JSON ドキュメントで、次のことがわかります。サーバーが話すバージョン、提供するコンテキストの種類、MCP エンドポイントの場所、使っているオプション機能、ホストが提供する接続の種類、そしてデータを読めるのは誰か。個人用コンテキストに人がどんな接続を連携したかは含まれません。それは個人データだからです。1 つのホストが多数のコンテキストを提供できますが、クライアントは 1 回の許可につき 1 つのコンテキストに紐づきます。_SPEC §2_

### 02 · 認可と同意

OAuth 2.1 に基づく現行の MCP 認可を使います。保護リソースメタデータ、クライアント登録、オーディエンスに紐づいたトークン、ツールがより広いスコープを必要とするときのステップアップ、そしてカテゴリーごとに共有内容を選べる 1 つの同意画面です。組織は、仕事用コンテキストのサインインを管理できます。_SPEC §3_

### 03 · プロフィール

個人には構造化された `profile.core`、チームには `profile.team` があり、さらに `pcp.health` のような拡張名前空間を加えられます。機密性の高い名前空間は独自のスコープを持つので、1 つを許可しても他が許可されることはありません。_SPEC §4_

### 04 · メモリー

長期メモリーは、YAML フロントマター付きの Markdown ページとして、人が読めるパスに保存されます。パーティションはチームコンテキストの各部分を分け、レビューはエージェントの提案をチームが承認できるようにし、検索ルールは検索が返すべきものを定めます。サーバーがなくても、それ単体で読めます。_SPEC §5_

### 05 · 共通のツール群

15 の標準ツールがあり、それぞれに入力と出力のスキーマ、タイトル、アノテーションがあります。そのため、どのクライアントもどのサーバーで同じツール群を見ます。

| 読み取り | 書き込み | 管理 |
|---|---|---|
| `context_brief` · `profile_get` · `memory_search` · `memory_read` · `memory_list` · `memory_changes` · `partition_list` | `profile_update` · `memory_write` · `memory_propose` | `review_list` · `review_resolve` · `audit_list` · `export_create` · `erase_request` |

_SPEC §6 · [`tools.schema.json`](https://github.com/pcp-protocol/pcp/blob/main/schemas/0.4/tools.schema.json)_

### 06 · スコープ、委任、監査

明確な階層と安全なデフォルトを持つスコープの文法、チーム向けのパーティションアクセス、本人を明示したうえで本人の代わりに動くエージェント、そして本人が読めるアクセスログを定めます。_SPEC §7_

### 07 · エクスポート、インポート、消去

適合するには完全なエクスポートが必須で、検証可能なマニフェスト付きのアーカイブで出力します。インポートには、競合と鍵の管理についてのルールがあります。消去すると受領証が残りますが、そこに消去した内容は含まれません。ホストの乗り換えは、エクスポートとインポートだけで済みます。_SPEC §8_

### 08 · 正直な暗号化の表明

誰が鍵を持ち、誰がデータを読めるかを表す小さな語彙（`key_custody`、`readable_by`）を定めます。これはディスカバリーで宣言され、すべてのアーカイブに引き継がれます。「暗号化済み」は検証できる意味を持つ言葉で、宣伝文句ではありません。_SPEC §2.4、§8.4_

## 原則

- **コンテキストはあなたのもの。** 適合には完全なエクスポートとインポートが必須です。データを返せないサーバーは PCP サーバーではありません。
- **同意はカテゴリーごとに、全部か無しかではなく。** 健康、法務、家族、金融のデータは別々の名前空間にあり、それぞれ独自の OAuth スコープを持ちます。
- **1 つの URL で、どのクライアントからも。** MCP を話せるなら、あなたのコンテキストを使えます。SDK も新しいトランスポートも不要です。
- **どこでも動かせる。** ノートパソコン、ローカル LLM の隣の Raspberry Pi、自宅サーバー、ホスティング事業者。通信形式は同じなので、ホストの乗り換えはエクスポートとインポートで済みます。
- **正直な表明。** 「暗号化済み」や「エクスポート可能」といった用語は仕様で定義され、検証できます。宣伝文句ではありません。
- **設計からベンダー中立。** 仕様は、特定のクラウド、データベース、モデルプロバイダー、企業を必須にしてはなりません。特別扱いされる実装はありません。

<a id="status"></a>

## ステータス

**v0.4 リリース候補 1（v0.4-rc1）。** v0.4 では、接続のルールを定めます。ディスカバリーで何を公開するか、安定した ID、本人の操作が必要な接続のためのエラー、ホストが保持してよいもの、などです。さらに、パーティション単位の鍵管理、変更フィード、他のパーティションからも読めるページ、参照によるインポート、`pcp_version` の意味の定義を追加します。この候補版は、タグを付ける前に少なくとも 14 日間コメントを受け付けます。新しい点は[リリースノート](../docs/release-notes-0.4.md)に、v0.3 のサーバーやクライアントが変更すべき点は [SPEC 付録 C](../SPEC.md#appendix-c-migrating-from-v03-informative) にまとめています。

v0.3 はリリース済みのバージョンで、独立した実装同士がこれに沿って構築し、相互にテストできる最初のバージョンです。使う場合は [`v0.3`](https://github.com/pcp-protocol/pcp/tree/v0.3) タグに固定してください。PCP は 1.0 より前なので、今後の v0.x でも変更が入る可能性があります。その場合は移行ノートを用意します。

今がプロトコルを形作るのにちょうどよい時期です。早い段階のフィードバックは仕様を変えます。遅いフィードバックが変えるのは v2 です。

今後の予定をバージョンごとにまとめたものは [`ROADMAP.md`](../ROADMAP.md) にあります。

<a id="implementations"></a>

## 実装

PCP のサーバーやクライアントは誰でも作れます。掲載はすべての実装に開かれています。オープンソースでも商用でも、セルフホストでもホスティングでも構いません。掲載はお墨付きを意味しません。実装を作っている方は、PR を出して追加してください。

適合を表明している実装はまだありません。[適合性テストスイート](https://github.com/pcp-protocol/pcp/tree/main/conformance)は、[`docs/conformance.md`](../docs/conformance.md) のすべての要件に照らしてサーバーを検査します。プロファイルへの適合を表明する方法は SPEC §10 に書かれています。

| プロジェクト | 役割 | ライセンス | ステータス |
|---|---|---|---|
| [TomaTío](https://tomatio.ai) | **リファレンス実装。** 人と AI エージェントのチームに共有メモリーを提供する WordPress プラグイン。`team` コンテキストを提供し、PCP のエクスポートとインポートに対応 | オープンソース（GPL） | v0.3 の `team` コンテキストを実装済み。v0.4 は対応中。適合はまだ表明していません |
| [MultiPass](https://multipass.host) | ホスティング型の個人用コンテキスト。1 人のメモリーとプロフィールを、どの MCP クライアントからも使えるようにし、鍵は本人が持ちます | 商用、ホスティング | v0.4 の `personal` コンテキストを提供。適合はまだ表明していません |
| [Refugio](https://github.com/Phantazein-apps/refugio) | Mac 向けのローカル AI（Ollama）。MCP で自分のツールにアクセスします | オープンソース（MIT） | PCP クライアントを計画中。現在はローカルの stdio MCP サーバーにしか接続できず、ネットワーク越しのコンテキストには OAuth 付きの Streamable HTTP が必要です（SPEC §3） |

リファレンス実装は、メンテナーが最初に仕様を試す対象です。それ以外は他の実装と同じです。PCP を所有せず、意思決定で特別な立場もなく、仕様がこの実装に依存することもありません。

### 計画中: PCP + Refugio による完全ローカル構成

PCP は*コンテキスト*の避難所、[Refugio](https://github.com/Phantazein-apps/refugio) は*計算*の避難所です。Refugio はデータを自分のマシンに置いたままにするローカル LLM です（ウェブ検索とクラウドモデルはオプトイン）。この 2 つを組み合わせて、完全に自分で主権を持てる構成を目指しています。ただし、まだどれもエンドツーエンドでは動きません。

- **PCP クライアントとしての Refugio。** Refugio は、自分で stdio 経由で起動した MCP サーバーにしか接続できません。ホスティング型のようにネットワーク越しに届くコンテキストには OAuth 付きの Streamable HTTP（SPEC §3.1、§3.2）が必要ですが、Refugio はまだ実装していません。実装されれば、ローカルモデルもスマートフォンの Claude と同じメモリーとプロフィールを使えるようになります。
- **同じマシン上の PCP サーバー。** 仕様には localhost プロファイル（SPEC §9.4）があり、自分のデバイス上のランタイムが stdio でコンテキストを提供してもかまいません（SPEC §3.1）。そうすれば、何もデバイスの外に出ません。Refugio はまだサーバーをホストしません。
- **PCP コンテキストとしての Refugio のメモリー。** Refugio のメモリーバックエンド（MemPalace、または非公開の GitHub リポジトリにある Markdown ファイル）は PCP の形式を使っておらず、Refugio にはまだエクスポート機能もありません。この対応付けは今後の課題です。

<a id="get-involved"></a>

## 参加する

- **仕様を読む**: [`SPEC.md`](../SPEC.md)。第 11 節に未解決の問いをまとめています。
- **ロードマップから選ぶ**: [`ROADMAP.md`](../ROADMAP.md) に各バージョンで必要なことを挙げています。[`good first issue`](https://github.com/pcp-protocol/pcp/labels/good%20first%20issue) ラベルの付いた Issue は小さく、単独で取り組めます。
- **Issue を作る**: 設計上の疑問、足りない点、自分のユースケースに合わない点など。
- **作業を追う**: [プロジェクトボード](https://github.com/orgs/pcp-protocol/projects/1)で、ロードマップのすべての Issue とその状況を見られます。
- **質問や議論をする**: まだ Issue になっていない質問やアイデアは [Discussions](https://github.com/pcp-protocol/pcp/discussions) へどうぞ。
- **実装を作る**: サーバー、クライアント、インポーター、適合性テストなど。動くコードが最も重みを持ちます。相互運用を一緒にテストできるよう、Issue を作ってください。
- **ホスティングする**: ホスティング基盤を運営しているなら、PCP はメール、ストレージ、ウェブサイトと並べて提供できるよう設計されています。顧客ごとに 1 つのコンテキスト、標準のエクスポート、ロックインなしです。仕様に何が必要か、ぜひ聞かせてください。
- **拡張を書く**: 新しいプロフィール名前空間や接続については [`extensions/`](https://github.com/pcp-protocol/pcp/tree/main/extensions) をご覧ください。
- **堅牢にする**: [`SECURITY.md`](../SECURITY.md) はコミュニティで育てていく文書です。セルフホストしている方からの現場の報告は特に歓迎します。

協力の方法は [`CONTRIBUTING.md`](https://github.com/pcp-protocol/pcp/blob/main/CONTRIBUTING.md) を、変更の決め方は [`GOVERNANCE.md`](../GOVERNANCE.md) をご覧ください。参加者は全員、[行動規範](https://github.com/pcp-protocol/pcp/blob/main/CODE_OF_CONDUCT.md)に従います。

## リポジトリの構成

| パス | 内容 |
|---|---|
| [`SPEC.md`](../SPEC.md) | プロトコルの仕様 |
| [`ROADMAP.md`](../ROADMAP.md) | 各バージョンに必要なことと、協力できる場所 |
| [`schemas/0.4/`](https://github.com/pcp-protocol/pcp/tree/main/schemas/0.4) | v0.4 の JSON Schema。ディスカバリー、保護リソースメタデータ、プロフィールと拡張名前空間、メモリーページのフロントマター、ツール、接続、監査エントリー、エクスポートマニフェスト、消去の受領証。[`schemas/0.3/`](https://github.com/pcp-protocol/pcp/tree/main/schemas/0.3) には v0.3 のスキーマを変更せずに残しています |
| [`examples/0.4/`](https://github.com/pcp-protocol/pcp/tree/main/examples/0.4) | スキーマで検証できるサンプル（`invalid/` のものは失敗しなければなりません）。[`examples/0.3/`](https://github.com/pcp-protocol/pcp/tree/main/examples/0.3) には v0.3 のサンプルを残しています |
| [`scripts/validate_schemas.py`](https://github.com/pcp-protocol/pcp/blob/main/scripts/validate_schemas.py) | すべてのスキーマ、サンプル、サンプルアーカイブを検査します（`pip install jsonschema pyyaml`） |
| [`conformance/`](https://github.com/pcp-protocol/pcp/tree/main/conformance) | 適合性テストスイート、そのリファレンスサーバー、アーカイブチェッカー |
| [`extensions/`](https://github.com/pcp-protocol/pcp/tree/main/extensions) | 拡張名前空間のレジストリと作成ガイド |
| [`docs/`](https://github.com/pcp-protocol/pcp/tree/main/docs) | 適合要件、[v0.4 のリリースノート](../docs/release-notes-0.4.md)、[正誤表](../docs/errata.md)、参考ガイド（[クライアントの接続](../docs/connect-a-client.md)、他のメモリー形式との相互運用、管理 API、ネットワーク、プロフィールの初期設定、スタイルプロフィール） |
| [`SECURITY.md`](../SECURITY.md) | セルフホストする人とホスティング事業者向けの脅威モデルとベストプラクティス |
| [`CONTRIBUTING.md`](https://github.com/pcp-protocol/pcp/blob/main/CONTRIBUTING.md) | 協力の方法 |
| [`GOVERNANCE.md`](../GOVERNANCE.md) | 仕様の変更をどう提案し、どう決めるか |
| [`CODE_OF_CONDUCT.md`](https://github.com/pcp-protocol/pcp/blob/main/CODE_OF_CONDUCT.md) | お互いへの接し方 |

## ライセンス

仕様のテキスト、スキーマ、サンプルは [Apache 2.0](https://github.com/pcp-protocol/pcp/blob/main/LICENSE) でライセンスされています。誰でも無料で、どんな目的でも PCP を実装できます。適合要件を満たす実装は、PCP を実装していると名乗ってかまいません。ただし、プロジェクトが自社製品を推奨しているかのように示すことは誰にもできません。

## ガバナンス

PCP は、コントリビューターによって [`pcp-protocol`](https://github.com/pcp-protocol) Organization で公開の形で開発されています。意思決定は公開の Issue とプルリクエストで、技術的な妥当性にもとづいて行います。特別な立場を持つ企業や実装はなく、どれも「公式」ではありません。詳しくは [`GOVERNANCE.md`](../GOVERNANCE.md) をご覧ください。

---

<p align="center">
  <em>あなたのコンテキストを、自分で管理する 1 つの URL に。</em><br><br>
  <a href="https://github.com/pcp-protocol/pcp/blob/main/SPEC.md">仕様</a> ·
  <a href="https://github.com/pcp-protocol/pcp/tree/main/conformance">適合性</a> ·
  <a href="https://github.com/pcp-protocol/pcp/blob/main/ROADMAP.md">ロードマップ</a> ·
  <a href="https://pcp-protocol.github.io/pcp/">ウェブサイト</a> ·
  <a href="https://github.com/pcp-protocol/pcp/issues">Issue</a> ·
  <a href="https://github.com/pcp-protocol/pcp/blob/main/GOVERNANCE.md">ガバナンス</a> ·
  <a href="https://github.com/pcp-protocol/pcp/blob/main/LICENSE">Apache 2.0</a>
</p>
