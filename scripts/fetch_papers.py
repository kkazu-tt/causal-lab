"""主要誌に最近載った論文のうち、このサイトの手法を使う・論じるものを集め、_papers.json に書く（papers.qmd が読む）。

Crossref（鍵なし）から、過去 DAYS 日に DOI が登録された論文の題名と要旨を取り、TOPICS の語で手法に分ける。語が当たっただけの
機械の仕分けで、中身は確かめていない。Elsevier・シカゴ大学出版局・Taylor & Francis の雑誌は要旨を登録していないので、題名だけで分ける。
取れなければ、公開中の updates.json の一覧をそのまま使う（一覧の古さは取得日で分かる）。OpenAlex は、鍵が無いと
同じ IP の全員で1日の枠を分け合うので（2026-12-24 に応答で確認）、Actions からは使わない。

日本語の題名（ja）と解説（note）は、非公開の slack-agent の受付役が AI に書かせて NOTES に置いたものを添える。
新しい論文の解説は、この一覧を受付役が読んでから書くので、載るのは次の作り直し（火曜）から。
"""

import datetime
import html
import json
import pathlib
import re
import time
import urllib.parse
import urllib.request

DAYS = 90
LIVE = "https://causal-lab.kkazu.workers.dev/updates.json"
NOTES = "https://slack-agent.kkazu.workers.dev/causal-lab-notes.json"
OUT = pathlib.Path(__file__).resolve().parent.parent / "_papers.json"
UA = {"User-Agent": "causal-lab (weekly build, stdlib urllib)"}

JOURNALS = {
    "0003-0554": "American Political Science Review",
    "0092-5853": "American Journal of Political Science",
    "0022-3816": "The Journal of Politics",
    "1047-1987": "Political Analysis",
    "0007-1234": "British Journal of Political Science",
    "2049-8470": "Political Science Research and Methods",
    "0002-8282": "American Economic Review",
    "0012-9682": "Econometrica",
    "0033-5533": "The Quarterly Journal of Economics",
    "0022-3808": "Journal of Political Economy",
    "0034-6527": "The Review of Economic Studies",
    "0034-6535": "The Review of Economics and Statistics",
    "0304-4076": "Journal of Econometrics",
    "1945-7782": "American Economic Journal: Applied Economics",
    "0022-0515": "Journal of Economic Literature",
    "0735-0015": "Journal of Business & Economic Statistics",
    "1368-4221": "The Econometrics Journal",
}

# 手法の名前・最初に開くページ・題名と要旨で探す語。上から順に、最初に当たった手法に入れる
TOPICS = [
    ("シフトシェア操作変数", "shift-share", r"shift[- ]share|\bbartik\b"),
    ("ローカル・プロジェクション", "local-projections", r"local projections?\b"),
    ("合成統制法", "synth", r"synthetic (control|difference)|matrix completion|interactive fixed effects"),
    ("差の差法", "did", r"differences?[- ]in[- ]differences?|diff-in-diff|parallel[- ]trends|staggered (adoption|rollout|treatment)|event[- ]stud(y|ies)"),
    ("回帰不連続", "rd", r"(regression|boundary|geographic) discontinuit|regression kink|\bRDD?\b design"),
    ("コンジョイントとリスト実験", "conjoint", r"\bconjoint\b|list experiment|item count technique|factorial experiment"),
    ("MRP と調査の補正", "mrp", r"poststratif|multilevel regression|\bMRP\b|small[- ]area estimat|nonresponse|survey weight"),
    ("テキストと機械のラベル", "predicted-labels", r"text[- ]as[- ]data|text analysis|text classif|supervised classif|topic model|large language model|\bLLMs?\b|word embedding"),
    ("操作変数法", "iv", r"instrumental[- ]variable|two[- ]stage least squares|\b2SLS\b|local average treatment effect|weak(ly)? (instrument|identif)|(judge|examiner) (leniency|fixed effects|design)|marginal treatment effect"),
    ("感度分析と境界", "sensitivity", r"sensitivity analys[ie]s|omitted[- ]variable|unmeasured confound|unobserved confound|partial(ly)? identif|sharp bounds|\bLee bounds|sample selection"),
    ("機械学習と効果の違い", "dml", r"debiased machine learning|double machine learning|causal (forest|machine learning)|heterogeneous treatment effects?|treatment effect heterogeneity|policy learning|conditional average treatment"),
    ("マッチングと重み付け", "matching", r"propensity score|covariate balanc|inverse[- ]probability[- ]weight|matching estimat|entropy balanc|unconfoundedness"),
]
NOT_ARTICLE = re.compile(r"^(erratum|corrigendum|correction|editorial|front matter|back matter|book review|retraction)|[–—-] ?(erratum|corrigendum|correction|addendum)$", re.I)


def get(url):
    for wait in (10, 30, None):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as response:
                return json.load(response)
        except (OSError, ValueError) as e:
            code = getattr(e, "code", 500)
            if wait is None or (code < 500 and code != 429):  # 待っても直らない断りは、すぐ諦める
                raise
            print(f"::notice::{wait} 秒待ってやり直します: {e}")
            time.sleep(wait)


def topic(text):
    return next((name for name, _, words in TOPICS if re.search(words, text, re.I)), None)


def plain(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(html.unescape(text)))).strip(" *")


def fetch(today):
    query = urllib.parse.urlencode({
        "filter": ",".join([f"issn:{i}" for i in JOURNALS] + ["type:journal-article", f"from-created-date:{today - datetime.timedelta(days=DAYS)}"]),
        "select": "DOI,title,abstract,created,ISSN", "rows": 1000,
    })
    found = get(f"https://api.crossref.org/works?{query}")["message"]
    if found["total-results"] > len(found["items"]):
        raise ValueError(f"{found['total-results']} 件のうち {len(found['items'])} 件しか取れませんでした")
    papers = []
    for work in found["items"]:
        title = plain(" ".join(work.get("title") or []))
        name = topic(f"{title} {plain(work.get('abstract', ''))}")
        if name and not NOT_ARTICLE.search(title):
            papers.append({"doi": work["DOI"], "title": title, "topic": name,
                           "date": work["created"]["date-time"][:10],
                           "journal": next(JOURNALS[i] for i in work["ISSN"] if i in JOURNALS)})
    if not papers:
        raise ValueError("1件も当たりませんでした（応答の形が変わった疑い）")
    return {"fetched": str(today), "papers": sorted(papers, key=lambda p: (p["date"], p["doi"]), reverse=True)}


if __name__ == "__main__":
    try:
        data = fetch(datetime.date.today())
    except (OSError, ValueError, KeyError) as e:
        print(f"::warning::新着の論文を取れなかったので、公開中の一覧を使います: {e}")
        live = get(LIVE)
        data = {"fetched": live["fetched"], "papers": live["papers"]}
    try:
        notes = get(NOTES)
    except (OSError, ValueError) as e:
        print(f"::warning::解説を取れなかったので、公開中の解説を使います: {e}")
        notes = {p["doi"]: {"title": p.get("ja"), "note": p.get("note")} for p in get(LIVE)["papers"]}
    for p in data["papers"]:
        # 改行を残すと、papers.qmd の ```{=html} の囲みを抜けられる。1行に潰す
        p["ja"], p["note"] = (" ".join(str(notes.get(p["doi"], {}).get(k) or "").split()) for k in ("title", "note"))
    data["topics"] = [{"name": name, "page": page} for name, page, _ in TOPICS]
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(data['papers'])} 件、うち解説つき {sum(bool(p['note']) for p in data['papers'])} 件（取得日 {data['fetched']}）")
