/* ==========================================================================
   NetGuard – Paneli (Dashboard)
   Merr gjendjen nga /api/status çdo 3 sekonda dhe e vizaton në ekran.
   Butonat "Simulo problem" thërrasin /api/simulo.
   ========================================================================== */

(function () {
  const root = document.getElementById("dashboard");
  if (!root) return;

  const locationId = Number(root.dataset.location);
  const POLL_MS = 3000;
  let lastAlertId = null;   // për të dalluar lajmërimet e reja
  let speedChart = null;

  const $ = (id) => document.getElementById(id);

  // ---------- Vizatimi ----------

  function renderKpis(data) {
    const net = data.internet;
    $("kpi-internet").className = "card kpi " + (net.online ? "is-ok" : "is-critical");
    $("internet-state").innerHTML = net.online ? "Online" : "Offline";
    $("internet-sub").textContent = net.online
      ? `Ping ${net.ping} ms`
      : (net.power_on ? "Pa lidhje nga ISP-ja" : "Pa rrymë · NetGuard në bateri rezervë");

    $("speed-down").textContent = net.online ? net.speed_down.toFixed(1).replace(".", ",") : "0,0";
    $("speed-sub").textContent = net.online
      ? `Ngarkim ${net.speed_up.toFixed(1).replace(".", ",")} Mbps`
      : "Nuk ka trafik";

    $("uptime").textContent = fmtPct(data.uptime);

    const c = data.counts;
    $("device-count").textContent = `${c.online} / ${data.devices.length}`;
    const parts = [];
    if (c.warning) parts.push(`${c.warning} me paralajmërim`);
    if (c.offline) parts.push(`${c.offline} jashtë funksionit`);
    $("device-sub").textContent = parts.length ? parts.join(" · ") : "Të gjitha pajisjet punojnë";
  }

  function renderDiagnosis(d) {
    $("diagnosis").className = "card diagnosis level-" + d.level;
    $("diag-icon").innerHTML = icon(d.icon);
    $("diag-title").textContent = d.title;
    $("diag-text").textContent = d.text;
  }

  function renderDevices(devices) {
    $("device-grid").innerHTML = devices.map((d) => `
      <div class="device status-${esc(d.status)}">
        <div class="device-top">
          <span class="icon-box">${icon(d.icon)}</span>
          <div>
            <div class="device-name">${esc(d.name)}</div>
            <div class="device-ip">${esc(d.ip)}</div>
          </div>
        </div>
        <div class="device-status">
          <span class="badge badge-${esc(d.status)}"><span class="status-dot"></span>${esc(d.status_label)}</span>
          <span class="device-latency">${d.latency != null ? d.latency + " ms" : "—"}</span>
        </div>
        <div class="device-note">${esc(d.note)}</div>
        <div class="device-seen">${icon("clock")} Parë së fundi: ${esc(d.last_seen)}</div>
      </div>`).join("");
  }

  function renderEvents(alerts) {
    const list = $("event-list");
    if (!alerts.length) {
      list.innerHTML = '<li class="muted">Nuk ka ngjarje.</li>';
      return;
    }
    list.innerHTML = alerts.map((a) => `
      <li>
        <span class="dot dot-${a.active ? esc(a.severity) : "ok"}"></span>
        <div class="ev-body">
          <div class="ev-title">${esc(a.title)}</div>
          <div class="ev-meta">${esc(a.start_full)} · ${a.active ? "aktiv · " : ""}${esc(a.duration)}</div>
        </div>
        <span class="badge cause-${esc(a.cause)}">${icon(a.cause_icon)}${esc(a.cause_label)}</span>
      </li>`).join("");
  }

  function renderChart(history) {
    if (!window.Chart) return;
    if (!speedChart) {
      const ctx = $("speedChart").getContext("2d");
      const grad = ctx.createLinearGradient(0, 0, 0, 180);
      grad.addColorStop(0, "rgba(35, 80, 200, .18)");
      grad.addColorStop(1, "rgba(35, 80, 200, 0)");
      Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
      Chart.defaults.color = "#6b7280";
      speedChart = new Chart(ctx, {
        type: "line",
        data: { labels: history.labels, datasets: [{
          data: history.values, borderColor: "#2350c8", backgroundColor: grad, fill: true,
          borderWidth: 2, pointRadius: 0, tension: .3, stepped: false,
        }] },
        options: {
          maintainAspectRatio: false, animation: false,
          plugins: { legend: { display: false }, tooltip: { callbacks: { label: (c) => ` ${c.raw} Mbps` } } },
          scales: {
            x: { grid: { display: false }, ticks: { maxTicksLimit: 7, maxRotation: 0 } },
            y: { beginAtZero: true, grid: { color: "#eef0f3" }, ticks: { maxTicksLimit: 5 } },
          },
        },
      });
    } else {
      speedChart.data.labels = history.labels;
      speedChart.data.datasets[0].data = history.values;
      speedChart.update("none");
    }
  }

  function updateSidebarCount(n) {
    const badge = document.getElementById("sb-count");
    if (badge) { badge.textContent = n; badge.classList.toggle("hidden", !n); }
  }

  function render(data) {
    renderKpis(data);
    renderDiagnosis(data.diagnosis);
    renderDevices(data.devices);
    renderEvents(data.recent_alerts);
    renderChart(data.speed_history);
    updateSidebarCount(data.open_alerts.length);
  }

  // ---------- Përditësimi live ----------

  async function refresh() {
    try {
      const res = await fetch(`/api/status?lokacioni=${locationId}`);
      const data = await res.json();
      // Lajmërim i ri (p.sh. nga një tab tjetër) -> shfaq njoftimin
      if (lastAlertId !== null && data.latest_alert_id > lastAlertId) {
        data.recent_alerts
          .filter((a) => a.id > lastAlertId && a.active)
          .forEach((a) => showToast({ severity: a.severity, title: a.title, message: a.message }));
      }
      lastAlertId = data.latest_alert_id;
      render(data);
    } catch (err) {
      console.warn("NetGuard: serveri nuk u përgjigj", err);
    }
  }

  async function simulate(scenario, button) {
    button.disabled = true;
    try {
      const res = await fetch("/api/simulo", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ lokacioni: locationId, scenario }),
      });
      const data = await res.json();
      lastAlertId = data.status.latest_alert_id;   // mos e shfaq dy herë
      render(data.status);
      showToast(data.notification);
    } finally {
      button.disabled = false;
    }
  }

  document.querySelectorAll("[data-scenario]").forEach((btn) => {
    btn.addEventListener("click", () => simulate(btn.dataset.scenario, btn));
  });

  // Gjendja fillestare nga serveri, pastaj përditësim çdo 3 sekonda
  const initial = JSON.parse(document.getElementById("initial-status").textContent);
  lastAlertId = initial.latest_alert_id;
  render(initial);
  setInterval(refresh, POLL_MS);
})();
