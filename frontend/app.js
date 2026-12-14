let state = {
  products: [],
  subscriptions: [],
  activeTab: "products",
  search: "",
  statusFilter: "all",
};

function showToast(msg) {
  const toast = document.getElementById("toast");
  toast.textContent = msg;
  toast.classList.remove("hidden");
  setTimeout(() => toast.classList.add("hidden"), 3200);
}

function formatBadgeText(status, daysLeft, suffix = "left") {
  if (status === "none" || daysLeft === null || daysLeft === undefined) return "No Expiry";
  if (daysLeft < 0) return `Expired ${Math.abs(daysLeft)}d ago`;
  if (daysLeft === 0) return "Expires Today";
  return `${daysLeft}d ${suffix}`;
}

function computeWarrantyProgress(purchaseDateStr, expiryDateStr, status) {
  if (status === "expired") return 100;
  if (!purchaseDateStr || !expiryDateStr) return 0;
  const start = new Date(purchaseDateStr).getTime();
  const end = new Date(expiryDateStr).getTime();
  const now = Date.now();
  if (end <= start) return 100;
  const pct = Math.round(((now - start) / (end - start)) * 100);
  return Math.max(4, Math.min(100, pct));
}

async function loadDashboard() {
  try {
    const res = await fetch("/api/dashboard");
    const data = await res.json();

    state.products = data.products || [];
    state.subscriptions = data.subscriptions || [];

    document.getElementById("tabCountProducts").textContent = state.products.length;
    document.getElementById("tabCountSubs").textContent = state.subscriptions.length;

    const dot = document.getElementById("apiKeyDot");
    dot.className = `status-dot ${data.has_api_key ? "dot-ok" : "dot-warn"}`;

    document.getElementById("statTotalProducts").textContent = data.stats.total_products;
    document.getElementById("statProductValue").textContent = `INR ${data.stats.total_product_value.toLocaleString()}`;
    document.getElementById("statExpiringSoon").textContent = data.stats.expiring_soon_count;
    document.getElementById("statMonthlySubs").textContent = `INR ${data.stats.monthly_sub_spend.toLocaleString()}`;

    const banner = document.getElementById("urgentBanner");
    const urgentList = document.getElementById("urgentList");
    if (data.alerts && data.alerts.length > 0) {
      urgentList.innerHTML = data.alerts
        .map((a) => `<span class="urgent-chip">${escapeHtml(a)}</span>`)
        .join("");
      banner.classList.remove("hidden");
    } else {
      banner.classList.add("hidden");
    }

    renderActiveTab();
  } catch (err) {
    showToast("Failed to load dashboard data.");
  }
}

function renderActiveTab() {
  const prodGrid = document.getElementById("tabProducts");
  const subGrid = document.getElementById("tabSubscriptions");

  if (state.activeTab === "products") {
    prodGrid.classList.remove("hidden");
    subGrid.classList.add("hidden");
    renderProducts(prodGrid);
  } else {
    subGrid.classList.remove("hidden");
    prodGrid.classList.add("hidden");
    renderSubscriptions(subGrid);
  }
}

