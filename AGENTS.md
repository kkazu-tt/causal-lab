# AGENTS.md

## このリポジトリ

因果推論・計量政治・計量経済の手法を、R と Python の実例で確かめる公開サイト（Quarto のウェブサイト）。
公開先は Cloudflare Workers の静的ファイルだけの Worker（https://causal-lab.kkazu.workers.dev 、設定は `wrangler.jsonc`）。
コードは GitHub（公開）に置く。利用の集計は Cloudflare Web Analytics（Cookie を使わない）。

最初に読むもの: この文書 → `README.md` → 手本のページ `methods/did.qmd`。

## 構成

| 場所 | 中身 |
|---|---|
| `methods/<key>.qmd` | 手法ごとのページ。`<key>` は結果のファイル名にも使う |
| `index.qmd` | ダッシュボード。各ページが書いた `_results/*.json` を読んで一覧にする（最後に描画する） |
| `glossary.qmd` | 用語集。統計を習っていない人向け |
| `papers.qmd` | 新着の論文。`scripts/fetch_papers.py` が集めた `_papers.json` を、手法ごとに並べる |
| `environment.qmd` | 実行環境。R・Python・パッケージ・Quarto・ブラウザの中のエンジンの版を記録する |
| `R/setup.R` | 各ページが最初に読む。図の見た目と `record()` |
| `scripts/check_results.py` | 推定値が想定の範囲に入るか、R と Python が一致するかを確かめる |
| `scripts/check_live.py` | ヘッドレスの Chrome で各ページの「Run Code」を全部押し、ブラウザの中の例が動くかを確かめる |
| `scripts/fetch_papers.py` | 主要17誌に直近90日で載った論文を Crossref から取り、題名と要旨の語（`TOPICS`）で手法に分けて `_papers.json` に書く。取れなければ公開中の一覧を使う。日本語の題名と解説は、slack-agent の受付役が AI で書いて公開しているもの（`NOTES`）を添える |
| `scripts/write_updates.py` | 描画の最後に、手法と論文の一覧を `_site/updates.json` に書く。slack-agent の受付役が毎時読み、増えた分を Slack の `#git-webhook` に知らせる |
| `scripts/wrangler.sh` | wrangler を動かし、出力のメールアドレスを伏せる（認証エラーで wrangler が持ち主のメールを出すため。CI の wrangler はすべてこれを通す） |
| `scripts/serve.py` | `_site` を手元で配る（標準の http.server は同時の読み込みで接続がリセットされる） |
| `_extensions/r-wasm/live` | quarto-live（ブラウザの中の R と Python）。CI は毎回最新のリリースで置き換える |
| `DESCRIPTION` / `pyproject.toml` | CI が入れる R と Python のパッケージの一覧（版は固定しない） |
| `wrangler.jsonc` / `package.json` | Cloudflare への配備。wrangler だけは版を固定し、Dependabot が上げる |
| `_analytics.html` | Cloudflare Web Analytics の読み込み（全ページに入る）。token は公開の値 |
| `LICENSES/` | 同梱している quarto-live と lucide のライセンスの全文 |

## ページの規約

- front matter は `format: live-html` と `engine: knitr`。本文の最初に `{{< include ../_extensions/r-wasm/live/_knitr.qmd >}}` を置き、隠したチャンクで `source("R/setup.R")` する。コードはプロジェクトの根で動く（`execute-dir: project`）
- 読者は「誰でも」（持ち主の方針 2026-12-24「誰でもわかるように。それこそが価値」）。各ページは `## はじめての人へ`（どんなときに使うか・考え方・気をつけること）から始め、実データの例の終わりに「ひとことで言うと」を置く。文は `R/setup.R` の `plain_result()` に書き、ダッシュボードのカードも同じ文を使う
- やさしく書くときも、定着した用語（差の差法、操作変数法、信頼区間など）はそのまま使い、必要なところだけ短い説明を添える。無理に日常の言葉へ言い換えて、不自然な日本語にしない（同日の持ち主の指示）。用語は `glossary.qmd` に足す
- 節の順: はじめての人へ → 何を推定するか → 識別の仮定 → 最近の論文で変わったこと（最近の論文をもとにしたページだけ）→ 実データの例（R と Python のタブ）→ ブラウザで試す → 落とし穴 → 参考文献
- ページを足すときは、`index.qmd` の `groups` と `_quarto.yml` のメニューに同じ順で足す（`groups` に無いページがあると描画が止まる）。新しい手法を `papers.qmd` の仕分けにも入れるなら `scripts/fetch_papers.py` の `TOPICS` に語を足す
- 論文の主張は、原文か要旨で確かめたことだけを書く。書誌は Crossref で照合する。最近の論文をもとにしたページは `record()` に `recent = "著者 (年, 誌名)"` と `recent_url`（その DOI）を書く（ダッシュボードのカードに出る）
- 論文には必ずリンクを付ける。参考文献は題名に、本文の引用は「最近の論文で変わったこと」と「落とし穴」で最初に出たところに DOI（無ければ arXiv など）を埋め込み、URL をそのまま書かない
- 実データは R のパッケージに付いたものを R で読み、Python へは reticulate で渡す（`r.<名前>`）。CSV を作って配らない（データの再配布を避けるため）
- R と Python で同じ推定をしたら、`record()` に `<名前>` と `<名前>_python` を両方書く。CI が一致を確かめる
- `record("<key>", method, page, data, question, estimand, estimate, se, estimator, expect = c(下限, 上限))` を必ず呼ぶ。推定量に固有の区間があるなら `ci = c(下限, 上限)` と `ci_label` も書く（ダッシュボードは ±1.96×se の代わりにそれを出す）。`expect` は公表値か、いまの推定値の近くの狭い範囲。パッケージの更新で既定値や計算が変わったら CI が止まる
- ブラウザで試す例は、作ったデータ（シミュレーション）と、基本の R か numpy・pandas・statsmodels で書く（読者の読み込みを軽くするため）。Python のパッケージは import すると自動で読み込まれるので、front matter に `pyodide:` を書かない。webR でパッケージが要るときだけ `webr: packages: [...]` を書く
- 入力のスライダーは OJS（`viewof x = Inputs.range(...)`、`//| echo: false`）で作り、webR のブロックに `#| input:` と `#| autorun: true` を付ける
- 文章は常体（だ・である）。1文に1つのことを書き、主張には参考文献を付ける。図は `R/setup.R` の色（`col_main`・`col_second`）を使い、凡例は2系列以上のときだけ付ける

