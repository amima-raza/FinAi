/* FINAI front-end helpers: theme toggle, sidebar, confirm dialogs, Chart.js defaults. */
(function () {
  // ---------- theme (light / dark) ----------
  const stored = localStorage.getItem("finai-theme");
  const prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  document.documentElement.setAttribute("data-bs-theme", stored || (prefersDark ? "dark" : "light"));

  document.addEventListener("DOMContentLoaded", function () {
    const btn = document.getElementById("themeToggle");
    if (btn) btn.addEventListener("click", function () {
      const next = document.documentElement.getAttribute("data-bs-theme") === "dark" ? "light" : "dark";
      localStorage.setItem("finai-theme", next);
      location.reload(); // re-draw charts with the other palette
    });
    const toggle = document.getElementById("sidebarToggle");
    if (toggle) toggle.addEventListener("click", () => document.querySelector(".fin-sidebar").classList.toggle("show"));

    // Ask before deleting anything
    document.querySelectorAll("form[data-confirm]").forEach(function (f) {
      f.addEventListener("submit", function (e) {
        if (!confirm(f.getAttribute("data-confirm"))) e.preventDefault();
      });
    });
  });
})();

/* ---------- charts ---------- */
window.FinCharts = (function () {
  function css(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  }
  function money(v) {
    if (v === null || v === undefined || isNaN(v)) return "–";
    const sym = window.FINAI_SYMBOL || "$";
    const sign = v < 0 ? "-" : "";
    return sign + sym + Math.abs(v).toLocaleString(undefined, { minimumFractionDigits: 0, maximumFractionDigits: 0 });
  }
  function moneyExact(v) {
    if (v === null || v === undefined || isNaN(v)) return "–";
    const sym = window.FINAI_SYMBOL || "$";
    const sign = v < 0 ? "-" : "";
    return sign + sym + Math.abs(v).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }
  const colors = () => ({
    income: css("--series-income"), expense: css("--series-expense"),
    reserve: css("--series-reserve"), earned: css("--series-earned"),
    grid: css("--chart-grid"), axis: css("--chart-axis"), text: css("--chart-text"),
    surface: css("--fin-surface"),
  });

  function base(type, data, extra) {
    const c = colors();
    Chart.defaults.font.family = 'system-ui, -apple-system, "Segoe UI", sans-serif';
    Chart.defaults.color = c.text;
    const opts = {
      responsive: true, maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: { position: "top", align: "start", labels: { usePointStyle: true, boxWidth: 8, boxHeight: 8 } },
        tooltip: {
          callbacks: { label: (ctx) => ctx.raw === null ? null : `${ctx.dataset.label}: ${moneyExact(ctx.raw)}` },
        },
      },
      scales: {
        x: { grid: { display: false }, border: { color: c.axis }, ticks: { maxRotation: 0, autoSkipPadding: 12 } },
        y: { beginAtZero: true, grid: { color: c.grid }, border: { display: false },
             ticks: { callback: (v) => money(v), maxTicksLimit: 6 } },
      },
    };
    return { type, data, options: Object.assign(opts, extra || {}) };
  }

  function bars(canvasId, labels, series, extra) {
    const c = colors();
    const datasets = series.map((s) => ({
      label: s.label, data: s.data, backgroundColor: c[s.color] || s.color,
      borderRadius: 4, borderSkipped: "start", borderWidth: 0,
      maxBarThickness: 26, categoryPercentage: 0.7, barPercentage: 0.9,
      type: s.type || "bar", ...(s.type === "line" ? lineStyle(c[s.color] || s.color, s) : {}),
    }));
    const cfg = base("bar", { labels, datasets }, extra);
    if (series.length === 1) cfg.options.plugins.legend.display = false;
    return new Chart(document.getElementById(canvasId), cfg);
  }

  function lineStyle(color, s) {
    return {
      borderColor: color, backgroundColor: color, borderWidth: 2, pointRadius: s.points ? 3 : 0,
      pointHoverRadius: 5, pointBackgroundColor: color, tension: 0.25, borderDash: s.dash || [],
      fill: false, spanGaps: s.spanGaps || false,
    };
  }

  function lines(canvasId, labels, series, extra) {
    const c = colors();
    const datasets = series.map((s) => Object.assign({ label: s.label, data: s.data },
      lineStyle(c[s.color] || s.color, s),
      s.fillTo !== undefined ? { fill: s.fillTo, backgroundColor: (c[s.color] || s.color) + "22", borderWidth: 0, pointRadius: 0 } : {},
      s.hidden ? { hidden: true } : {}));
    const cfg = base("line", { labels, datasets }, extra);
    if (series.length === 1) cfg.options.plugins.legend.display = false;
    return new Chart(document.getElementById(canvasId), cfg);
  }

  function doughnut(canvasId, labels, values) {
    const c = colors();
    // Categorical palette in fixed order (never cycled; >8 categories are folded into "Other" by the page)
    const light = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"];
    const dark = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"];
    const pal = document.documentElement.getAttribute("data-bs-theme") === "dark" ? dark : light;
    return new Chart(document.getElementById(canvasId), {
      type: "doughnut",
      data: { labels, datasets: [{ data: values, backgroundColor: pal.slice(0, values.length), borderColor: c.surface, borderWidth: 2 }] },
      options: {
        responsive: true, maintainAspectRatio: false, cutout: "62%",
        plugins: {
          legend: { position: "right", labels: { usePointStyle: true, boxWidth: 8, boxHeight: 8 } },
          tooltip: { callbacks: { label: (ctx) => `${ctx.label}: ${moneyExact(ctx.raw)}` } },
        },
      },
    });
  }

  return { bars, lines, doughnut, money, moneyExact, colors };
})();