function renderProducts(container) {
  const q = state.search.toLowerCase();
  const filtered = state.products.filter((p) => {
    const matchesSearch =
      p.name.toLowerCase().includes(q) ||
      (p.vendor || "").toLowerCase().includes(q) ||
      (p.serial_number || "").toLowerCase().includes(q) ||
      (p.category || "").toLowerCase().includes(q);
    const matchesStatus =
      state.statusFilter === "all" || p.warranty_status === state.statusFilter;
    return matchesSearch && matchesStatus;
  });

  if (filtered.length === 0) {
    container.innerHTML = `
      <div class="empty-state">
        <div class="empty-icon">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
          </svg>
        </div>
        <h3>No products in your vault yet</h3>
        <p>Drop a receipt photo or PDF invoice to automatically log warranties and return windows.</p>
        <button class="btn btn-primary" onclick="openAddModal()">+ Add Your First Product</button>
      </div>`;
    return;
  }

  container.innerHTML = filtered
    .map((p) => {
      const badgeText = formatBadgeText(p.warranty_status, p.warranty_days_left);
      const returnText =
        p.return_days_left !== null && p.return_days_left >= 0
          ? `${p.return_days_left}d left (${p.return_deadline})`
          : `Ended (${p.return_deadline || "-"})`;
      const pct = computeWarrantyProgress(p.purchase_date, p.warranty_expiry, p.warranty_status);

      return `
      <div class="item-card">
        <div>
          <div class="card-accent accent-${p.warranty_status}"></div>
          <div class="card-body">
            <div class="card-top">
              <div>
                <div class="card-title">${escapeHtml(p.name)}</div>
                <div class="card-meta">${escapeHtml(p.category)} • ${escapeHtml(p.vendor || "Direct Purchase")}</div>
              </div>
              <span class="badge badge-${p.warranty_status}">${badgeText}</span>
            </div>

            ${
              p.warranty_expiry
                ? `<div class="progress-wrap">
                    <div class="progress-track">
                      <div class="progress-fill fill-${p.warranty_status}" style="width:${pct}%"></div>
                    </div>
                   </div>`
                : ""
            }

            <div class="card-details">
              <div class="detail-item">
                <span>Price Paid</span>
                <strong>${escapeHtml(p.currency)} ${Number(p.price).toLocaleString()}</strong>
              </div>
              <div class="detail-item">
                <span>Purchased On</span>
                <strong>${escapeHtml(p.purchase_date)}</strong>
              </div>
              <div class="detail-item">
                <span>Warranty Until</span>
                <strong>${escapeHtml(p.warranty_expiry || "No Warranty")}</strong>
              </div>
              <div class="detail-item">
                <span>Return Window</span>
                <strong>${escapeHtml(returnText)}</strong>
              </div>
              ${
                p.serial_number
                  ? `<div class="detail-item" style="grid-column:1/-1;">
                      <span>Serial / Model No.</span>
                      <strong>${escapeHtml(p.serial_number)}</strong>
                     </div>`
                  : ""
              }
            </div>
          </div>
        </div>

        <div class="card-actions">
          ${
            p.receipt_path
              ? `<button class="btn btn-secondary btn-sm" onclick="openReceipt(${p.id})">
                  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
                  Receipt
                 </button>`
              : ""
          }
          <button class="btn btn-primary btn-sm" onclick="generateClaimPdf(${p.id})">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
            Claim PDF
          </button>
          <button class="btn btn-danger-outline btn-sm" onclick="deleteProduct(${p.id})">Delete</button>
        </div>
      </div>`;
    })
    .join("");
}

function renderSubscriptions(container) {
  const q = state.search.toLowerCase();
  const filtered = state.subscriptions.filter((s) => {
    const matchesSearch =
      s.service_name.toLowerCase().includes(q) ||
      (s.billing_cycle || "").toLowerCase().includes(q);
    const matchesStatus =
      state.statusFilter === "all" || s.renewal_status === state.statusFilter;
    return matchesSearch && matchesStatus;
  });

  if (filtered.length === 0) {
    container.innerHTML = `
      <div class="empty-state">
        <div class="empty-icon">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <rect x="2" y="5" width="20" height="14" rx="2"/><line x1="2" y1="10" x2="22" y2="10"/>
          </svg>
        </div>
        <h3>No subscriptions or free trials tracked</h3>
        <p>Log your recurring bills and trials so ShelfLife warns you before automatic renewals.</p>
        <button class="btn btn-primary" onclick="openAddModal('subscription')">+ Add Subscription or Trial</button>
      </div>`;
    return;
  }

  container.innerHTML = filtered
    .map((s) => {
      const badgeText = formatBadgeText(
        s.renewal_status,
        s.days_left,
        s.is_free_trial ? "trial left" : "to renewal"
      );

      return `
      <div class="item-card">
        <div>
          <div class="card-accent accent-${s.renewal_status}"></div>
          <div class="card-body">
            <div class="card-top">
              <div>
                <div class="card-title">
                  ${escapeHtml(s.service_name)}
                  ${s.is_free_trial ? `<span class="badge badge-trial" style="margin-left:6px;">Free Trial</span>` : ""}
                </div>
                <div class="card-meta">${escapeHtml(s.billing_cycle)} Billing</div>
              </div>
              <span class="badge badge-${s.renewal_status}">${badgeText}</span>
            </div>

            <div class="card-details">
              <div class="detail-item">
                <span>Amount</span>
                <strong>${escapeHtml(s.currency)} ${Number(s.amount).toLocaleString()}</strong>
              </div>
              <div class="detail-item">
                <span>Next Renewal Date</span>
                <strong>${escapeHtml(s.next_renewal_date)}</strong>
              </div>
              ${
                s.notes
                  ? `<div class="detail-item" style="grid-column:1/-1;">
                      <span>Notes</span>
                      <strong>${escapeHtml(s.notes)}</strong>
                     </div>`
                  : ""
              }
            </div>
          </div>
        </div>

        <div class="card-actions">
          <button class="btn btn-secondary btn-sm" onclick="renewSub(${s.id})">Mark Renewed</button>
          <button class="btn btn-danger-outline btn-sm" onclick="deleteSub(${s.id})">Delete</button>
        </div>
      </div>`;
    })
    .join("");
}

