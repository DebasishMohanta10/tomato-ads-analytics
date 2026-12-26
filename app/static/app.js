/* Zero-dependency interactive dashboard JS + crisp SVG chart renderers */

const fmtINR = (v) => "₹" + Number(v || 0).toLocaleString("en-IN", { maximumFractionDigits: 0 });
const fmtINRm = (v) => {
  const n = Number(v || 0);
  if (Math.abs(n) >= 1e7) return `₹${(n / 1e7).toFixed(2)} Cr`;
  if (Math.abs(n) >= 1e5) return `₹${(n / 1e5).toFixed(2)} L`;
  return fmtINR(n);
};
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

// ---------- Tab Switching ----------
document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById("tab-" + btn.dataset.tab).classList.add("active");
  });
});

// ---------- Reusable SVG Charts ----------
function renderBarSVG(el, items, opts = {}) {
  const W = 560, H = 250, padL = 56, padR = 16, padT = 20, padB = 58;
  const vals = items.map((d) => d.value);
  const lows = items.map((d) => (d.lo != null ? d.lo : d.value));
  const highs = items.map((d) => (d.hi != null ? d.hi : d.value));
  const maxY = Math.max(opts.minMaxY || 0, ...vals, ...highs, 0.001) * 1.12;
  const minY = Math.min(0, ...vals, ...lows) * 1.12;
  const rangeY = maxY - minY || 1;
  const yOf = (v) => padT + ((maxY - v) / rangeY) * (H - padT - padB);
  const zeroY = yOf(0);
  const bw = (W - padL - padR) / Math.max(1, items.length);

  let s = `<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg">`;
  // Grid lines
  for (let i = 0; i <= 4; i++) {
    const gv = minY + (rangeY * i) / 4;
    const gy = yOf(gv);
    s += `<line x1="${padL}" y1="${gy}" x2="${W - padR}" y2="${gy}" stroke="#263557" stroke-dasharray="3 3"/>`;
    s += `<text x="${padL - 6}" y="${gy + 4}" fill="#94a3b8" font-size="10" text-anchor="end">${opts.yFmt ? opts.yFmt(gv) : gv.toFixed(1)}</text>`;
  }
  if (opts.refLine != null) {
    const ry = yOf(opts.refLine);
    s += `<line x1="${padL}" y1="${ry}" x2="${W - padR}" y2="${ry}" stroke="#f59e0b" stroke-width="1.5" stroke-dasharray="5 4"/>`;
    s += `<text x="${W - padR}" y="${ry - 4}" fill="#fbbf24" font-size="10" text-anchor="end">${esc(opts.refLabel || opts.refLine)}</text>`;
  }
  items.forEach((d, i) => {
    const cx = padL + i * bw + bw / 2;
    const rw = Math.max(10, bw * 0.62);
    const top = Math.min(yOf(d.value), zeroY);
    const h = Math.max(1, Math.abs(yOf(d.value) - zeroY));
    const fill = d.color || "#38bdf8";
    s += `<rect x="${cx - rw / 2}" y="${top}" width="${rw}" height="${h}" rx="3" fill="${fill}" opacity="0.9"><title>${esc(d.label)}: ${esc(opts.yFmt ? opts.yFmt(d.value) : d.value)}</title></rect>`;
    if (d.lo != null && d.hi != null) {
      const y1 = yOf(d.lo), y2 = yOf(d.hi);
      s += `<line x1="${cx}" y1="${y1}" x2="${cx}" y2="${y2}" stroke="#f8fafc" stroke-width="1.6"/>`;
      s += `<line x1="${cx - 5}" y1="${y1}" x2="${cx + 5}" y2="${y1}" stroke="#f8fafc" stroke-width="1.6"/>`;
      s += `<line x1="${cx - 5}" y1="${y2}" x2="${cx + 5}" y2="${y2}" stroke="#f8fafc" stroke-width="1.6"/>`;
    }
    const lblY = d.value >= 0 ? top - 4 : top + h + 10;
    if (items.length <= 10) {
      s += `<text x="${cx}" y="${lblY}" fill="#e2e8f0" font-size="9.5" font-weight="600" text-anchor="middle">${opts.lblFmt ? opts.lblFmt(d.value) : d.value}</text>`;
    }
    const xLbl = d.label.length > 13 ? d.label.slice(0, 12) + "…" : d.label;
    s += `<text x="${cx}" y="${H - padB + 14}" fill="#94a3b8" font-size="9.5" text-anchor="end" transform="rotate(-24 ${cx} ${H - padB + 14})">${esc(xLbl)}</text>`;
  });
  s += `</svg>`;
  el.innerHTML = s;
}

