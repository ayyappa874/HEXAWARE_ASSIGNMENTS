const state = {
  token: localStorage.getItem("agro_token") || "",
  user: null,
};

function toast(msg, isError = false) {
  const c = document.getElementById("toast-container");
  const el = document.createElement("div");
  el.className = "toast" + (isError ? " error" : "");
  el.textContent = msg;
  c.appendChild(el);
  setTimeout(() => el.remove(), 3500);
}

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (state.token) headers["Authorization"] = `Bearer ${state.token}`;
  const res = await fetch(path, { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

function renderTable(containerId, headers, rows) {
  const el = document.getElementById(containerId);
  if (!rows || rows.length === 0) {
    el.innerHTML = `<p class="muted">No records found.</p>`;
    return;
  }
  const thead = headers.map((h) => `<th>${h}</th>`).join("");
  const tbody = rows.map((r) => `<tr>${r.map((c) => `<td>${c ?? "-"}</td>`).join("")}</tr>`).join("");
  el.innerHTML = `<table><thead><tr>${thead}</tr></thead><tbody>${tbody}</tbody></table>`;
}

function showApp(user) {
  state.user = user;
  document.getElementById("auth-view").classList.add("hidden");
  document.getElementById("app-view").classList.remove("hidden");
  document.getElementById("user-name").textContent = user.full_name;
  document.getElementById("user-meta").textContent = `${user.user_code} • ${user.user_role}`;

  document.querySelectorAll(".nav-btn").forEach((btn) => {
    const roles = btn.dataset.roles;
    if (roles && !roles.split(",").includes(user.user_role)) {
      btn.classList.add("hidden");
    } else {
      btn.classList.remove("hidden");
    }
  });
  loadOverview();
  loadCatalog();
}

function showAuth() {
  state.token = "";
  state.user = null;
  localStorage.removeItem("agro_token");
  document.getElementById("app-view").classList.add("hidden");
  document.getElementById("auth-view").classList.remove("hidden");
}

async function loadOverview() {
  try {
    const [kpi, batches, produce, alerts, metrics] = await Promise.all([
      api("/api/overview"),
      api("/api/batches"),
      api("/api/produce"),
      api("/api/alerts").catch(() => ({ alerts: [], total_alerts: 0 })),
      api("/api/model/metrics").catch(() => ({})),
    ]);
    const items = [
      ["Farmers", kpi.total_farmers],
      ["Buyers", kpi.total_buyers],
      ["Produce", kpi.total_produce],
      ["Batches", kpi.total_batches],
      ["Orders", kpi.total_orders],
      ["Stock Avail", kpi.available_stock],
      ["Revenue (₹)", kpi.total_revenue],
    ];
    document.getElementById("kpi-grid").innerHTML = items
      .map(([k, v]) => `<div class="kpi-card"><div class="kpi-label">${k}</div><div class="kpi-value">${v}</div></div>`)
      .join("");

    const alertsCard = document.getElementById("alerts-card");
    if (alerts.alerts && alerts.alerts.length > 0) {
      alertsCard.classList.remove("hidden");
      document.getElementById("alerts-list").innerHTML = alerts.alerts
        .map((a) => `<div style="padding:8px 0;border-bottom:1px solid var(--border)"><span class="badge badge-${a.severity === "CRITICAL" ? "high" : "moderate"}">${a.severity}</span> ${a.message}</div>`)
        .join("");
    } else {
      alertsCard.classList.add("hidden");
    }

    const mmBox = document.getElementById("model-metrics-box");
    const fm = metrics.freshness_model;
    const dm = metrics.demand_model;
    mmBox.innerHTML = [
      fm ? `<div style="margin-bottom:10px"><strong>Freshness:</strong> ${fm.selected_model} (${fm.dataset_rows} rows) &mdash; R² <b>${fm.metrics.test_r2}</b>, MAE <b>${fm.metrics.test_mae}d</b>, RMSE <b>${fm.metrics.test_rmse}d</b></div>` : "",
      dm ? `<div><strong>7d Demand:</strong> ${dm.selected_model} (${dm.dataset_rows} rows) &mdash; R² <b>${dm.metrics.test_r2}</b>, MAE <b>${dm.metrics.test_mae} kg</b>, RMSE <b>${dm.metrics.test_rmse} kg</b></div>` : "",
    ].join("") || "<span class='muted'>Model cards not found.</span>";

    const batchOpts = batches.batches.map((b) => `<option value="${b.batch_id}">#${b.batch_id} – ${b.produce_name}</option>`).join("");
    document.getElementById("ai-batch-select").innerHTML = batchOpts;
    document.getElementById("oi-batch-select").innerHTML = batchOpts;
    document.getElementById("trace-batch-select").innerHTML = batchOpts;

    document.getElementById("rec-produce-select").innerHTML = produce.produce
      .map((p) => `<option value="${p.produce_id}">#${p.produce_id} – ${p.produce_name}</option>`)
      .join("");
  } catch (e) {
    toast(e.message, true);
  }
}

async function loadCatalog() {
  try {
    const [inv, prod, bat] = await Promise.all([api("/api/inventory"), api("/api/produce"), api("/api/batches")]);
    renderTable(
      "inventory-table",
      ["Inv ID", "Batch", "Produce", "Available", "Reserved", "Total"],
      inv.inventory.map((i) => [i.inventory_id, i.batch_id, i.produce_name, i.available_quantity, i.reserved_quantity, i.total_quantity])
    );
    renderTable(
      "produce-table",
      ["ID", "Farmer", "Name", "Category", "Unit"],
      prod.produce.map((p) => [p.produce_id, p.farmer_name || p.farmer_id, p.produce_name, p.category, p.unit])
    );
    renderTable(
      "batches-table",
      ["Batch", "Produce", "Harvested", "Qty", "Temp°C", "Hum%", "Quality", "Status", "Passport"],
      bat.batches.map((b) => [
        b.batch_id, b.produce_name, b.harvest_date, b.quantity, b.storage_temperature, b.humidity, b.initial_quality, b.batch_status,
        `<a class="chip" href="/trace/${b.batch_id}" target="_blank">QR / View</a>`,
      ])
    );
  } catch (e) {
    toast(e.message, true);
  }
}

async function loadOrders() {
  try {
    const [ord, del] = await Promise.all([api("/api/orders"), api("/api/deliveries")]);
    renderTable(
      "orders-table",
      ["Order", "Buyer", "Total (₹)", "Status", "Date"],
      ord.orders.map((o) => [o.order_id, o.buyer_name || o.buyer_id, o.total_amount, o.order_status, (o.order_date || "").slice(0, 10)])
    );
    document.getElementById("oi-order-select").innerHTML = ord.orders
      .map((o) => `<option value="${o.order_id}">Order #${o.order_id} (${o.order_status})</option>`)
      .join("");
    renderTable(
      "deliveries-table",
      ["Delivery", "Order", "Address", "Status", "Cost"],
      del.deliveries.map((d) => [d.delivery_id, d.order_id, d.delivery_address, d.delivery_status, d.transport_cost])
    );
  } catch (e) {
    toast(e.message, true);
  }
}

async function loadTrace() {
  try {
    const data = await api("/api/traceability");
    renderTable(
      "trace-table",
      ["Trace", "Batch", "Produce", "Event Type", "Location", "Timestamp", "Description"],
      data.events.map((e) => [e.trace_id, e.batch_id, e.produce_name, e.event_type, e.location, (e.event_timestamp || "").slice(0, 19).replace("T", " "), e.event_description])
    );
  } catch (e) {
    toast(e.message, true);
  }
}

async function loadAdmin() {
  try {
    const [pending, farmers, buyers] = await Promise.all([
      api("/api/admin/pending-users"),
      api("/api/farmers"),
      api("/api/buyers"),
    ]);
    renderTable(
      "pending-users-table",
      ["ID", "Code", "Name", "Email", "Role", "Action"],
      pending.users.map((u) => [
        u.user_id, u.user_code, u.full_name, u.email, u.user_role,
        `<button class="chip" onclick="approveUser(${u.user_id})">Approve</button> <button class="chip" onclick="rejectUser(${u.user_id})">Reject</button>`,
      ])
    );
    renderTable("farmers-table", ["ID", "Name", "Phone", "Address"], farmers.farmers.map((f) => [f.farmer_id, f.farmer_name, f.phone, f.address]));
    renderTable("buyers-table", ["ID", "Name", "Phone", "Address"], buyers.buyers.map((b) => [b.buyer_id, b.buyer_name, b.phone, b.address]));
  } catch (e) {
    toast(e.message, true);
  }
}

window.approveUser = async (userId) => {
  try {
    await api("/api/admin/approve-user", { method: "POST", body: JSON.stringify({ user_id: userId }) });
    toast("User approved");
    loadAdmin();
  } catch (e) {
    toast(e.message, true);
  }
};

window.rejectUser = async (userId) => {
  try {
    await api("/api/admin/reject-user", { method: "POST", body: JSON.stringify({ user_id: userId }) });
    toast("User rejected");
    loadAdmin();
  } catch (e) {
    toast(e.message, true);
  }
};

function renderBarChart(id, items, labelKey, valueKey) {
  const el = document.getElementById(id);
  const max = Math.max(1, ...items.map((x) => Number(x[valueKey] || 0)));
  el.innerHTML = items
    .map((x) => {
      const pct = Math.min(100, Math.round((Number(x[valueKey] || 0) / max) * 100));
      return `<div class="bar-row"><span>${x[labelKey]}</span><div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div><strong>${x[valueKey]}</strong></div>`;
    })
    .join("");
}

async function loadReports() {
  try {
    const r = await api("/api/reports");
    renderBarChart("r1-chart", r.r1_farmer_sales, "farmer_name", "total_revenue");
    renderTable(
      "r1-table",
      ["Farmer", "Produce", "Batches", "Units Sold", "Revenue (₹)"],
      r.r1_farmer_sales.map((x) => [x.farmer_name, x.produce_count, x.batch_count, x.total_quantity_sold, x.total_revenue])
    );
    renderBarChart("r3-chart", r.r3_produce_demand, "produce_name", "gross_sales_value");
    renderTable(
      "r3-table",
      ["Rank", "Produce", "Category", "Lines", "Units", "Gross Sales"],
      r.r3_produce_demand.map((x) => [x.demand_rank, x.produce_name, x.category, x.order_lines_count, x.total_units_ordered, x.gross_sales_value])
    );
    renderTable(
      "r2-table",
      ["Batch", "Produce", "Farmer", "Avail", "Reserved", "Util %", "Days Left", "Risk"],
      r.r2_inventory_risk.map((x) => [
        x.batch_id, x.produce_name, x.farmer_name, x.available_quantity, x.reserved_quantity, `${x.utilization_pct}%`,
        x.days_to_expiry ?? "-", `<span class="badge badge-${x.risk_level.toLowerCase()}">${x.risk_level}</span>`,
      ])
    );
  } catch (e) {
    toast(e.message, true);
  }
}

async function loadAudit() {
  try {
    const rec = document.getElementById("audit-search-record").value.trim();
    const q = rec ? `?record_id=${encodeURIComponent(rec)}` : "";
    const data = await api(`/api/audit${q}`);
    document.getElementById("audit-counts").innerHTML = data.counts
      .map((c) => `<div class="count-pill">${c.operation_name}<strong>${c.count}</strong></div>`)
      .join("") || `<span class="muted">No audit events yet.</span>`;
    renderTable(
      "audit-logs-table",
      ["Timestamp (UTC)", "Operation", "Record ID", "Performed By", "Details"],
      data.logs.map((l) => [(l.timestamp || "").slice(0, 19).replace("T", " "), l.operation_name, l.record_id, l.performed_by, JSON.stringify(l.details)])
    );
  } catch (e) {
    toast(e.message, true);
  }
}

// Event Wiring
document.getElementById("tab-signin").onclick = () => {
  document.getElementById("tab-signin").classList.add("active");
  document.getElementById("tab-signup").classList.remove("active");
  document.getElementById("login-form").classList.remove("hidden");
  document.getElementById("signup-form").classList.add("hidden");
};
document.getElementById("tab-signup").onclick = () => {
  document.getElementById("tab-signup").classList.add("active");
  document.getElementById("tab-signin").classList.remove("active");
  document.getElementById("signup-form").classList.remove("hidden");
  document.getElementById("login-form").classList.add("hidden");
};

document.querySelectorAll(".chip[data-fill]").forEach((btn) => {
  btn.onclick = () => {
    document.getElementById("login-identifier").value = btn.dataset.fill;
  };
});

document.getElementById("login-form").onsubmit = async (e) => {
  e.preventDefault();
  try {
    const res = await api("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({
        identifier: document.getElementById("login-identifier").value,
        password: document.getElementById("login-password").value,
      }),
    });
    state.token = res.token;
    localStorage.setItem("agro_token", res.token);
    toast(`Welcome, ${res.user.full_name}!`);
    showApp(res.user);
  } catch (err) {
    toast(err.message, true);
  }
};

