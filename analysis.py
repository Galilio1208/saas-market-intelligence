"""Rebuild and check the frozen market review, offline by default."""
import argparse
import csv
from datetime import date, datetime
import hashlib
import json
from pathlib import Path

import duckdb

from sources import ROOT, CLOSE, PEERS, FIELDS, api, require, validate


def read_data(folder, as_of=None):
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    facts = folder / "facts.csv"
    require(hashlib.sha256(facts.read_bytes()).hexdigest() == manifest["facts_sha256"], "Fact checksum mismatch")
    require(manifest["period_end"] == CLOSE.isoformat(), "Unexpected close date")
    capture = date.fromisoformat(manifest["as_of"])
    for company in PEERS:
        meta = manifest["sources"][company]
        require(meta["url"] == api(company), "Unexpected source")
        require(datetime.fromisoformat(meta["retrieved_utc"]).date() == capture, "Mixed capture dates")
    with facts.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        require(reader.fieldnames == FIELDS, "Unexpected fields")
        rows = list(reader)
    validate(rows, capture)
    if as_of:
        require(as_of >= capture, "Decision predates retrieval")
        validate(rows, as_of)
    return manifest, rows


def compute(db, rows):
    db.execute("""create table raw (company varchar, cik bigint, metric varchar, tag varchar, unit varchar,
                start_date date, end_date date, usd bigint, filed date, form varchar, accession varchar, url varchar)""")
    db.executemany("insert into raw values (?,?,?,?,?,?,?,?,?,?,?,?)",
                   [[r[k] for k in FIELDS] for r in rows])
    db.execute((ROOT / "sql/benchmark.sql").read_text(encoding="utf-8"))
    for name, check in {
        "quarter count": "select count(*) = 108 from bridge",
        "direct quarter mismatch": """select count(*) = 90 and count(direct_usd) = 90
                                      and max(abs(residual_usd)) = 0 from bridge where metric <> 'operating_cash'""",
        "unmatched gross profit": """select count(*) = 36 and count(*) filter(where revenue_usd > 0
                                      and gross_profit_usd > 0 and revenue_usd - cost_usd = gross_profit_usd) = 36
                                      from periods""",
        "unexpected cash contexts": """select count(*) = 18 and count(quarter_usd) = 18 and count(direct_usd) = 6
                                        from bridge where metric = 'operating_cash'""",
        "lost comparison": "select count(*) = 18 from benchmarks",
        "lost scenario": "select count(*) = 432 from scenarios",
    }.items():
        require(db.execute(check).fetchone()[0], name)
    results = {}
    for name, query in {
        "benchmarks": "select * from benchmarks order by q, basis, company",
        "bridge": "select * from bridge order by company, yr, q, metric",
        "scenarios": "select * from scenarios order by 1, 2, 3, 4, 5, 6",
        "filings": """select company, accession, filed, form, url, count(*) as observations
                      from raw group by all order by company, filed, accession""",
    }.items():
        cursor = db.execute(query)
        headers = [f[0] for f in cursor.description]
        results[name] = [dict(zip(headers, values)) for values in cursor.fetchall()]
    return results


def write_extracts(results, output):
    output.mkdir(exist_ok=True)
    for name, rows in results.items():
        with (output / (name + ".csv")).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path, help="Validate a candidate folder without writing any outputs")
    parser.add_argument("--as-of", type=date.fromisoformat, help="Require suitability on this date (YYYY-MM-DD)")
    args = parser.parse_args()
    manifest, rows = read_data(args.check or ROOT / "data", args.as_of)
    with duckdb.connect() as db:
        results = compute(db, rows)
    print(f"{len(rows)} observations, {len(results['filings'])} filings, 90 direct quarter checks and 432 scenarios passed.")
    if not args.check:
        from render import publish
        publish(results, manifest, rows)
        write_extracts(results, ROOT / "outputs")


if __name__ == "__main__":
    main()