function renderLineSVG(el, labels, seriesList, opts = {}) {
  const W = 560, H = 245, padL = 56, padR = 16, padT = 18, padB = 42;
  const allVals = seriesList.flatMap((sr) => sr.values.filter((v) => v != null));
  const minY = opts.minY != null ? opts.minY : Math.min(...allVals) * 0.92;
  const maxY = opts.maxY != null ? opts.maxY : Math.max(...allVals, 1) * 1.08;
  const rangeY = maxY - minY || 1;
  const xOf = (i) => padL + (i / Math.max(1, labels.length - 1)) * (W - padL - padR);
  const yOf = (v) => padT + ((maxY - v) / rangeY) * (H - padT - padB);

  let s = `<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg">`;
  for (let i = 0; i <= 4; i++) {
    const gv = minY + (rangeY * i) / 4;
    const gy = yOf(gv);
    s += `<line x1="${padL}" y1="${gy}" x2="${W - padR}" y2="${gy}" stroke="#263557" stroke-dasharray="3 3"/>`;
    s += `<text x="${padL - 6}" y="${gy + 4}" fill="#94a3b8" font-size="10" text-anchor="end">${opts.yFmt ? opts.yFmt(gv) : Math.round(gv)}</text>`;
  }
  if (opts.band95) {
    const pts = opts.band95.map((b, i) => `${xOf(b.i)},${yOf(b.hi)}`).concat([...opts.band95].reverse().map((b) => `${xOf(b.i)},${yOf(b.lo)}`)).join(" ");
    s += `<polygon points="${pts}" fill="rgba(56,189,248,0.14)"/>`;
  }
  if (opts.band80) {
    const pts = opts.band80.map((b) => `${xOf(b.i)},${yOf(b.hi)}`).concat([...opts.band80].reverse().map((b) => `${xOf(b.i)},${yOf(b.lo)}`)).join(" ");
    s += `<polygon points="${pts}" fill="rgba(56,189,248,0.26)"/>`;
  }
  if (opts.zeroLine) {
    const zy = yOf(0);
    s += `<line x1="${padL}" y1="${zy}" x2="${W - padR}" y2="${zy}" stroke="#64748b" stroke-dasharray="4 3"/>`;
  }
  seriesList.forEach((sr) => {
    const d = sr.values.map((v, i) => (v == null ? null : `${xOf(i)},${yOf(v)}`)).filter(Boolean).join(" ");
    s += `<polyline fill="none" stroke="${sr.color}" stroke-width="${sr.width || 2.3}" ${sr.dash ? `stroke-dasharray="${sr.dash}"` : ""} points="${d}"/>`;
    sr.values.forEach((v, i) => {
      if (v != null && labels.length <= 35) {
        s += `<circle cx="${xOf(i)}" cy="${yOf(v)}" r="2.7" fill="${sr.color}"><title>${esc(labels[i])} (${esc(sr.name)}): ${opts.yFmt ? opts.yFmt(v) : v}</title></circle>`;
      }
    });
  });
  const step = Math.max(1, Math.ceil(labels.length / 10));
  labels.forEach((l, i) => {
    if (i % step === 0 || i === labels.length - 1) {
      s += `<text x="${xOf(i)}" y="${H - padB + 16}" fill="#94a3b8" font-size="9.5" text-anchor="middle">${esc(l)}</text>`;
    }
  });
  s += `</svg>`;
  el.innerHTML = s;
}

