import {
  askConfirm,
  createProductImage,
  formatDate,
  formatExpiryPill,
  formatMoney,
  formatQty,
  fulfillmentLabel,
  getLang,
  localizeCity,
  localizeProductName,
  localizeStoreName,
  orderStatusLabel,
  paymentMethodLabel,
  paymentStatusLabel,
  renderQrSvg,
  t,
  unitLabel,
  venueTypeLabel,
} from "./i18n.js";

export function createBuyerPortal({
  api,
  getUser,
  getToken,
  setFeedback,
  errorText,
  createElement,
  onAddBatch,
  onOpenDetail,
  onUserUpdated,
  onFavoritesChanged,
  onAiRefresh,
}) {
  const byId = (id) => document.getElementById(id);

  const tabBtns = document.querySelectorAll("[data-buyer-tab]");
  const ordersPane = byId("buyer-pane-orders");
  const favsPane = byId("buyer-pane-favorites");
  const profilePane = byId("buyer-pane-profile");

  // Orders pane
  const ordersFilters = byId("buyer-orders-filters");
  const ordersRefresh = byId("buyer-orders-refresh");
  const ordersState = byId("buyer-orders-state");
  const ordersFeedback = byId("buyer-orders-feedback");
  const ordersList = byId("buyer-orders-list");

  // Favorites pane
  const favsRefresh = byId("buyer-favs-refresh");
  const favsState = byId("buyer-favs-state");
  const favsList = byId("buyer-favs-list");

  // Profile pane
  const profileForm = byId("buyer-profile-form");
  const profileFeedback = byId("buyer-profile-feedback");
  const passwordForm = byId("buyer-password-form");
  const passwordFeedback = byId("buyer-password-feedback");

  let activeTab = "orders";
  let orderStatusFilter = "all";
  let ordersCache = [];
  let favsCache = [];
  const favoriteIds = new Set();
  const expandedQrIds = new Set();

  function setTab(tab) {
    activeTab = tab;
    tabBtns.forEach((btn) => {
      const isActive = btn.dataset.buyerTab === tab;
      btn.setAttribute("aria-selected", String(isActive));
      btn.classList.toggle("active", isActive);
    });
    ordersPane.hidden = tab !== "orders";
    favsPane.hidden = tab !== "favorites";
    profilePane.hidden = tab !== "profile";

    if (tab === "orders") loadOrders();
    else if (tab === "favorites") loadFavorites();
    else if (tab === "profile") fillProfileForm();
  }

  // ==================== FAVORITES SYNC ====================

  async function loadFavoriteIds() {
    favoriteIds.clear();
    if (getUser()?.role !== "buyer" || !getToken()) {
      onFavoritesChanged?.();
      return;
    }
    try {
      const rows = await api(`/api/favorites?lang=${encodeURIComponent(getLang())}`, { authorized: true });
      favsCache = rows || [];
      for (const row of favsCache) {
        if (row.batch?.batch_id) favoriteIds.add(row.batch.batch_id);
      }
      onFavoritesChanged?.();
    } catch {
      // ignore background error
    }
  }

  function isFavorite(batchId) {
    return favoriteIds.has(batchId);
  }

  async function toggleFavorite(batchId) {
    if (getUser()?.role !== "buyer" || !getToken()) {
      return { ok: false, requireLogin: true };
    }
    const already = favoriteIds.has(batchId);
    try {
      if (already) {
        await api(`/api/favorites/${encodeURIComponent(batchId)}`, {
          method: "DELETE",
          authorized: true,
        });
        favoriteIds.delete(batchId);
        favsCache = favsCache.filter((row) => row.batch?.batch_id !== batchId);
      } else {
        await api(`/api/favorites/${encodeURIComponent(batchId)}`, {
          method: "POST",
          authorized: true,
        });
        favoriteIds.add(batchId);
      }
      onFavoritesChanged?.();
      onAiRefresh?.();
      if (activeTab === "favorites" && !favsPane.hidden) {
        loadFavorites();
      }
      return { ok: true, saved: !already };
    } catch (error) {
      return { ok: false, message: errorText(error) };
    }
  }

  // ==================== MY ORDERS ====================

  async function loadOrders() {
    if (getUser()?.role !== "buyer" || !getToken()) return;
    setFeedback(ordersState, t("buyer_orders_loading"));
    setFeedback(ordersFeedback);
    try {
      ordersCache = (await api("/api/orders?limit=100", { authorized: true })) || [];
      renderOrders();
    } catch (error) {
      setFeedback(ordersState, errorText(error), "error");
    }
  }

  function renderOrders() {
    const filtered =
      orderStatusFilter === "all"
        ? ordersCache
        : ordersCache.filter((o) =>
            orderStatusFilter === "closed"
              ? ["cancelled", "rejected", "expired"].includes(o.status)
              : o.status === orderStatusFilter,
          );

    if (!filtered.length) {
      ordersList.replaceChildren();
      setFeedback(ordersState, t("buyer_orders_empty"));
      return;
    }
    setFeedback(ordersState);

    ordersList.replaceChildren(
      ...filtered.map((order) => {
        const code = `OB-${order.id.slice(0, 8).toUpperCase()}`;
        const card = createElement("article", "buyer-order-card");

        const header = createElement("div", "seller-order-heading");
        const leftTitle = createElement("div", "order-title-group");
        leftTitle.append(
          createElement("strong", "pickup-code-sm", code),
          createElement("h3", "", order.store?.name || ""),
          createElement("span", "venue-pill-sm", venueTypeLabel(order.store?.store_type)),
        );
        const badges = createElement("div", "order-badges");
        const st = createElement("span", "seller-order-status", orderStatusLabel(order.status));
        st.dataset.status = order.status;
        const paySt = createElement("span", "pay-status-badge", paymentStatusLabel(order.payment_status));
        paySt.dataset.payStatus = order.payment_status;
        badges.append(st, paySt);
        header.append(leftTitle, badges);

        const metaParts = [
          formatDate(order.created_at),
          fulfillmentLabel(order.fulfillment_method),
          paymentMethodLabel(order.payment_method),
          order.payment_reference ? order.payment_reference : null,
        ].filter(Boolean);
        const meta = createElement("p", "seller-order-meta", metaParts.join(" · "));

        const addrLine =
          order.fulfillment_method === "delivery"
            ? `${fulfillmentLabel("delivery")}: ${order.delivery_address || ""}${order.delivery_phone ? ` (${order.delivery_phone})` : ""}`
            : `${fulfillmentLabel("pickup")}: ${order.store?.city || ""}, ${order.store?.address || ""}`;
        const addr = createElement("p", "seller-order-meta", addrLine);

        const itemsUl = createElement("ul", "buyer-order-items");
        itemsUl.setAttribute("role", "list");
        for (const item of order.items || []) {
          const li = createElement("li", "buyer-order-item");
          const thumb = createElement("div", "mini-thumb");
          thumb.append(createProductImage(item.image_url, item.product_name));
          const txt = createElement(
            "span",
            "",
            `${item.product_name} × ${formatQty(item.quantity)} ${unitLabel(item.unit)} — ${formatMoney(item.line_total)} ₸`,
          );
          li.append(thumb, txt);
          itemsUl.append(li);
        }

        const footer = createElement("div", "buyer-order-footer");
        const totalWrap = createElement("div", "order-total-wrap");
        totalWrap.append(createElement("strong", "", `${formatMoney(order.total_amount)} ₸`));
        if (Number(order.delivery_fee) > 0) {
          totalWrap.append(
            createElement(
              "span",
              "seller-order-meta",
              ` (${t("confirm_delivery_fee", { amount: formatMoney(order.delivery_fee) })})`,
            ),
          );
        }

        const btns = createElement("div", "card-actions");
        const qrOpen = expandedQrIds.has(order.id);
        const qrBtn = createElement(
          "button",
          "button button-outline button-small",
          qrOpen ? t("buyer_order_qr_hide") : t("buyer_order_qr_show"),
        );
        qrBtn.type = "button";
        qrBtn.addEventListener("click", () => {
          if (expandedQrIds.has(order.id)) expandedQrIds.delete(order.id);
          else expandedQrIds.add(order.id);
          renderOrders();
        });
        btns.append(qrBtn);

        if (order.status === "reserved") {
          const cancelBtn = createElement("button", "button button-danger-outline button-small", t("buyer_order_cancel"));
          cancelBtn.type = "button";
          cancelBtn.addEventListener("click", () => cancelOrder(order, code, cancelBtn));
          btns.append(cancelBtn);
        }

        footer.append(totalWrap, btns);
        card.append(header, meta, addr, itemsUl, footer);

        if (qrOpen) {
          const qrPanel = createElement("div", "order-qr-expand");
          qrPanel.innerHTML = renderQrSvg(code, { size: 132 });
          qrPanel.append(createElement("strong", "pickup-code", code));
          card.append(qrPanel);
        }

        return card;
      }),
    );
  }

  async function cancelOrder(order, code, btn) {
    const ok = await askConfirm(t("buyer_order_cancel_confirm", { code }), {
      okLabel: t("buyer_order_cancel"),
      danger: true,
    });
    if (!ok) return;
    btn.disabled = true;
    try {
      await api(`/api/orders/${encodeURIComponent(order.id)}/cancel`, {
        method: "PATCH",
        authorized: true,
      });
      setFeedback(ordersFeedback, t("buyer_order_cancelled"), "success");
      await loadOrders();
    } catch (error) {
      setFeedback(ordersFeedback, errorText(error), "error");
      btn.disabled = false;
    }
  }

  // ==================== FAVORITES PANE ====================

  async function loadFavorites() {
    if (getUser()?.role !== "buyer" || !getToken()) return;
    setFeedback(favsState, t("catalog_loading"));
    try {
      favsCache = (await api(`/api/favorites?lang=${encodeURIComponent(getLang())}`, { authorized: true })) || [];
      favoriteIds.clear();
      for (const row of favsCache) {
        if (row.batch?.batch_id) favoriteIds.add(row.batch.batch_id);
      }
      onFavoritesChanged?.();
      renderFavorites();
    } catch (error) {
      setFeedback(favsState, errorText(error), "error");
    }
  }

  function renderFavorites() {
    if (!favsCache.length) {
      favsList.replaceChildren();
      setFeedback(favsState, t("buyer_favs_empty"));
      return;
    }
    setFeedback(favsState);
    favsList.replaceChildren(
      ...favsCache.map((row) => {
        const b = row.batch;
        const avail = Boolean(row.is_available);
        const reg = Number(b.regular_price);
        const disc = Number(b.discount_price);
        const pct = reg > 0 && disc < reg ? Math.round(((reg - disc) / reg) * 100) : 0;
        const expPill = formatExpiryPill(b.expires_at);

        const card = createElement("article", `product-card ${avail ? "" : "is-unavailable"}`);
        const media = createElement("div", "product-media");
        media.append(createProductImage(b.product.image_url, b.product.name));
        if (pct > 0) media.append(createElement("span", "media-badge-discount", `−${pct}%`));
        if (!avail) {
          media.append(createElement("span", "media-badge-unavail", t("buyer_favs_unavailable")));
        } else {
          const expEl = createElement("span", "media-badge-expiry", expPill.text);
          expEl.dataset.urgent = String(expPill.urgent);
          media.append(expEl);
        }

        const copy = createElement("div", "product-copy");
        copy.append(
          createElement("span", "venue-pill-sm", venueTypeLabel(b.store.store_type)),
          createElement("h3", "", localizeProductName(b.product.name)),
          createElement("p", "product-meta", `${localizeStoreName(b.store.name)} · ${localizeCity(b.store.city)}`),
        );
        const price = createElement("div", "product-price");
        price.append(createElement("strong", "", `${formatMoney(disc)} ₸`));
        if (reg > disc) price.append(createElement("del", "", `${formatMoney(reg)} ₸`));
        copy.append(price);

        const actions = createElement("div", "card-actions");
        const addBtn = createElement("button", "button button-primary button-small", t("card_add_cart"));
        addBtn.type = "button";
        addBtn.disabled = !avail;
        addBtn.addEventListener("click", () => onAddBatch?.(b));

        const detBtn = createElement("button", "button button-outline button-small", t("card_details"));
        detBtn.type = "button";
        detBtn.disabled = !avail;
        detBtn.addEventListener("click", () => onOpenDetail?.(b));

        const rmBtn = createElement("button", "button button-text button-small", `♥ ${t("checkout_remove")}`);
        rmBtn.type = "button";
        rmBtn.addEventListener("click", () => toggleFavorite(b.batch_id));

        actions.append(addBtn, detBtn, rmBtn);
        copy.append(actions);
        card.append(media, copy);
        return card;
      }),
    );
  }

  // ==================== PROFILE & PASSWORD ====================

  function fillProfileForm() {
    const user = getUser();
    if (!user || !profileForm) return;
    profileForm.elements.namedItem("full_name").value = user.full_name || "";
    profileForm.elements.namedItem("phone").value = user.phone || "";
    profileForm.elements.namedItem("default_delivery_address").value = user.default_delivery_address || "";
    setFeedback(profileFeedback);
    setFeedback(passwordFeedback);
  }

  profileForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = profileForm.querySelector("button[type=submit]");
    btn.disabled = true;
    setFeedback(profileFeedback);
    const fd = new FormData(profileForm);
    try {
      const updated = await api("/api/auth/me", {
        method: "PATCH",
        authorized: true,
        body: {
          full_name: String(fd.get("full_name") || "").trim() || null,
          phone: String(fd.get("phone") || "").trim() || null,
          default_delivery_address: String(fd.get("default_delivery_address") || "").trim() || null,
        },
      });
      onUserUpdated?.(updated);
      setFeedback(profileFeedback, t("buyer_profile_saved"), "success");
    } catch (error) {
      setFeedback(profileFeedback, errorText(error), "error");
    } finally {
      btn.disabled = false;
    }
  });

  passwordForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(passwordForm);
    const current_password = String(fd.get("current_password") || "");
    const new_password = String(fd.get("new_password") || "");
    const confirm_password = String(fd.get("confirm_password") || "");
    if (new_password !== confirm_password) {
      setFeedback(passwordFeedback, t("buyer_pw_mismatch"), "error");
      return;
    }
    const btn = passwordForm.querySelector("button[type=submit]");
    btn.disabled = true;
    setFeedback(passwordFeedback);
    try {
      await api("/api/auth/change-password", {
        method: "POST",
        authorized: true,
        body: { current_password, new_password },
      });
      passwordForm.reset();
      setFeedback(passwordFeedback, t("buyer_pw_saved"), "success");
    } catch (error) {
      setFeedback(passwordFeedback, errorText(error), "error");
    } finally {
      btn.disabled = false;
    }
  });

  // Tab & filter listeners
  tabBtns.forEach((btn) => {
    btn.addEventListener("click", () => setTab(btn.dataset.buyerTab));
  });
  ordersFilters?.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-order-filter]");
    if (!btn) return;
    orderStatusFilter = btn.dataset.orderFilter;
    ordersFilters.querySelectorAll("[data-order-filter]").forEach((b) => {
      b.classList.toggle("active", b === btn);
    });
    renderOrders();
  });
  ordersRefresh?.addEventListener("click", () => loadOrders());
  favsRefresh?.addEventListener("click", () => loadFavorites());

  function open(tab = "orders") {
    setTab(tab);
  }

  function reset() {
    ordersCache = [];
    favsCache = [];
    favoriteIds.clear();
    expandedQrIds.clear();
    ordersList?.replaceChildren();
    favsList?.replaceChildren();
  }

  function rerender() {
    if (activeTab === "orders") renderOrders();
    else if (activeTab === "favorites") renderFavorites();
  }

  return {
    open,
    reset,
    rerender,
    loadFavoriteIds,
    isFavorite,
    toggleFavorite,
    loadOrders,
  };
}
