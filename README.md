# Which cloud platform should we study first?

[Interactive case study](https://galilio1208.github.io/Galilio1208/cases/market-intelligence.html) · [Watch the walkthrough](https://galilio1208.github.io/Galilio1208/cases/market-intelligence.html#film) · [Download dashboard](https://github.com/Galilio1208/saas-market-intelligence/raw/refs/heads/main/dashboard.html) · [Implementation and acceptance](IMPLEMENTATION.md)

**Start with buyers who evaluated Cloudflare.** A cloud product team has time for one interview study. Among three companies, Cloudflare posted the fastest Q3 revenue growth while clearing the team’s illustrative 65% gross margin and 20% operating cash margin thresholds. **Datadog takes priority if the team cares more about gross profit growth** or requires nonnegative operating income.

![Revenue versus gross profit growth. DigitalOcean grew sales fastest, while Datadog grew gross profit fastest.](outputs/growth.svg)

## The evidence behind the choice

Calendar Q3 2026 relative to Q3 2025. Consolidated US GAAP results, USD millions. Each company links to its September 10-Q.

| Company | Revenue | Growth | Gross margin | Gross profit growth | Operating cash margin | Operating income |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Cloudflare](https://www.sec.gov/Archives/edgar/data/1477333/000147733326000061/cloud-20260930.htm) | 782.513 | 39.23% | 71.21% | 34.04% | 27.52% | −67.926 |
| [Datadog](https://www.sec.gov/Archives/edgar/data/1561550/000162828026070292/ddog-20260930.htm) | 1,197.090 | 35.16% | 80.19% | 35.35% | 24.22% | 74.706 |
| [DigitalOcean](https://www.sec.gov/Archives/edgar/data/1582961/000162828026069141/docn-20260930.htm) | 321.192 | 39.87% | 50.15% | 17.63% | 50.20% | 33.025 |

**Interview question.** Cloudflare reported 5,006 paying customers above $100,000 in annualized revenue, up from 4,009 a year earlier. Ask recent buyers what prompted them to add a second service. Compare buyers who expanded with those who selected a separate provider. The [six-interview plan](INTERVIEWS.md) includes a recruitment screen, neutral questions and a stop rule. No interviews have taken place.

**A useful counterexample.** DigitalOcean grew revenue by $91.558m. At its prior margin that would have added $54.597m of gross profit. A 9.48 percentage point margin decline offset $30.460m, leaving $24.137m. Management attributed the decline to data center costs incurred ahead of revenue. This explanation merits follow-up before excluding capacity-intensive businesses from future studies.

## Explore a different decision

Save [dashboard.html](dashboard.html) and open it in a browser. The dashboard works offline. Only the links to public sources and the repository require a connection.

- Raise minimum gross margin to **75%** and Datadog leads. Lower it to **50%** and DigitalOcean leads.
- Reset, then raise minimum operating cash margin to **30%**. No peer qualifies.
- Compare Q2 by quarter and year to date. Cloudflare’s cash margin moves from **16.89%** to **20.65%**, changing the choice.
- Select a company under **Trace the figures** to inspect its gross profit bridge, cash calculation and filings. Export CSV saves all three companies with the selected assumptions and decision.

## Reproduce the release

Use Python 3.12. The committed evidence supports an offline build after dependencies are installed.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python analysis.py
python -m unittest -v
```

For desktop and mobile browser checks, install [Playwright](requirements-ui.txt) and run the following commands. An existing Chrome or Chromium executable can be supplied through `CHROMIUM_PATH` instead of downloading Chromium.

```sh
python -m pip install -r requirements-ui.txt
python -m playwright install chromium
python smoke.py
```

[DuckDB SQL](sql/benchmark.sql) reconciles quarterly and cumulative facts, matches prior periods, decomposes gross profit changes and evaluates [432 policy combinations](outputs/scenarios.csv). [Automated checks](.github/workflows/analysis.yml) verify release consistency, negative cases, browser interactions and exports.

## Scope and sourcing

[SEC CompanyFacts](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) retrieved **28 December 2026 UTC**. This frozen study uses the first three calendar quarters of 2025 and 2026. Cloudflare, Datadog and DigitalOcean sell different services to cloud teams. Their consolidated figures cannot establish product demand, market share, customer acquisition costs or the cause of a buyer’s decision. Operating cash flow excludes investing activity and can vary with collections. This is a research allocation exercise and contains no securities recommendation.

[Source notes and freshness](data/README.md) · [252 XBRL observations](data/facts.csv) · [18 filings](outputs/filings.csv) · [Management commentary](data/context.csv) · [Quarter reconciliation](outputs/bridge.csv) · [Benchmarks](outputs/benchmarks.csv)

[Hiring research behind this study](https://galilio1208.github.io/Galilio1208/notes/market-research.html) · [Explore all 17 projects](https://galilio1208.github.io/Galilio1208/#library)
