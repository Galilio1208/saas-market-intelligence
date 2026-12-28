"""Independent controls for SEC vintages, economic intervals and the research decision."""
from copy import deepcopy
import csv
from datetime import date
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import duckdb

from analysis import compute, read_data, write_extracts
from render import dashboard, preview
from sources import PEERS, ROOT, filing, validate

MANIFEST, ROWS = read_data(ROOT / "data")
AS_OF = date.fromisoformat(MANIFEST["as_of"])


class ReleaseTests(unittest.TestCase):
    def test_deduplicate_comparatives_without_summing(self):
        keys = {(r["company"], r["metric"], r["start"], r["end"]) for r in ROWS}
        self.assertEqual((len(ROWS), len(keys)), (252, 168))
        self.assertEqual(len({r["accession"] for r in ROWS}), 18)
        self.assertEqual(len({r["accession"] for r in ROWS if r["filed"][:4] == "2026"}), 9)

    def test_stale_and_lookahead(self):
        for as_of in (date(2027, 2, 18), date(2026, 11, 4)):
            with self.assertRaises(ValueError):
                validate(ROWS, as_of)
        with self.assertRaisesRegex(ValueError, "predates retrieval"):
            read_data(ROOT / "data", date(2026, 12, 27))

    def test_original_missing_but_comparative_present(self):
        with self.assertRaisesRegex(ValueError, "Missing original"):
            validate(ROWS[1:], AS_OF)

    def test_wrong_period_tag_units_and_duplicate(self):
        for field, value in [("start", "2024-12-31"), ("unit", "USDm"), ("tag", "GrossProfit"),
                             ("url", "https://example.org"), ("cik", "1234")]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate([{**ROWS[0], field: value}, *ROWS[1:]], AS_OF)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            validate(ROWS + ROWS[:1], AS_OF)

    def test_same_value_amendment_and_changed_amendment(self):
        amended = dict(ROWS[0], accession="0001477333-26-999999", form="10-Q/A", filed="2026-12-03")
        amended["url"] = filing(amended["company"], amended["accession"])
        validate(ROWS + [amended], AS_OF)
        amended["usd"] = "1"
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            validate(ROWS + [amended], AS_OF)

    def test_checksum_gate(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "manifest.json").write_bytes((ROOT / "data/manifest.json").read_bytes())
            (folder / "facts.csv").write_bytes((ROOT / "data/facts.csv").read_bytes()+b"\n")
            with self.assertRaisesRegex(ValueError, "checksum"):
                read_data(folder)


class EconomicsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with duckdb.connect() as db:
            cls.tables = compute(db, ROWS)
        cls.rows = cls.tables["benchmarks"]

    def test_missing_or_altered_quarter_blocks_publication(self):
        for change in ("drop", "corrupt"):
            altered = deepcopy(ROWS)
            row = next(x for x in altered if x["start"] == "2026-07-01" and x["metric"] == "revenue")
            if change == "drop":
                altered.remove(row)
            else:
                row["usd"] = str(int(row["usd"]) + 1)
            with duckdb.connect() as db, self.assertRaisesRegex(ValueError, "quarter mismatch"):
                compute(db, altered)

    def test_cost_and_profit_identity_survives_independent_check(self):
        altered = deepcopy(ROWS)
        # Move Q3 and its YTD by the same amount. The two periods still agree.
        for x in altered:
            if x["end"] == "2026-09-30" and x["metric"] == "cost":
                x["usd"] = str(int(x["usd"])+1)
        with duckdb.connect() as db, self.assertRaisesRegex(ValueError, "unmatched gross profit"):
            compute(db, altered)

    def test_rebuild_from_originals_alone(self):
        original = {(x["company"], x["metric"], x["start"], x["end"]): int(x["usd"])
                    for x in ROWS if x["filed"][:4] == x["start"][:4]}
        for r in self.rows:
            c, q = r["company"], r["q"]
            for year, prefix in [(2025, "prior_"), (2026, "")]:
                end = str(year) + ("-03-31", "-06-30", "-09-30")[q-1]
                jan = f"{year}-01-01"
                start = jan if r["basis"] == "ytd" else f"{year}-0{3*q-2}-01"
                for metric in ("gross_profit", "revenue"):
                    self.assertEqual(r[prefix + metric + "_usd"], original[c,metric,start,end])
                cash = original[c,"operating_cash",jan,end]
                if start != jan:
                    prev = str(year)+("-03-31", "-06-30")[q-2]
                    cash -= original[c,"operating_cash",jan,prev]
                self.assertEqual(r[prefix+"operating_cash_usd"], cash)
            sales = r["revenue_usd"]
            gp = r["gross_profit_usd"]
            old_sales, old_gp = r["prior_revenue_usd"], r["prior_gross_profit_usd"]
            self.assertEqual(r["scale_effect_usd"]+r["margin_effect_usd"], gp-old_gp)
            self.assertLessEqual(abs(r["margin_effect_usd"]-(gp-sales*old_gp/old_sales)), .5)
            self.assertAlmostEqual(r["cash_margin_pct"], 100*r["operating_cash_usd"]/sales, 6)

    def test_cash_bridge_and_actual_accessions(self):
        row = next(x for x in self.tables["bridge"] if x["company"] == "Cloudflare" and
                   x["yr"] == 2026 and x["q"] == 3 and x["metric"] == "operating_cash")
        self.assertIsNone(row["direct_usd"])
        self.assertEqual(row["quarter_usd"], 491259000-275894000)
        self.assertEqual(row["accession"], "0001477333-26-000061")
        self.assertEqual(row["previous_accession"], "0001477333-26-000054")

    def test_every_scenario_with_rational_arithmetic(self):
        for case in self.tables["scenarios"]:
            candidates = [r for r in self.rows if r["basis"] == case["basis"] and r["q"] == case["q"]]
            self.assertEqual({r["company"] for r in candidates}, set(PEERS))
            metric = "revenue_usd" if case["priority"] == "revenue" else "gross_profit_usd"
            ratios = {r["company"]: Fraction(r[metric], r["prior_"+metric]) for r in candidates
                      if Fraction(r["gross_profit_usd"], r["revenue_usd"])*100 >= case["gross_floor_pct"]
                      and Fraction(r["operating_cash_usd"], r["revenue_usd"])*100 >= case["cash_floor_pct"]
                      and (not case["profitable"] or r["operating_income_usd"] >= 0)}
            winners = [name for name in ratios if ratios[name] == max(ratios.values())]
            self.assertEqual((case["first_review"], case["eligible"]),
                             (" + ".join(sorted(winners)) or "Hold", len(ratios)))

    def test_decision_boundaries(self):
        decisions = {(x["gross_floor_pct"], x["cash_floor_pct"], x["profitable"], x["priority"]): x["first_review"]
                     for x in self.tables["scenarios"] if x["q"] == 3 and x["basis"] == "quarter"}
        self.assertEqual(decisions[65,20,False,"revenue"], "Cloudflare")
        self.assertEqual(decisions[75,20,False,"revenue"], "Datadog")
        self.assertEqual(decisions[50,20,False,"revenue"], "DigitalOcean")
        self.assertEqual(decisions[65,20,True,"revenue"], "Datadog")
        self.assertEqual(decisions[65,20,False,"gross"], "Datadog")
        self.assertEqual(decisions[65,30,False,"revenue"], "Hold")

    def test_checked_in_release_is_exact(self):
        with TemporaryDirectory() as d:
            write_extracts(self.tables, Path(d))
            for f in Path(d).iterdir():
                self.assertEqual(f.read_bytes(), (ROOT/"outputs"/f.name).read_bytes())
        q3 = [r for r in self.rows if r["basis"] == "quarter" and r["q"] == 3]
        self.assertEqual(preview(q3), (ROOT / "outputs/growth.svg").read_text(encoding="utf-8"))
        self.assertEqual(dashboard(self.tables, MANIFEST, ROWS), (ROOT / "dashboard.html").read_text(encoding="utf-8"))