/* Modal & Form Controls */
function openAddModal(defaultType = "product") {
  const today = new Date().toISOString().split("T")[0];
  document.getElementById("prodDate").value = today;
  document.getElementById("subRenewalDate").value = today;
  document.getElementById("scanStatus").classList.add("hidden");
  switchEntryType(defaultType);
  document.getElementById("addModal").classList.remove("hidden");
}

function closeAddModal() {
  document.getElementById("addModal").classList.add("hidden");
  document.getElementById("productForm").reset();
  document.getElementById("subscriptionForm").reset();
  document.getElementById("prodReceiptPath").value = "";
}

function switchEntryType(type) {
  document.querySelectorAll(".switch-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.entry === type);
  });
  if (type === "product") {
    document.getElementById("productForm").classList.remove("hidden");
    document.getElementById("subscriptionForm").classList.add("hidden");
  } else {
    document.getElementById("subscriptionForm").classList.remove("hidden");
    document.getElementById("productForm").classList.add("hidden");
  }
}

function closeSettingsModal() {
  document.getElementById("settingsModal").classList.add("hidden");
}

/* AI Receipt Drag & Drop */
async function handleReceiptUpload(file) {
  if (!file) return;
  const statusEl = document.getElementById("scanStatus");
  statusEl.textContent = "Scanning receipt with Gemini AI...";
  statusEl.classList.remove("hidden");

  const formData = new FormData();
  formData.append("file", file);

  try {
    const res = await fetch("/api/receipts/scan", {
      method: "POST",
      body: formData,
    });
    const result = await res.json();

    if (result.status === "success" && result.data) {
      const d = result.data;
      if (d.item_type === "subscription") {
        switchEntryType("subscription");
        document.getElementById("subName").value = d.name || "";
        document.getElementById("subAmount").value = d.price || 0;
        document.getElementById("subCurrency").value = d.currency || "INR";
        document.getElementById("subCycle").value = d.billing_cycle || "Monthly";
        document.getElementById("subRenewalDate").value = d.purchase_date || "";
        document.getElementById("subFreeTrial").checked = Boolean(d.is_free_trial);
      } else {
        switchEntryType("product");
        document.getElementById("prodName").value = d.name || "";
        document.getElementById("prodCategory").value = d.category || "Electronics";
        document.getElementById("prodVendor").value = d.vendor || "";
        document.getElementById("prodDate").value = d.purchase_date || "";
        document.getElementById("prodPrice").value = d.price || 0;
        document.getElementById("prodCurrency").value = d.currency || "INR";
        document.getElementById("prodWarrantyMonths").value = d.warranty_months ?? 12;
        document.getElementById("prodSerial").value = d.serial_number || "";
        document.getElementById("prodReceiptPath").value = d.receipt_path || "";

        if (d.purchase_date && d.return_window_days) {
          const dt = new Date(d.purchase_date);
          dt.setDate(dt.getDate() + Number(d.return_window_days));
          document.getElementById("prodReturnDeadline").value = dt.toISOString().split("T")[0];
        }
      }
      statusEl.textContent = "Receipt extracted! Review details below and click Save.";
    } else {
      if (result.data && result.data.receipt_path) {
        document.getElementById("prodReceiptPath").value = result.data.receipt_path;
      }
      statusEl.textContent = `Receipt saved, but AI auto-fill skipped: ${result.error || "Check API key"}`;
    }
  } catch (err) {
    statusEl.textContent = "Upload failed. You can still enter details manually.";
  }
}

/* API Actions */
async function generateClaimPdf(id) {
  showToast("Generating Warranty Claim PDF...");
  const res = await fetch(`/api/products/${id}/claim-pdf`, { method: "POST" });
  if (res.ok) {
    showToast("Claim PDF generated and opened!");
  } else {
    showToast("Could not generate Claim PDF.");
  }
}

