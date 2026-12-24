"""いま載っている手法と新着の論文を _site/updates.json に書く（quarto render の最後に動く）。

slack-agent が1時間に1回これを読み、増えた手法と論文を Slack に知らせる。fetch_papers.py は、Crossref から取れないときの控えにも使う。
"""

import json
import pathlib

root = pathlib.Path(__file__).resolve().parent.parent
results = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((root / "_results").glob("*.json"))]
feed = json.loads((root / "_papers.json").read_text(encoding="utf-8"))
(root / "_site" / "updates.json").write_text(
    json.dumps({
        "methods": [{"page": r["page"], "title": r["method"]} for r in results],
        "fetched": feed["fetched"],
        "papers": feed["papers"],
    }, ensure_ascii=False, indent=1),
    encoding="utf-8",
)
