const $ = id => document.getElementById(id);
const pct = x => x.toFixed(2) + '%';
const usd = x => (x < 0 ? '−' : '') + '$' + (Math.abs(x)/1e6).toLocaleString('en-US', {minimumFractionDigits:3, maximumFractionDigits:3});
const signed = x => (x > 0 ? '+' : '−') + Math.abs(x).toFixed(2);
let selected = 'Cloudflare';

function decide(rows, gross, cash, profitable, priority) {
  const ranked = rows.map(r => {
    const misses = [];
    if (100*r.gross_profit_usd < gross*r.revenue_usd) misses.push('gross');
    if (100*r.operating_cash_usd < cash*r.revenue_usd) misses.push('cash');
    if (profitable && r.operating_income_usd < 0) misses.push('loss');
    const ratio = priority === 'revenue' ? r.revenue_usd/r.prior_revenue_usd : r.gross_profit_usd/r.prior_gross_profit_usd;
    return {...r, misses, ratio};
  }).sort((a,b) => b.ratio - a.ratio);
  const eligible = ranked.filter(r => !r.misses.length);
  const leaders = eligible.filter(r => r.ratio === eligible[0].ratio);
  return {ranked, eligible, leaders};
}

function selection() {
  const q = Number($('quarter').value), basis = $('basis').value;
  const gross = Number($('gross').value), cash = Number($('cash').value);
  const priority = $('priority').value, profitable = $('profitable').checked;
  const rows = dataset.rows.filter(r => r.q === q && r.basis === basis);
  return {q, basis, gross, cash, priority, profitable, ...decide(rows,gross,cash,profitable,priority)};
}

function growth(r, key) {
  return 100*((key === 'revenue' ? r.revenue_usd/r.prior_revenue_usd : r.gross_profit_usd/r.prior_gross_profit_usd) - 1);
}

function trace() {
  const {q, basis, ranked} = selection();
  const r = ranked.find(x => x.company === selected);
  const facts = dataset.evidence[selected];
  const anchor = facts.cash.find(x => x.q === q);
  const difference = basis === 'quarter' && q > 1;
  const calc = difference ? `${usd(anchor.ytd_usd)}m − ${usd(anchor.previous_ytd_usd)}m = ${usd(r.operating_cash_usd)}m` : usd(r.operating_cash_usd)+'m';
  const periods = difference ? [q,q-1] : [q];
  const links = facts.filings.filter(x => periods.includes(x.q));
  $('tabs').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b.textContent===selected));
  $('audit').innerHTML = `<div><div class="cap">${selected} · Gross profit</div>
    <h3>${usd(r.prior_gross_profit_usd)}m → ${usd(r.gross_profit_usd)}m</h3>
    <p>At last year’s gross margin, higher revenue adds <b>${usd(r.scale_effect_usd)}m</b>. The margin change of ${signed(r.gross_change_pp)} points contributes <b>${usd(r.margin_effect_usd)}m</b>.</p>
    <p>Revenue moved from ${usd(r.prior_revenue_usd)}m to ${usd(r.revenue_usd)}m. Current cost of revenue was ${usd(r.cost_usd)}m.</p>
    <p class="muted">The two effects explain the arithmetic. The filings alone cannot isolate price, mix or volume.</p></div>
    <div><div class="cap">Operating cash flow · ${difference?'Quarter from cumulative figures':'Reported year to date'}</div>
    <h3>${calc}</h3>
    <p>${difference?'Subtract the previous cumulative total from the current one.':'Use the cumulative figure from the selected 10-Q.'} Divide by ${usd(r.revenue_usd)}m revenue for a <b>${pct(r.cash_margin_pct)} cash margin</b>.</p>
    <p>Operating income was ${usd(r.operating_income_usd)}m. Sales and marketing expense was ${usd(r.selling_usd)}m.</p>
    <p class="muted">Ask buyers about ${facts.note.question}.</p></div>`;
  const discussion = $('discussion');
  discussion.hidden = q !== 3 || basis !== 'quarter';
  if (!discussion.hidden) {
    discussion.innerHTML = `<b>Management’s explanation · Q3 2026</b> ${facts.note.management_note} <a target="_blank" rel="noopener" href="${facts.note.url}">10-Q, p. ${facts.note.pages}</a>`;
  }
  $('citations').innerHTML = `<p>${selected} · SEC filing index links open online. The figures used here are included in this file. The 2026 filings carry the 2025 comparisons, which agree with the original filings.</p>
    <div class="sources">${links.map(x=>`<a target="_blank" rel="noopener" href="${x.url}">Q${x.q} ${x.year} · ${x.form} · ${x.filed} · ${x.accession}</a>`).join('')}</div>
    <p class="muted">US GAAP tags · ${facts.tags.join(' · ')}</p>
    <p class="muted">USD in the source files. Revenue excludes assessed tax. The five income statement measures tie to the changes in cumulative values. Operating cash flow precedes capital expenditure.</p>`;
}

