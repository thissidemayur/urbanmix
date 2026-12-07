/**
 * Dashboard charts (Chart.js 4, vendored). Data arrives through Django's json_script
 * (<script id="dashboard-data" type="application/json">), so nothing is built by
 * string concatenation. Colours are read from the CSS variables, so the charts
 * follow the light / dark theme.
 */
(function () {
  'use strict';
  if (typeof Chart === 'undefined') { return; }
  var dataEl = document.getElementById('dashboard-data');
  if (!dataEl) { return; }
  var data = JSON.parse(dataEl.textContent);
  var charts = [];
  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function css(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  }
  function fmt(n) { return Number(n).toLocaleString('en-US', { maximumFractionDigits: 1 }); }

  function build() {
    charts.forEach(function (c) { c.destroy(); });
    charts = [];

    var ink2 = css('--ink-2'), ink3 = css('--ink-3'), line = css('--line'), surface = css('--surface');
    var useColor = { parking: css('--parking'), commercial: css('--commercial'), residential: css('--residential') };
    var palette = [css('--primary'), css('--commercial'), css('--residential'), css('--parking'),
      css('--ev'), css('--accent'), css('--warning'), css('--danger'), ink3, css('--ink'), css('--line-2')];

    Chart.defaults.font.family = "'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif";
    Chart.defaults.font.size = 12;
    Chart.defaults.color = ink2;
    Chart.defaults.animation = reduceMotion ? false : { duration: 700 };

    var legend = { position: 'bottom', labels: { usePointStyle: true, boxWidth: 8, padding: 14, color: ink2 } };
    var tip = {
      backgroundColor: css('--ink'), titleColor: css('--surface'), bodyColor: css('--surface'),
      padding: 10, cornerRadius: 8, displayColors: true
    };

    var floorsEl = document.getElementById('chart-floors');
    if (floorsEl) {
      charts.push(new Chart(floorsEl, {
        type: 'bar',
        data: {
          labels: data.floors.labels,
          datasets: [{
            label: 'Modelled area (m²)',
            data: data.floors.areas,
            backgroundColor: data.floors.use.map(function (u) { return useColor[u] || palette[0]; }),
            borderRadius: 6, borderSkipped: false, maxBarThickness: 36
          }]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          plugins: { legend: { display: false }, tooltip: Object.assign({}, tip, {
            callbacks: { title: function (i) { return 'Floor ' + i[0].label; }, label: function (c) { return fmt(c.raw) + ' m²'; } }
          }) },
          scales: {
            x: { grid: { display: false }, ticks: { color: ink2 }, border: { color: line } },
            y: { beginAtZero: true, grid: { color: line }, border: { display: false }, ticks: { color: ink3, callback: fmt } }
          }
        }
      }));
    }

    function doughnut(id, labels, values, colors, unit) {
      var el = document.getElementById(id);
      if (!el) { return; }
      charts.push(new Chart(el, {
        type: 'doughnut',
        data: { labels: labels, datasets: [{ data: values, backgroundColor: colors, borderColor: surface, borderWidth: 2 }] },
        options: {
          responsive: true, maintainAspectRatio: false, cutout: '64%',
          plugins: { legend: legend, tooltip: Object.assign({}, tip, {
            callbacks: { label: function (c) {
              var total = c.dataset.data.reduce(function (a, b) { return a + b; }, 0);
              var pct = total ? (c.raw / total * 100).toFixed(1) : '0.0';
              return ' ' + c.label + ': ' + fmt(c.raw) + unit + ' (' + pct + '%)';
            } }
          }) }
        }
      }));
    }

    doughnut('chart-kinds', data.kinds.labels, data.kinds.areas, palette, ' m²');
    doughnut('chart-chargers', data.chargers.labels, data.chargers.values,
      [css('--ev'), css('--warning'), css('--danger')], '');
  }

  build();
  document.addEventListener('portal:themechange', build);
})();
