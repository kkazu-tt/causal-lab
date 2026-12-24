# 因果推論ラボ

因果推論・計量政治・計量経済の手法を、R と Python の実例で確かめるダッシュボード。
https://causal-lab.kkazu.workers.dev

## エージェント向けの入口

- 規則と構成: [AGENTS.md](AGENTS.md)
- ページの手本: [methods/did.qmd](methods/did.qmd)

| やりたいこと | コマンド |
|---|---|
| 新着の論文を取り直す（初回の描画の前に必要） | `python3 scripts/fetch_papers.py` |
| 全ページを作る | `quarto render` |
| 1ページだけ作る | `quarto render methods/did.qmd` |
| 推定値を確かめる | `python3 scripts/check_results.py` |
| ブラウザの中の例を確かめる | `python3 scripts/serve.py 8765 &` のあと `uv run --no-project --with playwright python scripts/check_live.py http://127.0.0.1:8765` |

変えてはいけない前提:

- 版は固定しない。CI が毎週と push のたびに最新の R・Python・パッケージで作り直し、検査が全部通ったときだけ公開する
- データは R のパッケージに付いたものを読む。合うものが無い手法は、作ったデータと明記する。CSV を作って配らない
- 非公開のノートや授業資料を本文に写さない

## ライセンス

- コード（R・Python・スクリプト、ページの中のコード片を含む）は MIT（[LICENSE](LICENSE)）
- ページの文章と図は [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.ja)
- データは各 R パッケージのライセンスに従う
- 新着の論文の書誌は [Crossref](https://www.crossref.org) の公開データ
- `_extensions/r-wasm/live` は [quarto-live](https://github.com/r-wasm/quarto-live)（MIT、全文は [LICENSES/quarto-live.md](LICENSES/quarto-live.md)）
- トップページのアイコンは [lucide](https://lucide.dev)（ISC、一部は Feather 由来の MIT。全文は [LICENSES/lucide.txt](LICENSES/lucide.txt)）
- ルートの [LICENSE](LICENSE) は、上の2つを除くこのリポジトリのコードに適用する

## 自動で回るもの

| いつ | 何を |
|---|---|
| main への push、毎週月曜と火曜 | 最新の R・Python・パッケージ・Quarto・quarto-live で作り直し、推定値とブラウザの中の例を確かめ、通れば Cloudflare Workers に公開して本番でも確かめる |
| 作り直しのあと | 手法か新着の論文が増えていれば、非公開の slack-agent が、新しい論文の日本語の題名と解説を AI で書き、Slack に知らせる（サイトの `updates.json` を毎時読む）。解説は火曜の作り直しでサイトに載る |
| 失敗したとき | 公開は前の版のまま（本番の確認に落ちたら前の版に戻す）。Issue が立つ |