function paint() {
  const {q, basis, gross, cash, priority, profitable, ranked, eligible, leaders} = selection();
  const top = leaders[0];
  const metric = priority === 'revenue' ? 'revenue' : 'gross profit';
  $('gm').textContent = gross+'%';
  $('cm').textContent = cash+'%';
  $('periodLabel').textContent = `Q${q} 2026 · ${basis==='ytd'?'Year to date':'Quarter only'} · ${eligible.length} of 3 eligible`;
  $('signal').classList.toggle('empty',!top);
  $('winner').textContent = top ? 'Study '+leaders.map(r=>r.company).join(' and ')+' first' : 'Hold the interview round';
  $('rationale').textContent = top ? `${pct(growth(top,priority))} ${metric} growth with ${pct(top.gross_margin_pct)} gross margin and ${pct(top.cash_margin_pct)} operating cash margin.` :
    'No company meets all the criteria. Review the assumptions before committing research time.';
  $('summary').textContent = top && top.operating_income_usd < 0 ?
    `${top.company} reported a ${usd(-top.operating_income_usd)}m operating loss. Test the income requirement before choosing a peer.` :
    'The screen ranks consolidated companies. Confirm buyer overlap before recruiting.';
  const reason = r => r.misses.length > 1 ? r.misses.length + ' criteria missed' :
    ({gross:'Low gross margin',cash:'Low cash margin',loss:'Operating loss'})[r.misses[0]];
  $('bars').innerHTML = ranked.map(r => {
    const rev = growth(r,'revenue'), gp = growth(r,'gross');
    const status = leaders.includes(r) ? '<b>First review</b>' : !r.misses.length ? 'Eligible' :
      '<span class="fail">'+reason(r)+'</span>';
    return `<div class="pair"><div class="company">${r.company}<small>${usd(r.revenue_usd)}m</small></div>
      <div class="plot" aria-hidden="true"><div class="fill" style="width:${rev*2.5}%"></div><div class="fill gp" style="width:${gp*2.5}%"></div></div>
      <div class="values"><span aria-label="Revenue growth ${pct(rev)}">${pct(rev)}</span><span aria-label="Gross profit growth ${pct(gp)}">${pct(gp)}</span></div>
      <div class="flag">${status}</div></div>`;
  }).join('');
  $('metrics').innerHTML = ranked.map(r => `<tr><td>${r.company}</td>
    <td data-label="Revenue">${usd(r.revenue_usd)}</td>
    <td data-label="Gross margin">${pct(r.gross_margin_pct)}</td>
    <td data-label="Change">${signed(r.gross_change_pp)} pp</td>
    <td data-label="Operating cash flow">${usd(r.operating_cash_usd)}</td>
    <td data-label="Cash margin">${pct(r.cash_margin_pct)}</td>
    <td data-label="Operating margin">${pct(r.operating_margin_pct)}</td>
    <td data-label="Sales and marketing">${pct(r.sales_marketing_pct)}</td></tr>`).join('');
  selected = (top || ranked[0]).company;
  trace();
}

function download() {
  const {gross,cash,priority,profitable,ranked,leaders} = selection();
  const rows = ranked.map(r => {
    const {misses,ratio,...amounts} = r;
    return {...amounts,gross_floor_pct:gross,cash_floor_pct:cash,require_nonnegative_income:profitable,
      priority,eligible:!misses.length,missed:misses.join(' '),first_review:leaders.includes(r),
      accession:dataset.evidence[r.company].cash.find(x=>x.q===r.q).accession};
  });
  const text = [Object.keys(rows[0]),...rows.map(r=>Object.values(r))].map(line=>line.join(',')).join('\r\n')+'\r\n';
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([text],{type:'text/csv;charset=utf-8'}));
  a.download='cloud-research-Q'+rows[0].q+'-2026-'+rows[0].basis+'.csv';
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}

Object.keys(dataset.evidence).forEach(name=>{
  const b = document.createElement('button');
  b.textContent=name;
  b.addEventListener('click',()=>{selected=name;trace()});
  $('tabs').append(b);
});
['quarter','basis','gross','cash','profitable','priority'].forEach(id=> $(id).addEventListener('input',paint));
$('reset').addEventListener('click',()=>{
  $('quarter').value='3'; $('basis').value='quarter'; $('priority').value='revenue';
  $('gross').value='65'; $('cash').value='20'; $('profitable').checked=false; paint();
});
$('export').addEventListener('click',download);
paint();
