frappe.pages["growth-dashboard"].on_page_load = function (wrapper) {
  const page = frappe.ui.make_app_page({
    parent: wrapper,
    title: "Growth Dashboard",
    single_column: true,
  });

  page.main.html(`
    <div class="growth-dashboard">
      <!-- KPI Cards -->
      <div class="ge-kpi-row"></div>

      <!-- Charts Row -->
      <div class="ge-charts-row">
        <div class="ge-chart-card ge-chart-trend">
          <h3>30-Day Trend</h3>
          <canvas id="ge-trend-chart"></canvas>
        </div>
        <div class="ge-chart-card ge-chart-channels">
          <h3>Channel Mix</h3>
          <canvas id="ge-channel-chart"></canvas>
        </div>
      </div>

      <!-- Tables Row -->
      <div class="ge-tables-row">
        <div class="ge-table-card">
          <h3>Top Campaigns to Scale <span class="ge-badge ge-badge-green">ROAS > 5x</span></h3>
          <div id="ge-campaigns-table"></div>
        </div>
      </div>

      <div class="ge-tables-row">
        <div class="ge-table-card ge-half">
          <h3>Stock Alerts</h3>
          <div id="ge-stock-alerts"></div>
        </div>
        <div class="ge-table-card ge-half">
          <h3>Pending Briefs</h3>
          <div id="ge-pending-briefs"></div>
        </div>
      </div>
    </div>
  `);

  loadDashboard(page);
};

async function loadDashboard(page) {
  try {
    const [todayData, trendData, campaigns, stockAlerts, briefs] = await Promise.all([
      getTodayKPIs(),
      getTrendData(),
      getTopCampaigns(),
      getStockAlerts(),
      getPendingBriefs(),
    ]);

    renderKPIs(todayData);
    renderTrendChart(trendData);
    renderChannelChart(todayData);
    renderCampaignsTable(campaigns);
    renderStockAlerts(stockAlerts);
    renderBriefs(briefs);
  } catch (e) {
    console.error("Dashboard load error:", e);
    page.main.find(".ge-kpi-row").html(`
      <div class="ge-empty-state">
        <p>No data yet. Run the daily sync job to populate the dashboard.</p>
        <button class="btn btn-primary btn-sm" onclick="frappe.call({method:'growth_engine.jobs.daily_sync.run',callback:()=>location.reload()})">
          Run Sync Now
        </button>
      </div>
    `);
  }
}

async function getTodayKPIs() {
  const res = await frappe.call({
    method: "frappe.client.get_list",
    args: {
      doctype: "Daily Performance Snapshot",
      fields: ["*"],
      order_by: "date desc",
      limit_page_length: 2,
    },
  });
  return res.message || [];
}

async function getTrendData() {
  const res = await frappe.call({
    method: "frappe.client.get_list",
    args: {
      doctype: "Daily Performance Snapshot",
      fields: ["date", "shopify_orders", "shopify_revenue", "blended_roas", "total_spend_mad", "delivery_rate"],
      order_by: "date desc",
      limit_page_length: 30,
    },
  });
  return (res.message || []).reverse();
}

async function getTopCampaigns() {
  const res = await frappe.call({
    method: "frappe.client.get_list",
    args: {
      doctype: "Campaign Performance",
      fields: ["campaign_name", "platform", "spend_mad", "real_roas", "pixel_purchases", "real_deliveries", "scaling_status", "real_cpa_mad"],
      filters: { scaling_status: "Scale" },
      order_by: "real_roas desc",
      limit_page_length: 10,
    },
  });
  return res.message || [];
}

async function getStockAlerts() {
  const res = await frappe.call({
    method: "frappe.client.get_list",
    args: {
      doctype: "Stock Alert",
      fields: ["item_name", "vendor", "current_stock", "days_remaining", "priority", "alert_status"],
      filters: { alert_status: ["in", ["Open", "Acknowledged"]] },
      order_by: "days_remaining asc",
      limit_page_length: 10,
    },
  });
  return res.message || [];
}

async function getPendingBriefs() {
  const res = await frappe.call({
    method: "frappe.client.get_list",
    args: {
      doctype: "Scaling Brief",
      fields: ["name", "campaign_name", "platform", "current_roas", "recommended_spend_mad", "brief_status", "assigned_to"],
      filters: { brief_status: ["in", ["Draft", "In Review", "Approved"]] },
      order_by: "creation desc",
      limit_page_length: 10,
    },
  });
  return res.message || [];
}

function renderKPIs(data) {
  if (!data.length) return;
  const today = data[0];
  const yesterday = data[1] || {};

  const kpis = [
    { label: "Orders", value: today.shopify_orders || 0, prev: yesterday.shopify_orders, format: "int", icon: "shopping-cart" },
    { label: "Revenue (MAD)", value: today.shopify_revenue || 0, prev: yesterday.shopify_revenue, format: "currency" , icon: "dollar-sign"},
    { label: "Ad Spend (MAD)", value: today.total_spend_mad || 0, prev: yesterday.total_spend_mad, format: "currency", icon: "trending-up" },
    { label: "ROAS", value: today.blended_roas || 0, prev: yesterday.blended_roas, format: "float", icon: "bar-chart-2" },
    { label: "CPA (MAD)", value: today.meta_cpa_mad || 0, prev: yesterday.meta_cpa_mad, format: "currency", icon: "target", invert: true },
    { label: "Delivery Rate", value: today.delivery_rate || 0, prev: yesterday.delivery_rate, format: "percent", icon: "truck" },
  ];

  const html = kpis.map((kpi) => {
    const change = kpi.prev ? ((kpi.value - kpi.prev) / kpi.prev) * 100 : 0;
    const isGood = kpi.invert ? change < 0 : change > 0;
    const changeClass = change === 0 ? "" : isGood ? "ge-change-up" : "ge-change-down";
    const arrow = change > 0 ? "↑" : change < 0 ? "↓" : "";
    let displayValue = kpi.value;
    if (kpi.format === "currency") displayValue = Math.round(kpi.value).toLocaleString();
    else if (kpi.format === "float") displayValue = kpi.value.toFixed(2) + "x";
    else if (kpi.format === "percent") displayValue = kpi.value.toFixed(1) + "%";
    else displayValue = Math.round(kpi.value).toLocaleString();

    return `
      <div class="ge-kpi-card">
        <div class="ge-kpi-label">${kpi.label}</div>
        <div class="ge-kpi-value">${displayValue}</div>
        <div class="ge-kpi-change ${changeClass}">${arrow} ${Math.abs(change).toFixed(1)}%</div>
      </div>
    `;
  }).join("");

  $(".ge-kpi-row").html(html);
}

