(() => {
  const $ = (selector) => document.querySelector(selector);
  const form = $("#calculatorForm");
  const state = { result: null, chart: null, previewTimer: null };
  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
      navigator.serviceWorker.register("/service-worker.js").catch((error) => {
        console.error("TaxWise AI service worker registration failed:", error);
      });
    });
  }
  const money = (amount) => new Intl.NumberFormat("en-IN", {
    style: "currency", currency: "INR", maximumFractionDigits: 0,
  }).format(Number(amount || 0));
  const number = (selector) => {
    const raw = $(selector).value.replace(/[,\s₹]/g, "");
    if (!raw) return 0;
    const parsed = Number(raw);
    return Number.isFinite(parsed) ? parsed : raw;
  };
  const payloadFromForm = () => ({
    annual_income: number("#annualIncome"),
    financial_year: $("#financialYear").value,
    under_60: $("#under60Confirmed").checked,
    nps_contributions_distinct: $("#npsContributionsDistinct").checked,
    deductions: {
      deduction_80c: number("#deduction80c"),
      deduction_80d: number("#deduction80d"),
      deduction_nps: number("#deductionNps"),
      hra_exemption: number("#hraExemption"),
    },
  });
  const toast = (message) => {
    const element = $("#toast");
    element.textContent = message;
    element.classList.add("show");
    clearTimeout(toast.timer);
    toast.timer = setTimeout(() => element.classList.remove("show"), 3200);
  };
  async function post(url, data) {
    const response = await fetch(url, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data),
    });
    const body = await response.json();
    if (!response.ok) throw new Error(body.error || "Something went wrong. Please try again.");
    return body;
  }
  const formatRegime = (regime) => regime === "old" ? "Old regime" : "New regime";

  function renderChart(result) {
    $("#chartEmpty").classList.add("hidden");
    if (!window.Chart) return;
    if (state.chart) state.chart.destroy();
    state.chart = new Chart($("#comparisonChart"), {
      type: "bar",
      data: {
        labels: ["Estimated tax liability"],
        datasets: [
          { label: "Old regime", data: [result.old_regime.total_tax], backgroundColor: "#8d7ce9", borderRadius: 6, barThickness: 26 },
          { label: "New regime", data: [result.new_regime.total_tax], backgroundColor: "#5b9af0", borderRadius: 6, barThickness: 26 },
        ],
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { display: false }, tooltip: { callbacks: { label: (context) => `${context.dataset.label}: ${money(context.raw)}` } } },
        scales: {
          x: { grid: { display: false }, ticks: { color: "#909bad", font: { size: 9 } }, border: { display: false } },
          y: { beginAtZero: true, grid: { color: "#f0f1f5" }, border: { display: false }, ticks: { color: "#a1a9b7", font: { size: 8 }, callback: (v) => `₹${Number(v).toLocaleString("en-IN")}` } },
        },
      },
    });
  }

  function renderResult(result) {
    state.result = result;
    const recommended = result.recommended_regime === "old" ? result.old_regime : result.new_regime;
    $("#incomeMetric").textContent = money(result.annual_income);
    $("#incomeFoot").textContent = `${result.financial_year} · salary income`;
    $("#taxMetric").textContent = money(recommended.total_tax);
    $("#savingsMetric").textContent = money(result.potential_savings);
    $("#savingsFoot").textContent = result.potential_savings ? `Difference between regime estimates` : "Both estimates are the same";
    $("#regimeMetric").textContent = formatRegime(result.recommended_regime);
    $("#yearPill").textContent = result.financial_year;
    $("#snapshotEmpty").classList.add("hidden");
    const snapshot = $("#snapshotResult");
    snapshot.classList.remove("hidden");
    const maxTax = Math.max(result.old_regime.total_tax, result.new_regime.total_tax, 1);
    const oldWidth = Math.round(result.old_regime.total_tax / maxTax * 100);
    snapshot.innerHTML = `<h3>Estimated tax by regime</h3>
      <div class="snapshot-bar"><span style="width:${oldWidth}%"></span></div>
      <div class="snapshot-meta"><span>Old ${money(result.old_regime.total_tax)}</span><span>New ${money(result.new_regime.total_tax)}</span></div>
      <div class="snapshot-note"><strong>${formatRegime(result.recommended_regime)} looks lower</strong><br>
      This estimate differs by ${money(result.potential_savings)}. Verify the rules and your eligibility before acting.</div>`;
    renderChart(result);
    renderDetailedResult(result);
    $("#sim80c").value = result.deductions["80C"] || 0;
    $("#simNps").value = result.deductions["80CCD(1B)"] || 0;
    updateSliderLabels();
    updateSimulation();
    loadHistory();
  }

  function renderDetailedResult(result) {
    const panel = $("#resultPanel");
    const cards = [["old", result.old_regime], ["new", result.new_regime]];
    const details = cards.map(([regime, data]) => `<article class="regime-result-card ${result.recommended_regime === regime ? "recommended" : ""}">
      <div><span>${formatRegime(regime)}</span>${result.recommended_regime === regime ? "<b>LOWER ESTIMATE</b>" : ""}</div>
      <strong>${money(data.total_tax)}</strong><small>Taxable income ${money(data.taxable_income)} · Effective rate ${data.effective_rate}%</small>
    </article>`).join("");
    const taxDetails = (label, data) => `<div class="tax-detail-line"><strong>${label}</strong>
      <span>Base ${money(data.base_tax)}</span><span>Rebate − ${money(data.rebate)}</span>
      <span>Surcharge ${money(data.surcharge)}</span><span>Cess ${money(data.cess)}</span></div>`;
    panel.innerHTML = `<div class="result-heading"><div><h3>Your estimated tax comparison</h3><p>${result.financial_year} · Assessment year ${result.assessment_year}</p></div><span class="status-chip">DEMO RULES · VERIFY FIRST</span></div>
      <div class="result-comparison">${details}</div>
      <div class="tax-details">${taxDetails("Old regime", result.old_regime)}${taxDetails("New regime", result.new_regime)}
        <div class="difference-line"><span>Estimated difference</span><strong>${money(result.potential_savings)}</strong></div></div>
      <p class="result-disclaimer">${result.disclaimer} ${result.rules.status}. <a class="text-link" href="${result.rules.source}" target="_blank" rel="noopener noreferrer">Official portal ↗</a></p>
      <div class="result-actions"><a class="button button-primary" href="/api/report/${result.id}" target="_blank" rel="noopener">Download PDF report <span>↓</span></a><button type="button" class="button button-secondary" id="advisorFromResult">Ask advisor</button></div>`;
    panel.classList.remove("hidden");
    $("#advisorFromResult").addEventListener("click", () => $("#advisor").scrollIntoView({ behavior: "smooth" }));
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    $("#formError").classList.add("hidden");
    $("#formError").textContent = "";
    const payload = payloadFromForm();
    if (!payload.annual_income) {
      $("#formError").textContent = "Enter your annual salary income to calculate an estimate.";
      $("#formError").classList.remove("hidden");
      $("#annualIncome").focus();
      return;
    }
    if (!payload.under_60) {
      $("#formError").textContent = "This estimate supports only resident individuals under 60. Confirm the taxpayer is under 60 to continue.";
      $("#formError").classList.remove("hidden");
      $("#under60Confirmed").focus();
      return;
    }
    if (
      payload.deductions.deduction_80c > 0
      && payload.deductions.deduction_nps > 0
      && !payload.nps_contributions_distinct
    ) {
      $("#formError").textContent = "Confirm the 80C amount excludes the same NPS payment claimed under 80CCD(1B).";
      $("#formError").classList.remove("hidden");
      $("#npsContributionsDistinct").focus();
      return;
    }
    const button = $("#calculateButton");
    button.disabled = true;
    button.querySelector("span:first-child").textContent = "Calculating…";
    try {
      const result = await post("/api/calculate", payload);
      renderResult(result);
      toast("Your estimate is ready.");
    } catch (error) {
      $("#formError").textContent = error.message;
      $("#formError").classList.remove("hidden");
    } finally {
      button.disabled = false;
      button.querySelector("span:first-child").textContent = "Calculate my tax";
    }
  });

  $("#demoButton").addEventListener("click", () => {
    $("#annualIncome").value = "1800000";
    $("#deduction80c").value = "150000";
    $("#deduction80d").value = "25000";
    $("#deductionNps").value = "50000";
    $("#hraExemption").value = "0";
    $("#under60Confirmed").checked = true;
    $("#npsContributionsDistinct").checked = true;
    form.requestSubmit();
    $("#calculator").scrollIntoView({ behavior: "smooth" });
  });

  function updateSliderLabels() {
    $("#sim80cValue").textContent = money($("#sim80c").value);
    $("#simNpsValue").textContent = money($("#simNps").value);
  }
  async function updateSimulation() {
    updateSliderLabels();
    if (!state.result) return;
    clearTimeout(state.previewTimer);
    state.previewTimer = setTimeout(async () => {
      const payload = payloadFromForm();
      payload.deductions.deduction_80c = Number($("#sim80c").value);
      payload.deductions.deduction_nps = Number($("#simNps").value);
      try {
        const preview = await post("/api/preview", payload);
        const oldTax = preview.old_regime.total_tax;
        $("#simTax").textContent = money(oldTax);
        const change = state.result.old_regime.total_tax - oldTax;
        $("#simTaxCopy").textContent = `Estimated old-regime tax with these eligible amounts for ${preview.financial_year}.`;
        $("#simDelta").textContent = change > 0 ? `↓ ${money(change)} less than your current estimate` : change < 0 ? `↑ ${money(Math.abs(change))} more than your current estimate` : "No estimated change from your current calculation";
      } catch (error) {
        $("#simTaxCopy").textContent = error.message;
      }
    }, 250);
  }
  $("#sim80c").addEventListener("input", updateSimulation);
  $("#simNps").addEventListener("input", updateSimulation);

  $("#advisorForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const input = $("#advisorQuestion");
    const question = input.value.trim();
    if (!question) return;
    addMessage(question, true);
    input.value = "";
    const pending = addMessage("Thinking through that…", false);
    try {
      const answer = await post("/api/advisor", { question, calculation: state.result });
      pending.querySelector("p").textContent = `${answer.answer} (${answer.source})`;
    } catch (error) {
      pending.querySelector("p").textContent = error.message;
    }
  });
  function addMessage(text, isUser) {
    const wrapper = document.createElement("div");
    wrapper.className = `advisor-message ${isUser ? "user-message" : ""}`;
    const avatar = document.createElement("span");
    avatar.className = "advisor-avatar";
    avatar.textContent = isUser ? "TW" : "✦";
    const content = document.createElement("div");
    const label = document.createElement("span");
    label.className = "message-label";
    label.textContent = isUser ? "YOU" : "TAXWISE ADVISOR · GENERAL GUIDANCE";
    const paragraph = document.createElement("p");
    paragraph.textContent = text;
    content.append(label, paragraph);
    wrapper.append(avatar, content);
    $("#advisorChat").append(wrapper);
    wrapper.scrollIntoView({ behavior: "smooth", block: "nearest" });
    return wrapper;
  }
  document.querySelectorAll("[data-question]").forEach((button) => button.addEventListener("click", () => {
    $("#advisorQuestion").value = button.dataset.question;
    $("#advisorQuestion").focus();
  }));

  async function loadHistory() {
    try {
      const response = await fetch("/api/history");
      if (!response.ok) throw new Error("Could not load calculation history.");
      const data = await response.json();
      const target = $("#historyRows");
      if (!data.items.length) {
        target.innerHTML = '<div class="history-empty">Your saved calculations will appear here.</div>';
        return;
      }
      target.replaceChildren(...data.items.map((item) => {
        const row = document.createElement("div");
        row.className = "history-row";
        const tax = item.result[item.result.recommended_regime === "old" ? "old_regime" : "new_regime"].total_tax;
        const values = [item.financial_year, money(item.annual_income), money(tax), new Date(item.created_at).toLocaleDateString("en-IN")];
        values.forEach((value, index) => {
          const cell = document.createElement(index === 0 ? "strong" : "span");
          cell.textContent = value;
          row.append(cell);
        });
        const actions = document.createElement("span");
        actions.className = "history-actions";
        const report = document.createElement("button");
        report.textContent = "PDF ↓";
        report.addEventListener("click", () => window.open(`/api/report/${item.id}`, "_blank", "noopener"));
        actions.append(report);
        row.append(actions);
        return row;
      }));
    } catch (error) {
      $("#historyRows").innerHTML = "";
      const message = document.createElement("div");
      message.className = "history-empty";
      message.textContent = error.message;
      $("#historyRows").append(message);
    }
  }
  $("#refreshHistory").addEventListener("click", loadHistory);

  $("#resetButton").addEventListener("click", () => {
    form.reset();
    state.result = null;
    $("#incomeMetric").textContent = "—";
    $("#incomeFoot").textContent = "Enter income to get started";
    $("#taxMetric").textContent = "—";
    $("#savingsMetric").textContent = "—";
    $("#savingsFoot").textContent = "Compare both regimes";
    $("#regimeMetric").textContent = "Not calculated";
    $("#snapshotResult").classList.add("hidden");
    $("#snapshotEmpty").classList.remove("hidden");
    $("#resultPanel").classList.add("hidden");
    $("#chartEmpty").classList.remove("hidden");
    if (state.chart) { state.chart.destroy(); state.chart = null; }
    $("#simTax").textContent = "—";
    $("#simTaxCopy").textContent = "Calculate your tax first to start simulating.";
    $("#simDelta").textContent = "";
    $("#sim80c").value = 0;
    $("#simNps").value = 0;
    updateSliderLabels();
    $("#formError").classList.add("hidden");
    toast("Current estimate cleared. Saved history remains available.");
  });

  $("#mobileMenu").addEventListener("click", () => $("#sidebar").classList.toggle("open"));
  document.querySelectorAll(".nav-link").forEach((link) => link.addEventListener("click", () => {
    document.querySelectorAll(".nav-link").forEach((item) => item.classList.remove("active"));
    link.classList.add("active");
    $("#currentPage").textContent = link.textContent.trim().replace(/\s+AI$/, "");
    $("#sidebar").classList.remove("open");
  }));
  loadHistory();
})();