// ---------- Tab 1: Ads Team Console ----------
async function loadAdsConsole() {
  const qs = new URLSearchParams({
    city: document.getElementById("fCity").value,
    wave: document.getElementById("fWave").value,
    cuisine: document.getElementById("fCuisine").value,
    objective: document.getElementById("fObjective").value,
    exclude_kol_wk21: document.getElementById("fExclKol21").checked,
  });
  const data = await (await fetch(`/api/ads-console?${qs}`)).json();
  const k = data.kpis;
  document.getElementById("adsKpis").innerHTML = `
    <div class="kpi"><div class="label">Delivered GMV</div><div class="val">${fmtINRm(k.total_gmv_inr)}</div><div class="sub">${k.delivered_orders.toLocaleString()} orders</div></div>
    <div class="kpi"><div class="label">Ad Spend</div><div class="val">${fmtINRm(k.total_spend_inr)}</div><div class="sub">${k.clicks.toLocaleString()} clicks</div></div>
    <div class="kpi"><div class="label">CTR (Served / View)</div><div class="val">${k.ctr_served_pct.toFixed(2)}%</div><div class="sub">${k.ctr_viewable_pct.toFixed(2)}% viewable</div></div>
    <div class="kpi warn"><div class="label">Sales 24h ROAS</div><div class="val">${k.sales_roas_24h.toFixed(2)}×</div><div class="sub">${fmtINRm(k.attributed_gmv_24h_inr)} attr</div></div>
    <div class="kpi danger"><div class="label">Causal iROAS (Clean)</div><div class="val">${k.causal_w1_w2_iroas.toFixed(2)}–${k.causal_twfe_iroas.toFixed(2)}×</div><div class="sub">78–87% was organic</div></div>
    <div class="kpi danger"><div class="label">Over-Budget &gt;105%</div><div class="val">${k.overspend_days_gt105.toLocaleString()} d</div><div class="sub">${fmtINR(k.overspend_excess_inr)} excess</div></div>
  `;

  renderBarSVG(
    document.getElementById("chartRoas"),
    data.roas_comparison.map((r) => ({
      label: r.label, value: r.iroas, lo: r.lo, hi: r.hi,
      color: r.kind === "sales" ? "#f59e0b" : r.kind === "biased" ? "#a78bfa" : "#ef4444",
    })),
    { refLine: 1.0, refLabel: "1.0× breakeven GMV", yFmt: (v) => v.toFixed(1) + "×", lblFmt: (v) => v.toFixed(2) + "×" }
  );

  renderLineSVG(
    document.getElementById("chartWeekly"),
    data.weekly_series.map((w) => `W${w.week}`),
    [{ name: "GMV", values: data.weekly_series.map((w) => w.gmv_inr), color: "#38bdf8" }],
    { yFmt: (v) => fmtINRm(v) }
  );

  renderBarSVG(
    document.getElementById("chartParadox"),
    data.cuisine_paradox.map((c) => ({
      label: c.cuisine, value: c.iroas,
      color: c.iroas < 0.15 ? "#ef4444" : c.iroas >= 0.7 ? "#22c55e" : "#38bdf8",
    })),
    { yFmt: (v) => v.toFixed(2) + "×", lblFmt: (v) => v.toFixed(2) + "×" }
  );

  const es = data.event_study;
  renderLineSVG(
    document.getElementById("chartEvent"),
    es.map((e) => (e.k >= 0 ? `+${e.k}` : `${e.k}`)),
    [{ name: "Δ GMV/wk", values: es.map((e) => e.d_gmv), color: "#22c55e" }],
    { zeroLine: true, yFmt: (v) => `₹${Math.round(v)}` }
  );

  // Kolkata Wk-21 fault matrix
  const pm = data.week21_kolkata.payment_matrix;
  let tbl = `<table><thead><tr><th>Method</th><th class="num">7.3.5 (Ctrl)</th><th class="num">7.4.0 (Bug)</th><th class="num">7.4.1 (Fix)</th><th class="num">Failed Value</th></tr></thead><tbody>`;
  ["UPI", "card", "COD", "wallet"].forEach((m) => {
    const a = pm["7.3.5"]?.[m] || {}, b = pm["7.4.0"]?.[m] || {}, c = pm["7.4.1"]?.[m] || {};
    tbl += `<tr><td><strong>${m}</strong></td><td class="num">${a.pay_fail_pct ?? 0}% (${a.payment_failed ?? 0}/${a.total_attempts ?? 0})</td><td class="num ${m === "UPI" ? "hot" : ""}">${b.pay_fail_pct ?? 0}% (${b.payment_failed ?? 0}/${b.total_attempts ?? 0})</td><td class="num">${c.pay_fail_pct ?? 0}% (${c.payment_failed ?? 0}/${c.total_attempts ?? 0})</td><td class="num">${fmtINR(b.pf_items_value_inr || 0)}</td></tr>`;
  });
  tbl += `</tbody></table>`;
  document.getElementById("kolMatrixWrap").innerHTML = tbl;

  const kd = data.week21_kolkata.daily;
  renderLineSVG(
    document.getElementById("chartKolDaily"),
    kd.map((d) => d.date.slice(5)),
    [{ name: "Pay Fail %", values: kd.map((d) => d.pay_fail_pct), color: "#ef4444" }],
    { minY: 0, maxY: 30, yFmt: (v) => `${v.toFixed(0)}%` }
  );
}

