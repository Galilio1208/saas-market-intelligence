-- Group by economic interval. Fiscal-year labels on comparative rows describe the filing.
create view current_facts as
select * from raw
qualify row_number() over (
    partition by company, metric, start_date, end_date
    order by filed desc, accession desc
) = 1;

-- Q1 is both quarter and YTD. Subtract the previous cumulative amount within each year.
create view bridge as
with cumulative as (
    select company, metric, year(end_date) as yr, quarter(end_date) as q,
           usd as ytd_usd,
           lag(usd, 1, 0) over w as previous_ytd_usd,
           accession, lag(accession) over w as previous_accession
    from current_facts where month(start_date) = 1
    window w as (partition by company, metric, year(end_date) order by end_date)
), direct as (
    select company, metric, year(end_date) as yr, quarter(end_date) as q, usd as direct_usd
    from current_facts where quarter(start_date) = quarter(end_date)
)
select c.*, ytd_usd - previous_ytd_usd as quarter_usd, d.direct_usd,
       ytd_usd - previous_ytd_usd - d.direct_usd as residual_usd
from cumulative c left join direct d using(company, metric, yr, q);

create view periods as
with amounts as (
    select company, yr, q, metric, 'quarter' as basis, quarter_usd as usd from bridge
    union all
    select company, yr, q, metric, 'ytd', ytd_usd from bridge
)
select company, yr, q, basis,
       max(usd) filter(where metric = 'revenue') as revenue_usd,
       max(usd) filter(where metric = 'cost') as cost_usd,
       max(usd) filter(where metric = 'gross_profit') as gross_profit_usd,
       max(usd) filter(where metric = 'selling') as selling_usd,
       max(usd) filter(where metric = 'operating_income') as operating_income_usd,
       max(usd) filter(where metric = 'operating_cash') as operating_cash_usd
from amounts group by company, yr, q, basis;

-- Hold prior-year gross margin constant to separate scale and margin effects.
create view benchmarks as
with aligned as (
    select p.*, b.revenue_usd as prior_revenue_usd, b.gross_profit_usd as prior_gross_profit_usd,
           b.operating_cash_usd as prior_operating_cash_usd,
           cast(round((p.revenue_usd - b.revenue_usd) * b.gross_profit_usd::hugeint / b.revenue_usd) as bigint)
               as scale_effect_usd
    from periods p join periods b using(company, q, basis)
    where p.yr = b.yr + 1
)
select *,
       gross_profit_usd - prior_gross_profit_usd - scale_effect_usd as margin_effect_usd,
       round(100.0 * (revenue_usd / prior_revenue_usd - 1), 8) as revenue_growth_pct,
       round(100.0 * (gross_profit_usd / prior_gross_profit_usd - 1), 8) as gross_growth_pct,
       round(100.0 * gross_profit_usd / revenue_usd, 8) as gross_margin_pct,
       round(100.0 * (gross_profit_usd / revenue_usd - prior_gross_profit_usd / prior_revenue_usd), 8)
           as gross_change_pp,
       round(100.0 * selling_usd / revenue_usd, 8) as sales_marketing_pct,
       round(100.0 * operating_income_usd / revenue_usd, 8) as operating_margin_pct,
       round(100.0 * operating_cash_usd / revenue_usd, 8) as cash_margin_pct
from aligned;

-- Percentages shown in charts are rounded. Eligibility and ranking use the underlying amounts.
create view scenarios as
with grid as (
    select distinct q, basis, gm, cash, profitable, priority
    from benchmarks
    cross join (values (50), (65), (70), (75), (80), (85)) g(gm)
    cross join (values (15), (20), (30)) c(cash)
    cross join (values (true), (false)) p(profitable)
    cross join (values ('revenue'), ('gross')) m(priority)
), ranked as (
    select g.*, b.company,
           dense_rank() over (partition by g.q, g.basis, gm, cash, profitable, priority
                            order by case when priority='revenue' then revenue_usd / prior_revenue_usd
                                          else gross_profit_usd / prior_gross_profit_usd end desc) as placement
    from grid g left join benchmarks b
      on g.q=b.q and g.basis=b.basis
     and 100*gross_profit_usd >= gm*revenue_usd
     and 100*operating_cash_usd >= cash*revenue_usd
     and (not profitable or operating_income_usd >= 0)
)
select q, basis, gm as gross_floor_pct, cash as cash_floor_pct, profitable, priority,
       count(company) as eligible,
       coalesce(string_agg(company, ' + ' order by company) filter(where placement=1), 'Hold') as first_review
from ranked group by q, basis, gm, cash, profitable, priority;