document.getElementById("signup-form").onsubmit = async (e) => {
  e.preventDefault();
  try {
    await api("/api/auth/register", {
      method: "POST",
      body: JSON.stringify({
        user_code: document.getElementById("req-code").value,
        full_name: document.getElementById("req-name").value,
        email: document.getElementById("req-email").value,
        password: document.getElementById("req-password").value,
        user_role: document.getElementById("req-role").value,
      }),
    });
    toast("Account request submitted for Admin approval.");
    document.getElementById("tab-signin").click();
  } catch (err) {
    toast(err.message, true);
  }
};

document.getElementById("logout-btn").onclick = async () => {
  await api("/api/auth/logout", { method: "POST" }).catch(() => {});
  showAuth();
};

document.querySelectorAll(".nav-btn").forEach((btn) => {
  btn.onclick = () => {
    document.querySelectorAll(".nav-btn").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    const panel = btn.dataset.panel;
    document.getElementById(panel).classList.add("active");
    if (panel === "panel-overview") loadOverview();
    if (panel === "panel-catalog") loadCatalog();
    if (panel === "panel-orders") loadOrders();
    if (panel === "panel-trace") loadTrace();
    if (panel === "panel-admin") loadAdmin();
    if (panel === "panel-reports") loadReports();
    if (panel === "panel-audit") loadAudit();
  };
});

