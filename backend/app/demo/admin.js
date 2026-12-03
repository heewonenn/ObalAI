import {
  askConfirm,
  batchStatusLabel,
  createProductImage,
  formatDate,
  formatMoney,
  formatQty,
  fulfillmentLabel,
  orderStatusLabel,
  paymentMethodLabel,
  paymentStatusLabel,
  roleLabel,
  t,
  venueTypeLabel,
} from "./i18n.js";

export function createAdminPanel({
  api,
  getUser,
  getToken,
  setFeedback,
  errorText,
  createElement,
}) {
  const byId = (id) => document.getElementById(id);

  const kpiGrid = byId("admin-kpi-grid");
  const breakdownBox = byId("admin-breakdown");
  const feedback = byId("admin-feedback");
  const refreshBtn = byId("admin-refresh");
  const tabBtns = document.querySelectorAll("[data-admin-tab]");
  const tableContainer = byId("admin-table-container");

  let activeTab = "users";
  let statsCache = null;
  let tabData = [];

  function isAdmin() {
    return getUser()?.role === "admin" && Boolean(getToken());
  }

  async function loadAll() {
    if (!isAdmin()) return;
    setFeedback(feedback);
    await Promise.all([loadStats(), loadTab(activeTab)]);
  }

  async function loadStats() {
    if (!isAdmin()) return;
    try {
      statsCache = await api("/api/admin/stats", { authorized: true });
      renderStats();
    } catch (error) {
      setFeedback(feedback, errorText(error), "error");
    }
  }

  function renderStats() {
    const s = statsCache;
    if (!s || !kpiGrid) return;

    const kpis = [
      {
        label: t("admin_kpi_users"),
        value: String(s.total_users),
        sub: `${s.active_users} ${t("admin_active").toLowerCase()} · ${s.total_buyers} / ${s.total_sellers}`,
      },
      {
        label: t("admin_kpi_stores"),
        value: `${s.active_stores} / ${s.total_stores}`,
        sub: Object.entries(s.stores_by_type || {})
          .map(([k, v]) => `${venueTypeLabel(k)}: ${v}`)
          .join(" · "),
      },
      {
        label: t("admin_kpi_batches"),
        value: String(s.active_batches),
        sub: "",
      },
      {
        label: t("admin_kpi_orders"),
        value: String(s.total_orders),
        sub: Object.entries(s.orders_by_status || {})
          .map(([k, v]) => `${orderStatusLabel(k)}: ${v}`)
          .slice(0, 3)
          .join(" · "),
      },
      {
        label: t("admin_kpi_gmv"),
        value: `${formatMoney(s.total_gmv_kzt)} ₸`,
        sub: "",
        accent: true,
      },
      {
        label: t("admin_kpi_savings"),
        value: `${formatMoney(s.total_estimated_savings_kzt)} ₸`,
        sub: "",
        accent: true,
      },
    ];

    kpiGrid.replaceChildren(
      ...kpis.map((k) => {
        const card = createElement("article", `kpi-card ${k.accent ? "is-accent" : ""}`);
        card.append(
          createElement("span", "kpi-label", k.label),
          createElement("strong", "kpi-value", k.value),
        );
        if (k.sub) card.append(createElement("p", "kpi-sub", k.sub));
        return card;
      }),
    );

    if (breakdownBox) {
      breakdownBox.replaceChildren();
    }
  }

  function setTab(tab) {
    activeTab = tab;
    tabBtns.forEach((btn) => {
      const act = btn.dataset.adminTab === tab;
      btn.setAttribute("aria-selected", String(act));
      btn.classList.toggle("active", act);
    });
    void loadTab(tab);
  }

  async function loadTab(tab) {
    if (!isAdmin() || !tableContainer) return;
    tableContainer.replaceChildren(createElement("p", "panel-help", t("catalog_loading")));
    try {
      tabData = (await api(`/api/admin/${tab}?limit=150`, { authorized: true })) || [];
      renderTab();
    } catch (error) {
      setFeedback(feedback, errorText(error), "error");
      tableContainer.replaceChildren();
    }
  }

  function buildResponsiveTable(captionText, headers, rows) {
    const wrapper = createElement("div", "table-wrapper");
    wrapper.tabIndex = 0;
    wrapper.setAttribute("role", "region");
    const capId = `admin-cap-${activeTab}`;
    wrapper.setAttribute("aria-labelledby", capId);

    const table = document.createElement("table");
    headers.forEach((h, idx) => {
      table.style.setProperty(`--label-${idx + 1}`, `"${h.replaceAll('"', '\\"')}"`);
    });

    const caption = createElement("caption", "sr-only", captionText);
    caption.id = capId;

    const thead = document.createElement("thead");
    const hr = document.createElement("tr");
    for (const h of headers) {
      const th = createElement("th", "", h);
      th.scope = "col";
      hr.append(th);
    }
    thead.append(hr);

    const tbody = document.createElement("tbody");
    tbody.append(...rows);

    table.append(caption, thead, tbody);
    wrapper.append(table);
    return wrapper;
  }

  function renderTab() {
    if (!tableContainer) return;
    if (!tabData.length) {
      tableContainer.replaceChildren(createElement("p", "panel-help", t("catalog_empty")));
      return;
    }

    const me = getUser();

    if (activeTab === "users") {
      const headers = [
        t("admin_col_user"),
        t("admin_col_role"),
        t("admin_col_phone"),
        t("admin_col_status"),
        t("admin_col_created"),
        t("admin_col_actions"),
      ];
      const rows = tabData.map((u) => {
        const tr = document.createElement("tr");
        const th = document.createElement("th");
        th.scope = "row";
        th.append(createElement("strong", "", u.email));
        if (u.full_name) th.append(createElement("div", "table-sub", u.full_name));

        const tdRole = createElement("td", "", roleLabel(u.role));
        const tdPhone = createElement("td", "", u.phone || "—");
        const tdStatus = document.createElement("td");
        const badge = createElement("span", "status-pill", u.is_active ? t("admin_active") : t("admin_inactive"));
        badge.dataset.active = String(u.is_active);
        tdStatus.append(badge);

        const tdDate = createElement("td", "", formatDate(u.created_at));
        const tdAct = document.createElement("td");
        if (u.id !== me?.id) {
          const btn = createElement(
            "button",
            u.is_active ? "button button-danger-outline button-small" : "button button-outline button-small",
            u.is_active ? t("admin_ban") : t("admin_unban"),
          );
          btn.type = "button";
          btn.addEventListener("click", async () => {
            const ok = await askConfirm(
              t(u.is_active ? "admin_confirm_ban" : "admin_confirm_unban", { email: u.email }),
              { okLabel: u.is_active ? t("admin_ban") : t("admin_unban"), danger: u.is_active },
            );
            if (!ok) return;
            btn.disabled = true;
            try {
              await api(`/api/admin/users/${encodeURIComponent(u.id)}/status`, {
                method: "PATCH",
                authorized: true,
                body: { is_active: !u.is_active },
              });
              await loadAll();
            } catch (error) {
              setFeedback(feedback, errorText(error), "error");
              btn.disabled = false;
            }
          });
          tdAct.append(btn);
        } else {
          tdAct.textContent = "—";
        }

        tr.append(th, tdRole, tdPhone, tdStatus, tdDate, tdAct);
        return tr;
      });
      tableContainer.replaceChildren(buildResponsiveTable(t("admin_tab_users"), headers, rows));
      return;
    }

    if (activeTab === "stores") {
      const headers = [
        t("admin_col_store"),
        t("admin_col_type"),
        t("admin_col_city"),
        t("admin_col_owner"),
        t("admin_col_batches"),
        t("admin_col_status"),
        t("admin_col_actions"),
      ];
      const rows = tabData.map((s) => {
        const tr = document.createElement("tr");
        const th = document.createElement("th");
        th.scope = "row";
        th.append(createElement("strong", "", s.name), createElement("div", "table-sub", s.address));

        const tdType = createElement("td", "", venueTypeLabel(s.store_type));
        const tdCity = createElement("td", "", s.city);
        const tdOwner = createElement("td", "", s.owner_email);
        const tdBatches = createElement("td", "", String(s.active_batches_count));
        const tdStatus = document.createElement("td");
        const badge = createElement("span", "status-pill", s.is_active ? t("admin_active") : t("admin_inactive"));
        badge.dataset.active = String(s.is_active);
        tdStatus.append(badge);

        const tdAct = document.createElement("td");
        const btn = createElement(
          "button",
          s.is_active ? "button button-danger-outline button-small" : "button button-outline button-small",
          s.is_active ? t("admin_deactivate") : t("admin_activate"),
        );
        btn.type = "button";
        btn.addEventListener("click", async () => {
          const ok = await askConfirm(
            t(s.is_active ? "admin_confirm_store_off" : "admin_confirm_store_on", { name: s.name }),
            { okLabel: s.is_active ? t("admin_deactivate") : t("admin_activate"), danger: s.is_active },
          );
          if (!ok) return;
          btn.disabled = true;
          try {
            await api(`/api/admin/stores/${encodeURIComponent(s.id)}/status`, {
              method: "PATCH",
              authorized: true,
              body: { is_active: !s.is_active },
            });
            await loadAll();
          } catch (error) {
            setFeedback(feedback, errorText(error), "error");
            btn.disabled = false;
          }
        });
        tdAct.append(btn);

        tr.append(th, tdType, tdCity, tdOwner, tdBatches, tdStatus, tdAct);
        return tr;
      });
      tableContainer.replaceChildren(buildResponsiveTable(t("admin_tab_stores"), headers, rows));
      return;
    }

    if (activeTab === "batches") {
      const headers = [
        t("admin_col_product"),
        t("admin_col_store"),
        t("admin_col_price"),
        t("admin_col_stock"),
        t("admin_col_status"),
        t("admin_col_actions"),
      ];
      const rows = tabData.map((b) => {
        const tr = document.createElement("tr");
        const th = document.createElement("th");
        th.scope = "row";
        const cell = createElement("div", "table-media-cell");
        const thumb = createElement("div", "mini-thumb");
        thumb.append(createProductImage(b.image_url, b.product_name));
        const meta = document.createElement("div");
        meta.append(
          createElement("strong", "", b.product_name),
          createElement("div", "table-sub", formatDate(b.expires_at)),
        );
        cell.append(thumb, meta);
        th.append(cell);

        const tdStore = createElement("td", "", `${b.store_name} · ${b.city}`);
        const tdPrice = createElement(
          "td",
          "",
          `${formatMoney(b.discount_price)} ₸ (← ${formatMoney(b.regular_price)} ₸)`,
        );
        const tdStock = createElement("td", "", formatQty(b.quantity_available));
        const tdStatus = document.createElement("td");
        const st = createElement("span", "seller-order-status", batchStatusLabel(b.status));
        st.dataset.batchStatus = b.status;
        tdStatus.append(st);

        const tdAct = document.createElement("td");
        const btn = createElement("button", "button button-danger-outline button-small", t("admin_remove"));
        btn.type = "button";
        btn.addEventListener("click", async () => {
          const ok = await askConfirm(t("admin_confirm_batch_del", { name: b.product_name }), {
            okLabel: t("admin_remove"),
            danger: true,
          });
          if (!ok) return;
          btn.disabled = true;
          try {
            await api(`/api/admin/batches/${encodeURIComponent(b.batch_id)}`, {
              method: "DELETE",
              authorized: true,
            });
            await loadAll();
          } catch (error) {
            setFeedback(feedback, errorText(error), "error");
            btn.disabled = false;
          }
        });
        tdAct.append(btn);

        tr.append(th, tdStore, tdPrice, tdStock, tdStatus, tdAct);
        return tr;
      });
      tableContainer.replaceChildren(buildResponsiveTable(t("admin_tab_batches"), headers, rows));
      return;
    }

    if (activeTab === "orders") {
      const headers = [
        t("admin_col_order"),
        t("admin_col_buyer"),
        t("admin_col_store"),
        t("admin_col_fulfillment"),
        t("admin_col_status"),
        t("admin_col_total"),
      ];
      const rows = tabData.map((o) => {
        const tr = document.createElement("tr");
        const th = document.createElement("th");
        th.scope = "row";
        th.append(
          createElement("strong", "pickup-code-sm", `OB-${o.id.slice(0, 8).toUpperCase()}`),
          createElement("div", "table-sub", formatDate(o.created_at)),
        );
        const tdBuyer = createElement("td", "", o.buyer_email);
        const tdStore = createElement("td", "", o.store_name);
        const tdFul = createElement(
          "td",
          "",
          `${fulfillmentLabel(o.fulfillment_method)} · ${paymentMethodLabel(o.payment_method)} (${paymentStatusLabel(o.payment_status)})`,
        );
        const tdStatus = document.createElement("td");
        const st = createElement("span", "seller-order-status", orderStatusLabel(o.status));
        st.dataset.status = o.status;
        tdStatus.append(st);
        const tdTotal = createElement("td", "", `${formatMoney(o.total_amount)} ₸`);

        tr.append(th, tdBuyer, tdStore, tdFul, tdStatus, tdTotal);
        return tr;
      });
      tableContainer.replaceChildren(buildResponsiveTable(t("admin_tab_orders"), headers, rows));
    }
  }

  tabBtns.forEach((btn) => {
    btn.addEventListener("click", () => setTab(btn.dataset.adminTab));
  });
  refreshBtn?.addEventListener("click", () => loadAll());

  function reset() {
    statsCache = null;
    tabData = [];
    kpiGrid?.replaceChildren();
    tableContainer?.replaceChildren();
    setFeedback(feedback);
  }

  function rerender() {
    if (!isAdmin()) return;
    renderStats();
    renderTab();
  }

  return { loadAll, reset, rerender };
}
