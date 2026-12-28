"""Create the standalone review and a repository preview from the same observations."""
from datetime import date
import csv
import json

from sources import PEERS, ROOT, TAGS, require, tag_for


def preview(rows):
    bars = []
    for i, r in enumerate(sorted(rows, key=lambda x: -x["revenue_growth_pct"])):
        y = 157 + 78 * i
        bars.append(f'<text x="38" y="{y+10}" class="name">{r["company"]}</text>')
        for k, delta, color in [("revenue_growth_pct", -13, "#216382"), ("gross_growth_pct", 14, "#088365")]:
            width = r[k] * 11
            bars.append(f'<rect x="225" y="{y+delta}" width="{width:.2f}" height="16" rx="3" fill="{color}"/>')
            bars.append(f'<text x="{236+width:.2f}" y="{y+delta+14}" class="value">{r[k]:.2f}%</text>')
        bars.append(f'<text x="830" y="{y+10}" class="name">{r["gross_margin_pct"]:.2f}%</text>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 408" role="img" aria-labelledby="title desc">
<title id="title">Cloud infrastructure peers in Q3 2026</title>
<desc id="desc">DigitalOcean had the fastest revenue growth and the slowest gross profit growth. Datadog had the fastest gross profit growth.</desc>
<style>text{{font:16px Arial,sans-serif;fill:#123641}}.name{{font-weight:700;font-size:22px}}.value{{font-size:17px;font-weight:600}}</style>
<rect width="980" height="408" rx="15" fill="#f2f7f6"/>
<text x="38" y="44" style="font-size:27px;font-weight:700">Which company converted growth into gross profit?</text>
<text x="38" y="75">Q3 2026 versus Q3 2025  ·  US GAAP</text>
<rect x="225" y="101" width="17" height="11" rx="2" fill="#216382"/>
<text x="250" y="112">Revenue growth</text>
<rect x="422" y="101" width="17" height="11" rx="2" fill="#088365"/>
<text x="448" y="112">Gross profit growth</text>
<text x="816" y="112">Gross margin</text>
<path d="M38 124H942 M38 202H942 M38 280H942 M38 358H942" stroke="#c9dcd8"/>
{chr(10).join(bars)}
<text x="38" y="388">Source  ·  SEC CompanyFacts  /  Form 10-Q  /  Consolidated results  /  Retrieved 28 December 2026</text>
</svg>
"""


def dashboard(results, manifest, rows):
    with (ROOT / "data/context.csv").open(encoding="utf-8", newline="") as stream:
        notes = list(csv.DictReader(stream))
    require(len(notes) == 3 and {x["company"] for x in notes} == set(PEERS), "Missing management discussion")
    evidence = {}
    for company in PEERS:
        relevant = [r for r in rows if r["company"] == company]
        filings = []
        for f in results["filings"]:
            if f["company"] != company:
                continue
            end = max(date.fromisoformat(r["end"]) for r in relevant if r["accession"] == f["accession"])
            filings.append(dict(f, year=end.year, q=end.month//3))
        note = next(x for x in notes if x["company"] == company)
        require(any(f["year"] == 2026 and f["q"] == 3 and f["accession"] == note["accession"]
                    and note["url"].startswith(f["url"].rsplit("/", 1)[0] + "/") for f in filings),
                "Unexpected management discussion URL")
        evidence[company] = dict(
            cash=[b for b in results["bridge"] if b["metric"] == "operating_cash" and
                  b["company"] == company and b["yr"] == 2026],
            tags=[tag_for(company, k) for k in TAGS],
            filings=sorted(filings, key=lambda x: x["filed"], reverse=True), note=note)
    data = json.dumps(dict(rows=results["benchmarks"], evidence=evidence), default=str,
                      separators=(",", ":")).replace("<", "\\u003c")
    template = (ROOT / "template.html").read_text(encoding="utf-8")
    js = (ROOT / "dashboard.js").read_text(encoding="utf-8")
    return template.replace("__DATA__", data).replace("__LOGIC__", js).replace("__STAMP__", manifest["as_of"])


def publish(results, manifest, rows):
    for r in results["benchmarks"]:
        require(all(0 <= r[k] <= 40 for k in ("revenue_growth_pct", "gross_growth_pct")),
                "Review the chart scale before publication")
    q3 = [r for r in results["benchmarks"] if r["q"] == 3 and r["basis"] == "quarter"]
    (ROOT / "outputs").mkdir(exist_ok=True)
    (ROOT / "dashboard.html").write_text(dashboard(results, manifest, rows), encoding="utf-8")
    (ROOT / "outputs" / "growth.svg").write_text(preview(q3), encoding="utf-8")