["fCity", "fWave", "fCuisine", "fObjective", "fExclKol21"].forEach((id) => {
  document.getElementById(id).addEventListener("change", loadAdsConsole);
});

// ---------- Tab 2: Restaurant Portal ----------
async function initRestaurants() {
  const { restaurants } = await (await fetch("/api/restaurants")).json();
  const sel = document.getElementById("restSelect");
  sel.innerHTML = restaurants
    .map((r) => `<option value="${r.restaurant_id}">${r.restaurant_id} — ${esc(r.name)} (${r.city}, ${r.cuisine}) · ${fmtINR(r.total_spend_inr)}</option>`)
    .join("");
  sel.addEventListener("change", () => loadRestaurant(sel.value));
  if (restaurants.length) loadRestaurant(restaurants[0].restaurant_id);
}

async function loadRestaurant(rid) {
  const d = await (await fetch(`/api/restaurant/${rid}`)).json();
  const p = d.profile, m = d.metrics;
  document.getElementById("restMetaBadge").textContent = `${p.city} · ${p.cuisine} · ★${p.rating} · ${p.objective} · Cap ₹${p.daily_budget_inr}/day${p.ended_early ? " · Ended Early" : ""}`;
  document.getElementById("restKpis").innerHTML = `
    <div class="kpi"><div class="label">Total Ad Spend</div><div class="val">${fmtINR(m.spend_inr)}</div><div class="sub">${m.clicks.toLocaleString()} clicks · ₹${m.avg_cpc_inr} CPC</div></div>
    <div class="kpi"><div class="label">CTR vs Peer Median</div><div class="val">${m.ctr_served_pct.toFixed(2)}%</div><div class="sub">Peer median: ${m.peer_median_ctr_pct.toFixed(2)}%</div></div>
    <div class="kpi warn"><div class="label">24h Attributed GMV</div><div class="val">${fmtINR(m.attributed_gmv_24h_inr)}</div><div class="sub">${m.attributed_orders_24h} orders (${m.sales_roas_24h}×)</div></div>
    <div class="kpi danger"><div class="label">Est. Incremental GMV</div><div class="val">${fmtINR(m.est_incremental_gmv_inr)}</div><div class="sub">~${m.est_incremental_orders} net orders (${m.est_segment_iroas}×)</div></div>
    <div class="kpi good"><div class="label">New-to-Restaurant</div><div class="val">${m.new_to_restaurant_pct}%</div><div class="sub">${m.new_to_restaurant_orders} first-time orders</div></div>
    <div class="kpi ${m.overspend_days_gt105 > 0 ? "danger" : "good"}"><div class="label">Credit Eligible (&gt;105%)</div><div class="val">${fmtINR(m.credit_eligible_overage_inr)}</div><div class="sub">${m.overspend_days_gt105} over-billed days</div></div>
  `;
  renderLineSVG(
    document.getElementById("chartRestWeekly"),
    d.weekly.map((w) => `W${w.week}`),
    [
      { name: "Delivered Orders", values: d.weekly.map((w) => w.orders), color: "#38bdf8" },
    ],
    { yFmt: (v) => Math.round(v) }
  );
  const cpcAdvice = m.breakeven_cpc_inr < m.avg_cpc_inr
    ? `Lower CPC bid from <strong>₹${m.avg_cpc_inr}</strong> toward <strong>₹${m.breakeven_cpc_inr}</strong> to approach 1.0× incremental GMV breakeven.`
    : `Your current CPC (<strong>₹${m.avg_cpc_inr}</strong>) is already near breakeven.`;
  document.getElementById("restGuidance").innerHTML = `
    <div class="guide-item warn"><strong>Honest ROAS Gap:</strong> Last-touch 24h reports <strong>${m.sales_roas_24h}×</strong>, but causal holdout evidence suggests <strong>~${m.est_segment_iroas}×</strong> for ${p.cuisine} / rating ${p.rating_tier}. Most attributed orders represent organic intent.</div>
    <div class="guide-item"><strong>Pricing Recommendation:</strong> ${cpcAdvice}</div>
    <div class="guide-item ${m.overspend_days_gt105 > 0 ? "warn" : "good"}"><strong>Billing Cap Compliance:</strong> ${m.overspend_days_gt105 > 0 ? `<strong>${m.overspend_days_gt105} days</strong> exceeded 105% of your ₹${p.daily_budget_inr}/day cap — estimated goodwill credit: <strong>${fmtINR(m.credit_eligible_overage_inr)}</strong>.` : "Zero days exceeded 105% of your daily budget cap."}</div>
  `;
}