## 版の方針

R・R のパッケージ・Python・Python のパッケージ・Quarto・quarto-live は版を固定しない。CI が毎回最新を入れて作り直し、
描画 → `check_results.py` → `check_live.py` の全部が通ったときだけ公開する。落ちたら公開は前の版のままで、
`report-failure.yml` が Issue を立てる。使った版は `environment.qmd` のページに残る。

ブラウザの中の webR と Pyodide の版は、quarto-live の既定に任せる。2026-10-21 に Pyodide だけを最新（314.0.7）にすると、
読み込むファイルの名前が変わっていて quarto-live 0.2.0 では動かなかった。版の組み合わせは quarto-live の作者が確かめたものを使う。

## 手元での確認

```sh
export PATH="$HOME/.local/quarto/1.10.19/bin:$PATH"   # Quarto は ~/.local/quarto に展開してある
uv sync                                                # Python の依存（.venv）
python3 scripts/fetch_papers.py                        # 新着の論文（papers.qmd と index.qmd が読む。初回だけ必要）
quarto render                                          # 全ページ。1ページなら quarto render methods/did.qmd
python3 scripts/check_results.py
python3 scripts/serve.py 8765 &                        # サンドボックスの外で
uv run --no-project --with playwright python scripts/check_live.py http://127.0.0.1:8765   # サンドボックスの外で
```

## 環境の注意（Claude Code のサンドボックス）

- `.git` への書き込み（`git init`・`commit`）、`quarto add`（Deno が macOS の証明書を読めない）、ポートの待ち受け（`serve.py`）、Chrome の起動（`check_live.py`）、R のパッケージの導入は、サンドボックスの外で実行する
- R のパッケージは CRAN のバイナリで入れる（`install.packages(..., type = "binary")`）。cregg は R 4.6 のバイナリが無い（2026-10-21）

## 公開と並行作業

- 公開は CI（`.github/workflows/build-deploy.yml`）だけが、main からの実行のときに行う。ジョブは build（R・Python・playwright。合鍵なし）→ deploy（合鍵あり。lockfile で固定した wrangler だけ）→ verify（合鍵なし。本番の environment.html が成果物と同じかと check_live.py）→ rollback（合鍵あり。deploy か verify が落ちたときだけ、控えた版に戻し、戻ったかを確かめる）。合鍵は secret の `CLOUDFLARE_API_TOKEN`・`CLOUDFLARE_ACCOUNT_ID`
- Python のパッケージは CI で公開から3日たった版だけを使う（`UV_EXCLUDE_NEWER`）。R のパッケージにはこの待ちが無い
- 手元からの配備（`npx wrangler deploy`、サンドボックスの外）は、CI が使えないときの非常手段に限る
- Dependabot の PR は、PR の `Build and deploy` が通ると、npm（wrangler）の minor・patch だけを `dependabot-auto-merge.yml` がマージして配備を起動する。Actions の更新は skill `dependabot-pr-triage` の手順で確かめてからマージする。major と 0.x の minor は、skill `dependabot-pr-triage` §4 の手順で前と後を実測で比べ、変わらなければ入れる（2026-12-26 に持ち主が「自律的に update したい」と明示）。認証・DB・お金などの例外と、違いが出たものだけを持ち主に渡す
- main への直接の push で運用する。push の前に `quarto render` と2つの検査を手元で通す
- ステージは自分が触ったパスを名指しする。検証が済んだ作業はすぐにコミットする
- 持ち主の非公開ノートや授業資料を本文に写さない。本文と例は公開の文献とデータで書く