function renderTrendChart(data) {
  if (!data.length) return;
  const ctx = document.getElementById("ge-trend-chart");
  if (!ctx) return;

  new Chart(ctx, {
    type: "line",
    data: {
      labels: data.map((d) => d.date),
      datasets: [
        {
          label: "Revenue (MAD)",
          data: data.map((d) => d.shopify_revenue),
          borderColor: "#1a73e8",
          backgroundColor: "rgba(26,115,232,0.1)",
          fill: true,
          yAxisID: "y",
        },
        {
          label: "ROAS",
          data: data.map((d) => d.blended_roas),
          borderColor: "#34a853",
          borderDash: [5, 5],
          fill: false,
          yAxisID: "y1",
        },
      ],
    },
    options: {
      responsive: true,
      interaction: { mode: "index", intersect: false },
      scales: {
        y: { position: "left", title: { display: true, text: "Revenue (MAD)" } },
        y1: { position: "right", title: { display: true, text: "ROAS" }, grid: { drawOnChartArea: false } },
      },
    },
  });
}

function renderChannelChart(data) {
  if (!data.length) return;
  const today = data[0];
  const ctx = document.getElementById("ge-channel-chart");
  if (!ctx) return;

  new Chart(ctx, {
    type: "doughnut",
    data: {
      labels: ["Meta Ads", "TikTok Ads", "Google Ads"],
      datasets: [{
        data: [today.meta_spend_mad || 0, today.tiktok_spend_mad || 0, today.google_spend_mad || 0],
        backgroundColor: ["#1877f2", "#000000", "#4285f4"],
      }],
    },
    options: { responsive: true },
  });
}

function renderCampaignsTable(data) {
  if (!data.length) {
    $("#ge-campaigns-table").html("<p class='text-muted'>No campaigns qualifying for scaling yet.</p>");
    return;
  }

  const rows = data.map((c) => `
    <tr>
      <td><span class="ge-platform-badge ge-platform-${c.platform.toLowerCase()}">${c.platform}</span></td>
      <td>${c.campaign_name}</td>
      <td>${Math.round(c.spend_mad || 0).toLocaleString()}</td>
      <td><strong>${(c.real_roas || 0).toFixed(1)}x</strong></td>
      <td>${c.pixel_purchases || 0}</td>
      <td>${Math.round(c.real_cpa_mad || 0)}</td>
      <td><span class="ge-status ge-status-scale">Scale</span></td>
    </tr>
  `).join("");

  $("#ge-campaigns-table").html(`
    <table class="table table-sm ge-table">
      <thead><tr><th>Platform</th><th>Campaign</th><th>Spend (MAD)</th><th>ROAS</th><th>Purchases</th><th>CPA</th><th>Status</th></tr></thead>
      <tbody>${rows}</tbody>
    </table>
  `);
}

function renderStockAlerts(data) {
  if (!data.length) {
    $("#ge-stock-alerts").html("<p class='text-muted'>No stock alerts.</p>");
    return;
  }
  const rows = data.map((a) => `
    <tr>
      <td><span class="ge-priority ge-priority-${a.priority.toLowerCase()}">${a.priority}</span></td>
      <td>${a.item_name}</td>
      <td>${a.current_stock}</td>
      <td>${(a.days_remaining || 0).toFixed(1)}d</td>
    </tr>
  `).join("");

  $("#ge-stock-alerts").html(`
    <table class="table table-sm ge-table">
      <thead><tr><th>Priority</th><th>Product</th><th>Stock</th><th>Days Left</th></tr></thead>
      <tbody>${rows}</tbody>
    </table>
  `);
}

function renderBriefs(data) {
  if (!data.length) {
    $("#ge-pending-briefs").html("<p class='text-muted'>No pending briefs.</p>");
    return;
  }
  const rows = data.map((b) => `
    <tr>
      <td><a href="/app/scaling-brief/${b.name}">${b.name}</a></td>
      <td>${b.campaign_name || ""}</td>
      <td>${(b.current_roas || 0).toFixed(1)}x</td>
      <td><span class="ge-status ge-status-${b.brief_status.toLowerCase().replace(/ /g,'-')}">${b.brief_status}</span></td>
    </tr>
  `).join("");

  $("#ge-pending-briefs").html(`
    <table class="table table-sm ge-table">
      <thead><tr><th>Brief</th><th>Campaign</th><th>ROAS</th><th>Status</th></tr></thead>
      <tbody>${rows}</tbody>
    </table>
  `);
}
