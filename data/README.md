# Source register and calculation contract

[Source manifest](manifest.json) records the SEC endpoint, CIK in the URL, UTC retrieval time and SHA-256 digest of each CompanyFacts response. [facts.csv](facts.csv) retains the aggregate observations needed for this release. Full API responses are omitted. The manifest also records the checksum of the compact file, which the offline build verifies before use.

| SEC registrant | CIK | Source | Product lens |
| --- | ---: | --- | --- |
| Cloudflare, Inc. | 1477333 | [CompanyFacts](https://data.sec.gov/api/xbrl/companyfacts/CIK0001477333.json) | Network and security services |
| Datadog, Inc. | 1561550 | [CompanyFacts](https://data.sec.gov/api/xbrl/companyfacts/CIK0001561550.json) | Observability and security |
| DigitalOcean Holdings, Inc. | 1582961 | [CompanyFacts](https://data.sec.gov/api/xbrl/companyfacts/CIK0001582961.json) | Compute and developer infrastructure |

The peer set is purposive. All three report calendar quarters, use the same tax-exclusive revenue tag and disclose all six required concepts. They differ in scale, sales motions, service mix and infrastructure ownership. Shared technology buyers make them worth studying together. Treat competitive substitution as a question for customers.

## From XBRL to matching quarters

Each input row is one USD observation for a company, tag, start, end and accession. The [filing index](../outputs/filings.csv) identifies each 10-Q. [context.csv](context.csv) separately records manually reviewed Q3 management commentary, page references, direct document URLs and retrieval hashes. Its interview questions are research proposals. The manual notes do not feed the rankings.

| Measure | US GAAP tag |
| --- | --- |
| Revenue | RevenueFromContractWithCustomerExcludingAssessedTax |
| Cost | CostOfRevenue, except Datadog uses CostOfGoodsAndServicesSold |
| Gross profit | GrossProfit |
| Sales and marketing | SellingAndMarketingExpense |
| Operating income | OperatingIncomeLoss |
| Operating cash | NetCashProvidedByUsedInOperatingActivities |

1. Use explicit start and end dates. A 2026 filing can report both 2025 and 2026 values under the 2026 fiscal-year label.
2. For each issuer, require originals for both years and 2025 comparatives in 2026 filings. The 252 rows cover 168 distinct economic facts. All 84 repeated prior-year values agree. Select the latest filing date for matching facts, breaking ties by accession. Duplicate accession keys, missing intervals and conflicting amounts block the release.
3. For Q2 and Q3, subtract the preceding cumulative amount within the same calendar year. Q1 equals its cumulative amount. The [bridge](../outputs/bridge.csv) compares 90 income statement amounts with directly tagged quarters to the dollar. Operating cash has no separate Q2 or Q3 observation in these inputs. Its direct and residual columns stay empty in those 12 rows.
4. Compute year-over-year growth as the current amount divided by the same prior-year interval, less one. Gross, operating and operating cash margins divide each corresponding amount by same-period revenue. Sales and marketing expense is also shown as a share of revenue. A percentage point change subtracts the prior margin.
5. Multiply the revenue change by prior gross margin and round to the nearest dollar for the scale effect. Subtract this effect from actual gross profit change for the margin effect. Neither term identifies a causal driver.

For Cloudflare, [September](https://www.sec.gov/Archives/edgar/data/1477333/000147733326000061/0001477333-26-000061-index.html) operating cash of $491.259m less [June](https://www.sec.gov/Archives/edgar/data/1477333/000147733326000054/0001477333-26-000054-index.html) operating cash of $275.894m gives Q3 cash of $215.365m. Using nine months of cash against three months of revenue would inflate the margin from 27.52% to 62.78%.

## Freshness and optional review

The default build replays the archive **as captured on 2026-12-28**. To test whether it is eligible for a later decision, pass a date explicitly from the project root.

```sh
python analysis.py --check data --as-of 2026-12-28
```

The proposed review policy rejects a decision before capture, more than 135 days after quarter end or more than 100 days after any issuer’s latest filing. These are internal planning limits. A permitted age does not establish that later filings are absent. Before a new decision, check the SEC for new periods or amendments.

For a same-period refresh, set `SEC_USER_AGENT` to your organization name followed by a monitored contact email. The [optional fetcher](../sources.py) requests each issuer once, waits one second between requests, stops on an HTTP error and writes only to a new directory. Follow [SEC fair access guidance](https://www.sec.gov/about/developer-resources).

```sh
python sources.py --agent "$SEC_USER_AGENT" --out candidate
python analysis.py --check candidate
```

Review the candidate against the archived rows. A newer reporting period stops extraction for a deliberate update to the comparison windows. For conflicting amendments or revised comparative values, identify the affected intervals, read the amended filing, record the resolution and recheck downstream totals before publishing. The machine cannot identify every untagged revision. Update management commentary and the decision memo separately. Neither command replaces the frozen evidence.
