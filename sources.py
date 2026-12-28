"""Extract a small, reviewable release of SEC CompanyFacts. No network on import."""
import argparse
import csv
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import time
import urllib.request

ROOT = Path(__file__).resolve().parent
PEERS = {"Cloudflare": 1477333, "Datadog": 1561550, "DigitalOcean": 1582961}
TAGS = {
    "revenue": "RevenueFromContractWithCustomerExcludingAssessedTax",
    "cost": "CostOfRevenue",
    "gross_profit": "GrossProfit",
    "selling": "SellingAndMarketingExpense",
    "operating_income": "OperatingIncomeLoss",
    "operating_cash": "NetCashProvidedByUsedInOperatingActivities",
}
FIELDS = ["company", "cik", "metric", "tag", "unit", "start", "end", "usd", "filed",
          "form", "accession", "url"]
ENDS = ("03-31", "06-30", "09-30")
CLOSE = date(2026, 9, 30)
YEARS = (2025, 2026)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def api(company):
    return f"https://data.sec.gov/api/xbrl/companyfacts/CIK{PEERS[company]:010}.json"


def filing(company, accession):
    path = accession.replace("-", "")
    return f"https://www.sec.gov/Archives/edgar/data/{PEERS[company]}/{path}/{accession}-index.html"


def tag_for(company, metric):
    if company == "Datadog" and metric == "cost":
        return "CostOfGoodsAndServicesSold"
    return TAGS[metric]


def periods():
    for year in YEARS:
        for i, suffix in enumerate(ENDS):
            end = f"{year}-{suffix}"
            yield f"{year}-01-01", end
            if i:
                yield f"{year}-0{1 + 3*i}-01", end


def release(company, payload, retrieved):
    doc = json.loads(payload)
    require(doc["cik"] == PEERS[company], "Wrong SEC entity")
    facts = doc["facts"]["us-gaap"]
    wanted = set(periods())
    rows = []
    for metric in TAGS:
        tag = tag_for(company, metric)
        for x in facts[tag]["units"]["USD"]:
            if x["form"] not in ("10-Q", "10-Q/A", "10-K", "10-K/A"):
                continue
            if metric == "revenue" and date.fromisoformat(x["end"]) > CLOSE:
                raise ValueError("New reporting period available. Rebase the comparison before refresh.")
            if (x.get("start"), x["end"]) not in wanted:
                continue
            require(type(x["val"]) is int, "Unexpected USD precision")
            rows.append([company, doc["cik"], metric, tag, "USD", x["start"], x["end"], x["val"],
                         x["filed"], x["form"], x["accn"], filing(company, x["accn"])])
    return rows, {"entity": doc["entityName"], "url": api(company), "retrieved_utc": retrieved,
                  "source_sha256": hashlib.sha256(payload).hexdigest()}


def validate(rows, as_of):
    """Reject gaps, mixed periods, and unreviewed revisions before selecting a vintage."""
    require(0 <= (as_of - CLOSE).days <= 135, "Stale release or date before period end")
    by_key = {}
    versions = set()
    identities = {}
    filings = {}
    for r in rows:
        company, metric = r["company"], r["metric"]
        start, end, filed = (date.fromisoformat(r[k]) for k in ("start", "end", "filed"))
        require(company in PEERS and metric in TAGS and int(r["cik"]) == PEERS[company], "Unknown peer or metric")
        require(r["tag"] == tag_for(company, metric) and r["unit"] == "USD", "Unexpected tag or unit")
        require(end < filed <= as_of and r["form"] in ("10-Q", "10-Q/A", "10-K", "10-K/A"), "Invalid filing date or form")
        acc = r["accession"]
        require(re.fullmatch(r"\d{10}-\d{2}-\d{6}", acc) and r["url"] == filing(company, acc), "Invalid accession")
        identity = (company, r["filed"], r["form"], r["end"][5:])
        require(identities.setdefault(acc, identity) == identity, "Accession has inconsistent metadata")
        require(int(acc[11:13]) == filed.year % 100, "Accession year mismatch")
        if r["form"] == "10-Q":
            report = (company, filed.year, r["end"][5:])
            require(filings.setdefault(report, acc) == acc, "Multiple originals for a single quarter")
            require(date(filed.year, end.month, end.day) < filed, "Filing predates report")
        key = (company, metric, r["start"], r["end"])
        require((key, acc) not in versions, "Duplicate accession in a fact key")
        versions.add((key, acc))
        vintages = by_key.setdefault(key, {})
        usd = int(r["usd"])
        require(not vintages or usd in vintages.values(), "Conflicting comparative or amendment. Review before use.")
        vintages[acc] = usd
        require(metric != "revenue" or usd > 0, "Nonpositive revenue")
        if r["form"] == "10-Q":
            require(filed.year in YEARS and filed.year >= start.year, "Unexpected original filing")
    expected = {(c, m, s, e) for c in PEERS for m in TAGS for s, e in periods()
                if m != "operating_cash" or s.endswith("-01-01")}
    require(set(by_key) == expected, "Incomplete fiscal coverage or unexpected duration")
    # Every 2026 filing must carry the matched prior-year figures. Retain the 2025 originals too.
    original = {(r["company"], r["metric"], r["start"], r["end"], r["filed"][:4])
                for r in rows if r["form"] == "10-Q"}
    for key in expected:
        for y in {key[2][:4], str(CLOSE.year)}:
            require((*key, y) in original, "Missing original or comparative")
    for company in PEERS:
        latest = max(date.fromisoformat(r["filed"]) for r in rows if r["company"] == company)
        require((as_of - latest).days <= 100, "Stale issuer filing")


def save(folder, batches):
    rows, metadata = [], {}
    for company in PEERS:
        subset, metadata[company] = release(company, *batches[company])
        rows.extend(subset)
    capture = min(datetime.fromisoformat(item["retrieved_utc"]).date() for item in metadata.values())
    validate([dict(zip(FIELDS, map(str, row))) for row in rows], capture)
    folder.mkdir(exist_ok=False)
    with (folder / "facts.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(sorted(rows))
    metadata = {"period_end": CLOSE.isoformat(), "as_of": capture.isoformat(), "sources": metadata,
                "facts_sha256": hashlib.sha256((folder / "facts.csv").read_bytes()).hexdigest()}
    (folder / "manifest.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")


def fetch():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent", required=True, help="Organization and monitored contact email for SEC")
    parser.add_argument("--out", type=Path, default=ROOT / "candidate")
    args = parser.parse_args()
    require(not args.out.exists(), "Choose a new candidate directory")
    require(re.fullmatch(r".+ [^\s@]+@[^\s@]+\.[^\s@]+", args.agent), "Provide organization and contact email")
    batch = {}
    for company in PEERS:
        request = urllib.request.Request(api(company), headers={"User-Agent": args.agent})
        with urllib.request.urlopen(request, timeout=30) as response:
            batch[company] = (response.read(), datetime.now(timezone.utc).isoformat(timespec="seconds"))
        time.sleep(1)  # Serial requests only. A failed request, including a rate limit, ends this run.
    save(args.out, batch)


if __name__ == "__main__":
    fetch()