document.getElementById("btn-refresh-overview").onclick = loadOverview;
document.getElementById("btn-refresh-catalog").onclick = loadCatalog;
document.getElementById("btn-refresh-orders").onclick = loadOrders;
document.getElementById("btn-refresh-trace").onclick = loadTrace;
document.getElementById("btn-refresh-admin").onclick = loadAdmin;
document.getElementById("btn-refresh-reports").onclick = loadReports;
document.getElementById("btn-refresh-audit").onclick = loadAudit;

document.getElementById("btn-verify-audit").onclick = async () => {
  try {
    const v = await api("/api/audit/verify");
    const banner = document.getElementById("audit-verify-banner");
    banner.classList.remove("hidden");
    banner.style.background = v.valid ? "#f0fdf4" : "#fef2f2";
    banner.style.borderColor = v.valid ? "#86efac" : "#fca5a5";
    banner.innerHTML = v.valid
      ? `<strong>CHAIN INTACT:</strong> Verified ${v.checked_entries} hash-chained record(s) (${v.legacy_unchained_entries} legacy pre-chain).`
      : `<strong>TAMPER DETECTED:</strong> ${v.reason} (Record: ${v.tampered_record_id || "unknown"})`;
    toast(v.valid ? "Audit chain verified intact!" : "Tampering detected!", !v.valid);
  } catch (err) {
    toast(err.message, true);
  }
};