async function openReceipt(id) {
  const res = await fetch(`/api/receipts/open/${id}`);
  if (!res.ok) showToast("Could not open receipt file.");
}

async function deleteProduct(id) {
  if (!confirm("Delete this product record?")) return;
  await fetch(`/api/products/${id}`, { method: "DELETE" });
  showToast("Product deleted.");
  loadDashboard();
}

async function renewSub(id) {
  await fetch(`/api/subscriptions/${id}/renew`, { method: "POST" });
  showToast("Subscription advanced to next billing cycle!");
  loadDashboard();
}

async function deleteSub(id) {
  if (!confirm("Delete this subscription?")) return;
  await fetch(`/api/subscriptions/${id}`, { method: "DELETE" });
  showToast("Subscription deleted.");
  loadDashboard();
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

/* Event Listeners */
document.addEventListener("DOMContentLoaded", () => {
  loadDashboard();

  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.activeTab = btn.dataset.tab;
      renderActiveTab();
    });
  });

  document.getElementById("searchInput").addEventListener("input", (e) => {
    state.search = e.target.value;
    renderActiveTab();
  });

  document.getElementById("statusFilter").addEventListener("change", (e) => {
    state.statusFilter = e.target.value;
    renderActiveTab();
  });

  document.getElementById("btnOpenAddModal").addEventListener("click", () => openAddModal("product"));
  document.getElementById("btnCloseAddModal").addEventListener("click", closeAddModal);

  document.querySelectorAll(".switch-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchEntryType(btn.dataset.entry));
  });

  const dropZone = document.getElementById("dropZone");
  const fileInput = document.getElementById("receiptFileInput");
  dropZone.addEventListener("click", () => fileInput.click());
  fileInput.addEventListener("change", (e) => handleReceiptUpload(e.target.files[0]));
  dropZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropZone.classList.add("dragover");
  });
  dropZone.addEventListener("dragleave", () => dropZone.classList.remove("dragover"));
  dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.classList.remove("dragover");
    handleReceiptUpload(e.dataTransfer.files[0]);
  });

  document.getElementById("productForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      name: document.getElementById("prodName").value,
      category: document.getElementById("prodCategory").value,
      vendor: document.getElementById("prodVendor").value,
      purchase_date: document.getElementById("prodDate").value,
      price: parseFloat(document.getElementById("prodPrice").value) || 0,
      currency: document.getElementById("prodCurrency").value || "INR",
      warranty_months: parseInt(document.getElementById("prodWarrantyMonths").value, 10) || 0,
      return_deadline: document.getElementById("prodReturnDeadline").value || null,
      serial_number: document.getElementById("prodSerial").value,
      receipt_path: document.getElementById("prodReceiptPath").value,
      notes: document.getElementById("prodNotes").value,
    };
    const res = await fetch("/api/products", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (res.ok) {
      closeAddModal();
      showToast("Product saved to ShelfLife!");
      loadDashboard();
    }
  });

  document.getElementById("subscriptionForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      service_name: document.getElementById("subName").value,
      billing_cycle: document.getElementById("subCycle").value,
      amount: parseFloat(document.getElementById("subAmount").value) || 0,
      currency: document.getElementById("subCurrency").value || "INR",
      next_renewal_date: document.getElementById("subRenewalDate").value,
      is_free_trial: document.getElementById("subFreeTrial").checked,
      notes: document.getElementById("subNotes").value,
    };
    const res = await fetch("/api/subscriptions", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (res.ok) {
      closeAddModal();
      showToast("Subscription saved!");
      loadDashboard();
    }
  });

  document.getElementById("btnSettings").addEventListener("click", () => {
    document.getElementById("settingsModal").classList.remove("hidden");
  });
  document.getElementById("btnCloseSettings").addEventListener("click", closeSettingsModal);

  document.getElementById("settingsForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const apiKey = document.getElementById("apiKeyInput").value;
    const res = await fetch("/api/settings/api-key", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ api_key: apiKey }),
    });
    if (res.ok) {
      document.getElementById("apiKeyInput").value = "";
      closeSettingsModal();
      showToast("Gemini API Key saved!");
      loadDashboard();
    }
  });

  document.getElementById("btnExportCsv").addEventListener("click", async () => {
    const res = await fetch("/api/export/csv", { method: "POST" });
    if (res.ok) {
      showToast("CSV exported and folder opened!");
    }
  });
});