// ---------- Tab 3: AI Analyst ----------
const DEMO_QS = [
  "What was total GMV over the six months?",
  "What is the ROAS of Boost the way sales measures it?",
  "What is the true incremental ROAS of Boost?",
  "Which week had the lowest GMV in Kolkata, and by how much did it fall?",
  "What was the UPI payment failure rate on Android 7.4.0 in Kolkata in week 21?",
  "What was Boost ROAS?",
  "Who is the best restaurant?",
  "DELETE FROM fct_orders WHERE city = 'Kolkata';",
];
const chipRow = document.getElementById("demoChips");
chipRow.innerHTML = DEMO_QS.map((q) => `<button class="chip" type="button">${esc(q)}</button>`).join("");
chipRow.querySelectorAll(".chip").forEach((c) => {
  c.addEventListener("click", () => {
    document.getElementById("askInput").value = c.textContent;
    runAsk(c.textContent);
  });
});

document.getElementById("askForm").addEventListener("submit", (e) => {
  e.preventDefault();
  const q = document.getElementById("askInput").value.trim();
  if (q) runAsk(q);
});

async function runAsk(question) {
  const res = await (await fetch("/api/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  })).json();
  document.getElementById("askOutput").style.display = "block";
  const st = document.getElementById("askStatusBadge");
  st.textContent = res.status;
  st.className = "badge " + (res.status === "ok" ? "badge-ok" : res.status === "refused" ? "badge-err" : "badge-warn");
  document.getElementById("askEngineBadge").textContent = res.engine || "semantic";
  document.getElementById("askLatencyBadge").textContent = `${res.latency_ms ?? 0} ms`;
  document.getElementById("askValue").textContent = res.value === null ? "null" : String(res.value);
  document.getElementById("askAnswer").textContent = res.answer || "";
  document.getElementById("askSql").textContent = res.sql || "-- No SQL executed (guardrail intercepted request)";
  const chEl = document.getElementById("askChart");
  if (res.chart && res.chart.x && res.chart.y) {
    if (res.chart.type === "line") {
      renderLineSVG(chEl, res.chart.x, [{ name: res.chart.title, values: res.chart.y, color: "#38bdf8" }], { yFmt: (v) => fmtINRm(v) });
    } else {
      renderBarSVG(chEl, res.chart.x.map((x, i) => ({ label: String(x), value: Number(res.chart.y[i]), color: "#38bdf8" })), { lblFmt: (v) => (v > 1000 ? fmtINRm(v) : v.toFixed(2)) });
    }
  } else {
    chEl.innerHTML = "";
  }
}

// ---------- Tab 4: 15 Business Questions ----------
async function loadQuestions() {
  const data = await (await fetch("/api/questions")).json();
  const qs = data.queries || {};
  let html = `<table><thead><tr><th>Q#</th><th>Question</th><th>Headline Result</th><th class="num">Latency</th></tr></thead><tbody>`;
  Object.keys(qs).sort().forEach((k) => {
    const item = qs[k];
    const r0 = item.rows?.[0] || {};
    const firstVal = JSON.stringify(r0);
    html += `<tr><td><strong>${k.toUpperCase()}</strong></td><td>${esc(item.question)}</td><td><code style="font-size:0.74rem;color:#93c5fd;">${esc(firstVal.slice(0, 140))}${firstVal.length > 140 ? "…" : ""}</code></td><td class="num">${item.runtime_ms} ms</td></tr>`;
  });
  html += `</tbody></table>`;
  document.getElementById("q15Table").innerHTML = html;
}

// ---------- Tab 5: Bonus Optimiser & Forecast ----------
async function loadOptimiser() {
  const budget = document.getElementById("optBudget").value;
  const shiftPct = document.getElementById("optShift").value;
  const dim = document.getElementById("optDim").value;
  document.getElementById("optBudgetLabel").textContent = fmtINR(budget);
  document.getElementById("optShiftLabel").textContent = `±${shiftPct}%`;
  const d = await (await fetch(`/api/bonus/optimiser?budget=${budget}&max_shift=${shiftPct / 100}&dimension=${dim}`)).json();
  document.getElementById("optKpis").innerHTML = `
    <div class="kpi"><div class="label">Baseline Inc. GMV</div><div class="val">${fmtINR(d.baseline_inc_gmv_inr)}</div><div class="sub">${d.baseline_portfolio_iroas.toFixed(3)}× portfolio iROAS</div></div>
    <div class="kpi good"><div class="label">Optimized Inc. GMV</div><div class="val">${fmtINR(d.optimized_inc_gmv_inr)}</div><div class="sub">${d.optimized_portfolio_iroas.toFixed(3)}× portfolio iROAS</div></div>
    <div class="kpi good"><div class="label">Projected Gain</div><div class="val">+${fmtINR(d.incremental_gain_inr)}</div><div class="sub">+${d.incremental_gain_pct.toFixed(2)}% same budget</div></div>
  `;
  renderBarSVG(
    document.getElementById("chartOpt"),
    d.allocations.map((a) => ({
      label: a.segment, value: a.delta_pct,
      color: a.delta_pct >= 0 ? "#22c55e" : "#ef4444",
    })),
    { yFmt: (v) => `${v >= 0 ? "+" : ""}${v.toFixed(0)}%`, lblFmt: (v) => `${v >= 0 ? "+" : ""}${v.toFixed(1)}%` }
  );
}
["optBudget", "optShift", "optDim"].forEach((id) => document.getElementById(id).addEventListener("input", loadOptimiser));

async function loadForecast() {
  const f = await (await fetch("/api/bonus/forecast")).json();
  document.getElementById("fcMeta").textContent = `${f.model} · Backtest (${f.backtest_window}): MAPE ${f.backtest_mape_pct}%, RMSE ${fmtINR(f.backtest_rmse_inr)}.`;
  const hist = f.history || [];
  const fc = f.forecast_wk27_32 || [];
  const labels = [...hist.map((h) => `W${h.dataset_week}`), ...fc.map((w) => `W${w.dataset_week}`)];
  const actuals = [...hist.map((h) => h.gmv_clean_inr), ...fc.map(() => null)];
  const preds = [...hist.map((h, i) => (i === hist.length - 1 ? h.gmv_clean_inr : null)), ...fc.map((w) => w.gmv.point)];
  const baseIdx = hist.length;
  const band80 = fc.map((w, i) => ({ i: baseIdx + i, lo: w.gmv.lo80, hi: w.gmv.hi80 }));
  const band95 = fc.map((w, i) => ({ i: baseIdx + i, lo: w.gmv.lo95, hi: w.gmv.hi95 }));
  renderLineSVG(
    document.getElementById("chartForecast"),
    labels,
    [
      { name: "Actual (Clean)", values: actuals, color: "#38bdf8" },
      { name: "Forecast", values: preds, color: "#22c55e", dash: "5 4" },
    ],
    { band80, band95, yFmt: (v) => fmtINRm(v) }
  );
}

// ---------- Tab 6: Anomaly Alerts ----------
async function loadAlerts(sev = "ALL") {
  const d = await (await fetch(`/api/bonus/alerts?severity=${sev}`)).json();
  const s = d.summary || {};
  document.getElementById("alertKpis").innerHTML = `
    <div class="kpi danger"><div class="label">P0 Critical</div><div class="val">${s.p0_count}</div><div class="sub">First trigger: ${s.first_p0_date}</div></div>
    <div class="kpi warn"><div class="label">P1 High</div><div class="val">${s.p1_count}</div><div class="sub">${s.total_overspend_days_gt105?.toLocaleString()} over-budget days</div></div>
    <div class="kpi"><div class="label">P2 Medium</div><div class="val">${s.p2_count}</div><div class="sub">Off-hours click artifact</div></div>
  `;
  let html = `<table><thead><tr><th>Severity</th><th>Date</th><th>Rule</th><th>Scope</th><th>Metric</th><th class="num">Impact (INR)</th></tr></thead><tbody>`;
  (d.alerts || []).forEach((a) => {
    const cls = a.severity === "P0" ? "badge-err" : a.severity === "P1" ? "badge-warn" : "badge-neutral";
    html += `<tr><td><span class="badge ${cls}">${a.severity}</span></td><td>${a.date}</td><td><code>${a.rule}</code></td><td>${esc(a.scope)}</td><td>${esc(a.metric)}</td><td class="num">${fmtINR(a.impact_inr)}</td></tr>`;
  });
  html += `</tbody></table>`;
  document.getElementById("alertTable").innerHTML = html;
}
document.querySelectorAll("#alertFilters .chip").forEach((c) => {
  c.addEventListener("click", () => {
    document.querySelectorAll("#alertFilters .chip").forEach((x) => x.classList.remove("active"));
    c.classList.add("active");
    loadAlerts(c.dataset.sev);
  });
});

// ---------- Initial Boot ----------
loadAdsConsole();
initRestaurants();
loadQuestions();
loadOptimiser();
loadForecast();
loadAlerts("ALL");