document.getElementById("fefo-form").onsubmit = async (e) => {
  e.preventDefault();
  try {
    const plan = await api("/api/fefo/allocate", {
      method: "POST",
      body: JSON.stringify({
        produce_keyword: document.getElementById("fefo-produce").value,
        requested_qty: Number(document.getElementById("fefo-qty").value),
        estimated_unit_price: Number(document.getElementById("fefo-price").value),
      }),
    });
    const box = document.getElementById("fefo-result");
    box.classList.remove("hidden");
    const lines = plan.allocations
      .map((a) => `Batch #${a.batch_id} (${a.produce_name}): take <b>${a.allocated_qty} kg</b> [${a.urgency}]`)
      .join("<br/>") || "No non-expired stock available.";
    box.innerHTML = `${lines}<hr class="divider"/>Fulfilled: <b>${plan.fulfilled_qty}/${plan.requested_qty} kg</b> | At-risk saved: <b>${plan.at_risk_stock_prioritized_kg} kg</b> (₹${plan.projected_waste_prevented_inr})`;
  } catch (err) {
    toast(err.message, true);
  }
};

document.getElementById("freshness-form").onsubmit = async (e) => {
  e.preventDefault();
  try {
    const res = await api("/api/freshness/predict", {
      method: "POST",
      body: JSON.stringify({
        produce_type: document.getElementById("ai-produce").value,
        harvest_age_days: Number(document.getElementById("ai-age").value),
        storage_temperature: Number(document.getElementById("ai-temp").value),
        humidity: Number(document.getElementById("ai-humidity").value),
        initial_quality: Number(document.getElementById("ai-quality").value),
      }),
    });
    const box = document.getElementById("ai-result");
    box.classList.remove("hidden");
    box.innerHTML = `<strong>${res.produce_type}</strong>: <b>${res.predicted_remaining_shelf_life_days} days</b> remaining shelf life &rarr; <span class="badge badge-${res.freshness_status.toLowerCase()}">${res.freshness_status}</span>`;
    document.getElementById("rec-days").value = res.predicted_remaining_shelf_life_days;
  } catch (err) {
    toast(err.message, true);
  }
};

