# Commissioning one cloud buyer study

[Interactive case](https://galilio1208.github.io/Galilio1208/cases/market-intelligence.html) · [Walkthrough](https://galilio1208.github.io/Galilio1208/cases/market-intelligence.html#film) · [Research protocol](INTERVIEWS.md) · [Source and calculation contract](data/README.md)

## Executive brief

**Proposed owner**

The product marketing director decides which group of buyers to interview before designing an expansion offer. The team can run one small qualitative study.

**Recommendation**

Recruit six buyers who recently evaluated adding another Cloudflare service. Include three who expanded and three who chose a separate provider. The proposed ceiling is **$1,980**, comprising six $150 incentives and twelve staff hours at $90. The budget assumes direct recruitment and excludes external recruiting fees. No funds have been committed.

**Why this group**

Cloudflare’s Q3 revenue rose 39.23% and its operating cash margin reached 27.52%. Its 10-Q reports a rise in paying customers above $100,000 of annualized revenue. A useful question is whether buyers expanded because shared administration reduced work or because the commercial terms were attractive. Both explanations remain hypotheses.

**What could reverse the choice**

The proposal assumes the team wants to investigate revenue expansion at companies with at least 65 cents of gross profit and 20 cents of operating cash per dollar of revenue. These are hypothetical reference points for a software business. Finance should agree to the objective and thresholds before the next run. Cloudflare recorded a $67.926m operating loss. If the goal is to learn from growth with positive operating income, select Datadog. Its gross profit grew 35.35% and operating income reached $74.706m.

## Business requirements

| ID | Requirement | Acceptance condition | Decision owner |
| --- | --- | --- | --- |
| R1 | Compare matching reporting periods | Require the same three peers, exact dates, ex-tax revenue, USD and both annual vintages | Financial controller |
| R2 | Reconstruct quarterly results | Tie every income statement quarter to the cumulative difference and identify the source of each cash amount | Analytics lead |
| R3 | Choose a study with transparent criteria | Apply inclusive thresholds before ranking. Label ties and support a hold decision when nobody qualifies | Product marketing director |
| R4 | Keep the evidence inspectable | Trace each company to the filing, explain the gross profit change and export selected assumptions with results | Research analyst |
| R5 | Control release quality | Block inconsistent vintages, unsupported periods and stale decision requests. Reproduce the archived study without SEC access | Data steward |
| R6 | Protect interview participants | Confirm consent, eligibility and incentive limits before collecting qualitative evidence | Research lead |

## Data architecture

```mermaid
flowchart LR
    A["SEC CompanyFacts by CIK"] --> B["Python extraction and date checks"]
    B --> C["252 USD observations and manifest"]
    C --> D["DuckDB selects 168 economic facts"]
    D --> E["108 quarterly calculations"]
    E --> F["18 matched comparisons"]
    F --> G["432 policy combinations"]
    F --> H["SVG and offline dashboard"]
    I["Reviewed 10-Q management discussion"] --> H
    G --> J["Browser parity checks"]
    H --> J
    J --> K["Release review"]
```

[Source controls](sources.py) check observation identity before [SQL](sql/benchmark.sql) chooses the most recent matching filing. The 18 comparisons cover three companies, three quarter ends and two windows. Q1 appears twice because its quarterly and cumulative windows coincide. These are alternative views of the same companies. Adding them would double-count results.

## Decision process

```mermaid
flowchart TD
    A["Agree objective and thresholds"] --> B{"Evidence current and reconciled?"}
    B -->|No| C["Hold and review filings"]
    C --> B
    B -->|Yes| D{"Any companies meet all criteria?"}
    D -->|No| E["Return to sponsor without recruiting"]
    D -->|Yes| F["Rank by chosen growth measure"]
    F --> G{"Buyer overlap and budget confirmed?"}
    G -->|No| E
    G -->|Yes| H["Approve one interview cohort"]
    H --> I["Code triggers and contradictory evidence"]
    I --> J{"Evidence supports a concept test?"}
    J -->|Yes| K["Design a controlled message test"]
    J -->|No| L["Document uncertainty and stop"]
```

A tie returns every co-leader. Research then checks recruiter access and buyer relevance with the sponsor. The 432 scenarios combine six period views, six gross margin floors, three cash floors, two income rules and two growth objectives. They measure sensitivity to choices. Their frequency has no probabilistic interpretation.

## Acceptance evidence

The local release passed 13 Python tests. All 90 directly reported income statement quarters reconciled to the dollar. The automated browser run matched all 432 SQL decisions at both 1,440 and 390 pixels with network requests blocked. [Unit tests](test_analysis.py) and [browser checks](smoke.py) are included. The hosted workflow runs on publication or review.

| Requirement | User acceptance test | Expected result |
| --- | --- | --- |
| R1 and R5 | Inject a conflicting amendment or request 18 February 2027 for this snapshot | Reject the run |
| R2 | Read Cloudflare Q3 cash and follow its two accessions | $491.259m less $275.894m equals $215.365m |
| R2 | Alter direct and cumulative costs by one dollar together | Independent gross profit identity fails |
| R3 | Starting at 65% gross and 20% cash, vary only the gross floor | Cloudflare at 65%, Datadog at 75%, DigitalOcean at 50% |
| R3 | Keep 65% gross and raise cash to 30% | No qualifying company |
| R4 | Switch to Q2 year to date, review DigitalOcean and export | Two filing links in the source list. Export contains three rows with Cloudflare first |
| R6 | Pilot the recruitment screen on a respondent without purchase involvement | Exclude from the study. This is a proposed human review |

## Rollout and boundaries

1. **Before recruitment.** Finance verifies the reporting period and signs the thresholds. Marketing confirms which buyer roles overlap with the product. Research confirms consent language and incentive policy.
2. **During the study.** Recruit balanced outcomes, review the first two interview notes for leading prompts and stop if participants cannot discuss the decision without divulging confidential data.
3. **After six interviews.** Review the themes, counterexamples and evidence quality using the [protocol](INTERVIEWS.md). Seek separate approval for a concept test. Keep pricing and launch decisions out of scope.
4. **At the next common filing.** Revisit the issuer list and accounting tags. Extend the period model, reconcile prior-year revisions, recheck management notes and rerun acceptance tests. A Q4 extension must derive standalone results from full-year less nine-month totals.

The study cannot isolate one product line, identify how many customers would buy an offer or distinguish expansion from acquisition using sales growth alone. Financial statements also reflect different capitalization policies, workloads and collections. Selected firms supply research leads. Buyers must supply evidence for the decision.
