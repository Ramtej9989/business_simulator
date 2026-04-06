// ================= GLOBAL =================
let barChart, lineChart;

// ================= HELPERS =================
const safe = (v, d = 0) => (v ?? d);
const formatNum = (n) => new Intl.NumberFormat().format(n || 0);
const formatCurrency = (n) => "$" + formatNum(Math.round(n || 0));

// ================= DOM =================
const btn = document.getElementById("predict-btn");
const loader = document.getElementById("loading-overlay");

const metricSales = document.getElementById("metric-sales");
const metricRevenue = document.getElementById("metric-revenue");
const metricGrowth = document.getElementById("metric-growth");
const metricMargin = document.getElementById("metric-margin");

const riskBadge = document.getElementById("risk-badge");
const riskReasons = document.getElementById("risk-reasons");

const recsGrid = document.getElementById("recs-grid");

// ================= TAB SWITCH =================
document.querySelectorAll(".nav-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".nav-btn").forEach(b => b.classList.remove("active"));
    document.querySelectorAll(".tab-section").forEach(t => t.classList.remove("active"));

    btn.classList.add("active");
    const tab = btn.dataset.tab;
    document.getElementById(`tab-${tab}`).classList.add("active");

    if (tab === "history") loadHistory();
  });
});

// ================= MAIN =================
btn.addEventListener("click", runSimulation);

async function runSimulation() {
  try {
    loader.classList.add("active");

    const payload = getInputs();

    const res = await fetch("/api/predict", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(payload)
    });

    const d = await res.json();

    if (!d.success) throw new Error(d.error);

    updateMetrics(d.metrics);
    updateRisk(d.insights);
    updateInsights(d.insights);
    updateCharts(d);

  } catch (err) {
    alert("⚠ Prediction failed: " + err.message);
  } finally {
    loader.classList.remove("active");
  }
}

// ================= INPUTS =================
function getInputs() {
  return {
    price: +document.getElementById("num-price").value,
    discount: +document.getElementById("num-discount").value,
    marketing_spend: +document.getElementById("num-marketing").value,
    profit_margin: +document.getElementById("num-profit").value,
    season: +document.querySelector(".season-btn.active").dataset.val,
    competition_index: +document.getElementById("slider-competition").value,
  };
}

// ================= METRICS =================
function updateMetrics(m = {}) {
  metricSales.innerText = formatNum(safe(m.predicted_sales));
  metricRevenue.innerText = formatCurrency(safe(m.revenue));
  metricGrowth.innerText = safe(m.growth_pct).toFixed(2) + "%";
  metricMargin.innerText = safe(m.profit_margin).toFixed(2) + "%";
}

// ================= RISK =================
function updateRisk(ins = {}) {
  riskBadge.innerText = ins.risk_level || "-";
  riskBadge.className = "risk-badge " + (ins.risk_level || "");

  riskReasons.innerHTML = "";
  (ins.risk_factors || []).forEach(r => {
    const li = document.createElement("li");
    li.innerText = r;
    riskReasons.appendChild(li);
  });
}

// ================= INSIGHTS =================
function updateInsights(ins = {}) {
  recsGrid.innerHTML = "";

  (ins.insights || []).forEach(item => {
    const div = document.createElement("div");
    div.className = "rec-card";

    div.innerHTML = `
      <div class="rec-icon">${item.icon}</div>
      <div class="rec-title">${item.text}</div>
    `;

    recsGrid.appendChild(div);
  });
}

// ================= CHARTS =================
function updateCharts(d = {}) {
  const m = d.metrics || {};
  const trend = d.trend || {};

  if (barChart) barChart.destroy();
  barChart = new Chart(document.getElementById("chart-bar"), {
    type: "bar",
    data: {
      labels: ["Sales"],
      datasets: [
        { label: "Baseline", data: [safe(m.baseline_sales)] },
        { label: "Predicted", data: [safe(m.predicted_sales)] }
      ]
    }
  });

  if (lineChart) lineChart.destroy();
  lineChart = new Chart(document.getElementById("chart-line"), {
    type: "line",
    data: {
      labels: trend.discounts || [],
      datasets: [
        { label: "Sales", data: trend.sales || [] },
        { label: "Revenue", data: trend.revenue || [] }
      ]
    }
  });
}

// ================= WHAT-IF =================
const scenariosList = document.getElementById("scenarios-list");

document.getElementById("add-scenario-btn")?.addEventListener("click", () => {
  const div = document.createElement("div");
  div.className = "scenario-card";

  div.innerHTML = `
    <input placeholder="Price" class="sc-price">
    <input placeholder="Discount" class="sc-discount">
    <input placeholder="Marketing" class="sc-marketing">
    <input placeholder="Profit" class="sc-profit">
  `;

  scenariosList.appendChild(div);
});

document.getElementById("run-compare-btn")?.addEventListener("click", async () => {
  const scenarios = [];

  document.querySelectorAll(".scenario-card").forEach(sc => {
    scenarios.push({
      price: +sc.querySelector(".sc-price").value || 150,
      discount: +sc.querySelector(".sc-discount").value || 10,
      marketing_spend: +sc.querySelector(".sc-marketing").value || 5000,
      profit_margin: +sc.querySelector(".sc-profit").value || 25,
    });
  });

  const res = await fetch("/api/compare", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({ scenarios })
  });

  const d = await res.json();
  console.log("Compare:", d);
  alert("Comparison complete! Check console.");
});

// ================= HISTORY =================
async function loadHistory() {
  const res = await fetch("/api/history");
  const d = await res.json();

  const tbody = document.getElementById("history-tbody");
  tbody.innerHTML = "";

  (d.history || []).forEach(h => {
    const tr = document.createElement("tr");

    tr.innerHTML = `
      <td>${h.timestamp}</td>
      <td>${h.inputs.price}</td>
      <td>${h.inputs.discount}</td>
      <td>${h.inputs.marketing_spend}</td>
      <td>${h.metrics.predicted_sales}</td>
      <td>${h.metrics.revenue}</td>
      <td>${h.metrics.growth_pct}%</td>
      <td>${h.risk_level}</td>
      <td>${h.decision_score}</td>
    `;

    tbody.appendChild(tr);
  });
}

// ================= SLIDER SYNC =================

function syncSlider(sliderId, inputId, labelId, formatFn) {
  const slider = document.getElementById(sliderId);
  const input = document.getElementById(inputId);
  const label = document.getElementById(labelId);

  if (!slider || !input || !label) return;

  function update(val) {
    input.value = val;
    slider.value = val;
    label.innerText = formatFn(val);
  }

  slider.addEventListener("input", () => update(slider.value));
  input.addEventListener("input", () => update(input.value));

  // initial sync
  update(input.value);
}

// APPLY SYNC
syncSlider("slider-price", "num-price", "val-price", v => `$${Number(v).toLocaleString()}`);
syncSlider("slider-discount", "num-discount", "val-discount", v => `${v}%`);
syncSlider("slider-marketing", "num-marketing", "val-marketing", v => `$${Number(v).toLocaleString()}`);
syncSlider("slider-profit", "num-profit", "val-profit", v => `${v}%`);


// ================= COMPETITION SLIDER =================
const compSlider = document.getElementById("slider-competition");
const compLabel = document.getElementById("val-competition");

if (compSlider && compLabel) {
  compSlider.addEventListener("input", () => {
    compLabel.innerText = compSlider.value + "×";
  });
}