document.getElementById("btn-predict-batch").onclick = async () => {
  try {
    const bid = document.getElementById("ai-batch-select").value;
    const res = await api(`/api/freshness/batch/${bid}`);
    const box = document.getElementById("ai-batch-result");
    box.classList.remove("hidden");
    box.innerHTML = `Batch #${res.batch_id} (<strong>${res.produce_name}</strong>): <b>${res.predicted_remaining_shelf_life_days} days</b> left (${res.harvest_age_days}d old) &rarr; <span class="badge badge-${res.freshness_status.toLowerCase()}">${res.freshness_status}</span>`;
  } catch (err) {
    toast(err.message, true);
  }
};

document.getElementById("price-rec-form").onsubmit = async (e) => {
  e.preventDefault();
  try {
    const res = await api("/api/prices/recommend", {
      method: "POST",
      body: JSON.stringify({
        produce_id: Number(document.getElementById("rec-produce-select").value),
        base_price: Number(document.getElementById("rec-base-price").value),
        remaining_shelf_life_days: Number(document.getElementById("rec-days").value),
      }),
    });
    toast(`Saved recommended price: ₹${res.recommendation.recommended_price}`);
  } catch (err) {
    toast(err.message, true);
  }
};

document.getElementById("order-item-form").onsubmit = async (e) => {
  e.preventDefault();
  try {
    const res = await api("/api/orders/items", {
      method: "POST",
      body: JSON.stringify({
        order_id: Number(document.getElementById("oi-order-select").value),
        batch_id: Number(document.getElementById("oi-batch-select").value),
        quantity: Number(document.getElementById("oi-qty").value),
        unit_price: Number(document.getElementById("oi-price").value),
      }),
    });
    toast(`Added Item #${res.item.item_id} (₹${res.item.subtotal})`);
    loadOrders();
    loadCatalog();
  } catch (err) {
    toast(err.message, true);
  }
};

document.getElementById("trace-form").onsubmit = async (e) => {
  e.preventDefault();
  try {
    await api("/api/traceability", {
      method: "POST",
      body: JSON.stringify({
        batch_id: Number(document.getElementById("trace-batch-select").value),
        event_type: document.getElementById("trace-type").value,
        location: document.getElementById("trace-location").value || null,
        event_description: document.getElementById("trace-desc").value || null,
      }),
    });
    toast("Traceability event logged");
    loadTrace();
  } catch (err) {
    toast(err.message, true);
  }
};

// Restore session on load
(async () => {
  if (!state.token) return;
  try {
    const res = await api("/api/me");
    showApp(res.user);
  } catch {
    showAuth();
  }
})();
