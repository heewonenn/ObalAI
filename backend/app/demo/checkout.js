import {
  createProductImage,
  escapeHtml,
  formatDate,
  formatExpiryPill,
  formatMoney,
  formatQty,
  fulfillmentLabel,
  getLang,
  localizeCategoryName,
  localizeCity,
  localizeProductDesc,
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

const CART_STORAGE_KEY = "obalai.demo.cart.v2";
const DELIVERY_BASE_FEE = 500;
const FREE_DELIVERY_THRESHOLD = 3000;

function luhnCheck(raw) {
  const digits = String(raw || "").replace(/\D/g, "");
  if (digits.length < 13 || digits.length > 19) return false;
  let sum = 0;
  let dbl = false;
  for (let i = digits.length - 1; i >= 0; i -= 1) {
    let n = Number(digits[i]);
    if (dbl) {
      n *= 2;
      if (n > 9) n -= 9;
    }
    sum += n;
    dbl = !dbl;
  }
  return sum % 10 === 0;
}

export function createCheckout({
  api,
  getUser,
  getToken,
  setFeedback,
  errorText,
  createElement,
  onNavigate,
  onRequireBuyerAuth,
  onOrderCreated,
  isFavorite,
  onToggleFavorite,
  isCompared,
  onToggleCompare,
}) {
  const byId = (id) => document.getElementById(id);
  const navCart = byId("nav-cart");

  // Detail elements
  const detailFeedback = byId("detail-feedback");
  const detailMedia = byId("detail-media");
  const detailUnit = byId("detail-unit");
  const detailVenue = byId("detail-venue");
  const detailCategory = byId("detail-category");
  const detailDiscount = byId("detail-discount");
  const detailUrgency = byId("detail-urgency");
  const detailTitle = byId("detail-title");
  const detailDescription = byId("detail-description");
  const detailExpiry = byId("detail-expiry");
  const detailStock = byId("detail-stock");
  const detailPrice = byId("detail-price");
  const detailOldPrice = byId("detail-old-price");
  const detailSavings = byId("detail-savings");
  const detailStoreName = byId("detail-store-name");
  const detailStoreAddress = byId("detail-store-address");
  const detailStoreHours = byId("detail-store-hours");
  const detailStorePhone = byId("detail-store-phone");
  const detailBuyerControls = byId("detail-buyer-controls");
  const detailSellerNote = byId("detail-seller-note");
  const detailQty = byId("detail-qty");
  const detailQtyUnit = byId("detail-qty-unit");
  const detailAddCart = byId("detail-add-cart");
  const detailBuyNow = byId("detail-buy-now");
  const detailFavBtn = byId("detail-fav-btn");
  const detailCompareBtn = byId("detail-compare-btn");
  const detailSwitchBuyer = byId("detail-switch-buyer");

  // Checkout elements
  const checkoutFeedback = byId("checkout-feedback");
  const checkoutEmpty = byId("checkout-empty");
  const checkoutBody = byId("checkout-body");
  const checkoutStoreGroups = byId("checkout-store-groups");
  const checkoutClear = byId("checkout-clear");
  const pickupBox = byId("checkout-pickup-box");
  const pickupLocations = byId("checkout-pickup-locations");
  const deliveryBox = byId("checkout-delivery-box");
  const deliveryAddressInput = byId("checkout-delivery-address");
  const deliveryPhoneInput = byId("checkout-delivery-phone");

  // Payment sandbox elements
  const cardSandboxBox = byId("sandbox-card-box");
  const cardNumberInput = byId("sandbox-card-number");
  const cardExpiryInput = byId("sandbox-card-expiry");
  const cardCvcInput = byId("sandbox-card-cvc");
  const cardFillBtn = byId("sandbox-card-fill");
  const kaspiSandboxBox = byId("sandbox-kaspi-box");
  const kaspiQrPreview = byId("sandbox-kaspi-qr");

  // Summary elements
  const sumStores = byId("sum-stores");
  const sumOriginal = byId("sum-original");
  const sumSavings = byId("sum-savings");
  const sumDelivery = byId("sum-delivery");
  const sumTotal = byId("sum-total");
  const authNotice = byId("checkout-auth-notice");
  const authActions = byId("checkout-auth-actions");
  const checkoutLogin = byId("checkout-login");
  const checkoutRegister = byId("checkout-register");
  const checkoutConfirm = byId("checkout-confirm");

  // Confirmation elements
  const confirmSubtitle = byId("confirm-subtitle");
  const confirmErrorsBox = byId("confirm-errors");
  const confirmOrdersList = byId("confirm-orders-list");
  const confirmGrandTotal = byId("confirm-grand-total");

  let cart = loadCart();
  let activeDetailBatch = null;
  let lastCheckoutResult = null;
  let busy = false;

  function loadCart() {
    try {
      const parsed = JSON.parse(localStorage.getItem(CART_STORAGE_KEY) || "[]");
      return Array.isArray(parsed) ? parsed.filter((x) => x && x.batchId && x.storeId) : [];
    } catch {
      return [];
    }
  }

  function saveCart() {
    try {
      localStorage.setItem(CART_STORAGE_KEY, JSON.stringify(cart));
    } catch {
      // ignore storage quota errors
    }
    updateBadge();
  }

  function updateBadge() {
    if (navCart) {
      navCart.textContent = t("nav_cart", { count: cart.length });
    }
  }

  function getFulfillment() {
    const checked = document.querySelector('input[name="fulfillment_method"]:checked');
    return checked?.value === "delivery" ? "delivery" : "pickup";
  }

  function getPaymentMethod() {
    const checked = document.querySelector('input[name="payment_method"]:checked');
    const val = checked?.value;
    if (val === "card_sandbox" || val === "kaspi_qr_sandbox") return val;
    return "pay_on_pickup";
  }

  function addBatch(batch, qty = null) {
    const available = Number(batch.quantity_available);
    if (!Number.isFinite(available) || available <= 0) {
      return { ok: false, message: t("err_generic") };
    }
    const defaultQty = available < 1 ? available : 1;
    const addQty = qty && Number(qty) > 0 ? Math.min(Number(qty), available) : defaultQty;
    const existing = cart.find((item) => item.batchId === batch.batch_id);
    if (existing) {
      existing.available = available;
      existing.quantity = Math.min(available, Number((Number(existing.quantity) + addQty).toFixed(3)));
      existing.imageUrl = batch.product.image_url || existing.imageUrl || null;
    } else {
      cart.push({
        batchId: batch.batch_id,
        storeId: batch.store_id,
        storeName: batch.store.name,
        storeType: batch.store.store_type || "grocery",
        storeCity: batch.store.city,
        storeAddress: batch.store.address,
        storeHours: batch.store.working_hours || null,
        name: batch.product.name,
        unit: batch.product.unit,
        imageUrl: batch.product.image_url || null,
        regularPrice: Number(batch.regular_price),
        discountPrice: Number(batch.discount_price),
        available,
        quantity: Number(addQty.toFixed(3)),
      });
    }
    saveCart();
    renderCheckout();
    return { ok: true, message: t("checkout_added_msg", { name: batch.product.name }) };
  }

  function addBundle(batches) {
    let added = 0;
    for (const batch of batches || []) {
      const res = addBatch(batch);
      if (res.ok) added += 1;
    }
    return added;
  }

  function groupCartByStore() {
    const map = new Map();
    for (const item of cart) {
      if (!map.has(item.storeId)) {
        map.set(item.storeId, {
          storeId: item.storeId,
          storeName: item.storeName,
          storeType: item.storeType || "grocery",
          storeCity: item.storeCity,
          storeAddress: item.storeAddress,
          storeHours: item.storeHours,
          items: [],
        });
      }
      map.get(item.storeId).items.push(item);
    }
    return [...map.values()];
  }

  function computeTotals() {
    const groups = groupCartByStore();
    const isDelivery = getFulfillment() === "delivery";
    let originalTotal = 0;
    let itemsSubtotal = 0;
    let totalDeliveryFee = 0;

    const enriched = groups.map((group) => {
      let sub = 0;
      let orig = 0;
      for (const item of group.items) {
        sub += item.discountPrice * item.quantity;
        orig += item.regularPrice * item.quantity;
      }
      const deliveryFee = isDelivery ? (sub >= FREE_DELIVERY_THRESHOLD ? 0 : DELIVERY_BASE_FEE) : 0;
      const freeShortfall = isDelivery && deliveryFee > 0 ? Math.max(0, FREE_DELIVERY_THRESHOLD - sub) : 0;
      originalTotal += orig;
      itemsSubtotal += sub;
      totalDeliveryFee += deliveryFee;
      return { ...group, subtotal: sub, original: orig, savings: Math.max(0, orig - sub), deliveryFee, freeShortfall };
    });

    return {
      groups: enriched,
      originalTotal,
      itemsSubtotal,
      savings: Math.max(0, originalTotal - itemsSubtotal),
      totalDeliveryFee,
      grandTotal: itemsSubtotal + totalDeliveryFee,
    };
  }

  function openDetail(batch) {
    activeDetailBatch = batch;
    setFeedback(detailFeedback);
    renderDetailContent();

    if (getUser()?.role === "buyer" && getToken()) {
      api(`/api/ai/events/view/${batch.batch_id}`, { method: "POST", authorized: true }).catch(() => {});
    }
    onNavigate("detail");
  }

  function renderDetailContent() {
    const batch = activeDetailBatch;
    if (!batch) return;
    const reg = Number(batch.regular_price);
    const disc = Number(batch.discount_price);
    const pct = reg > 0 && disc < reg ? Math.round(((reg - disc) / reg) * 100) : 0;
    const unit = unitLabel(batch.product.unit);
    const avail = Number(batch.quantity_available);
    const expPill = formatExpiryPill(batch.expires_at);

    if (detailMedia) {
      detailMedia.replaceChildren(createProductImage(batch.product.image_url, batch.product.name, { eager: true }));
    }
    detailVenue.textContent = venueTypeLabel(batch.store.store_type);
    const pName = localizeProductName(batch.product.name);
    const pDesc = localizeProductDesc(batch.product.name, batch.product.description);
    const cName = localizeCategoryName(batch.product.category_slug, batch.product.category_name);
    const sName = localizeStoreName(batch.store.name);
    const sCity = localizeCity(batch.store.city);

    if (detailCategory) {
      detailCategory.textContent = cName || "";
      detailCategory.hidden = !cName;
    }
    detailUnit.textContent = unit;
    detailDiscount.textContent = `−${pct}%`;
    detailDiscount.hidden = pct <= 0;
    if (detailUrgency) {
      detailUrgency.textContent = expPill.text;
      detailUrgency.dataset.urgent = String(expPill.urgent);
    }
    detailTitle.textContent = pName;
    detailDescription.textContent = pDesc || t("detail_no_desc");
    detailExpiry.textContent = t("detail_expiry", { date: formatDate(batch.expires_at) });
    detailStock.textContent = t("detail_stock", { qty: formatQty(avail), unit });
    detailPrice.textContent = `${formatMoney(disc)} ₸`;
    detailOldPrice.textContent = `${formatMoney(reg)} ₸`;
    detailOldPrice.hidden = reg <= disc;
    detailSavings.textContent = t("detail_savings", { amount: formatMoney(Math.max(0, reg - disc)) });
    detailSavings.hidden = reg <= disc;

    detailStoreName.textContent = `${sName} · ${venueTypeLabel(batch.store.store_type)}`;
    detailStoreAddress.textContent = `${sCity}, ${batch.store.address}`;
    if (detailStoreHours) {
      detailStoreHours.textContent = batch.store.working_hours
        ? t("detail_working_hours", { hours: batch.store.working_hours })
        : "";
      detailStoreHours.hidden = !batch.store.working_hours;
    }
    if (detailStorePhone) {
      detailStorePhone.textContent = batch.store.phone ? t("detail_phone", { phone: batch.store.phone }) : "";
      detailStorePhone.hidden = !batch.store.phone;
    }

    detailQtyUnit.textContent = `(${unit})`;
    detailQty.max = String(avail);
    detailQty.step = batch.product.unit === "kg" ? "0.5" : "1";
    detailQty.value = avail < 1 ? String(avail) : "1";

    const role = getUser()?.role;
    const isRestrictedRole = role === "seller" || role === "admin";
    detailBuyerControls.hidden = isRestrictedRole;
    detailSellerNote.hidden = !isRestrictedRole;

    syncDetailActionButtons();
  }

  function syncDetailActionButtons() {
    if (!activeDetailBatch) return;
    if (detailFavBtn) {
      const fav = Boolean(isFavorite?.(activeDetailBatch.batch_id));
      detailFavBtn.textContent = fav ? `♥ ${t("card_fav_remove")}` : `♡ ${t("card_fav_add")}`;
      detailFavBtn.classList.toggle("is-active", fav);
    }
    if (detailCompareBtn) {
      const cmp = Boolean(isCompared?.(activeDetailBatch.batch_id));
      detailCompareBtn.textContent = cmp ? `✓ ${t("card_comparing")}` : `⇄ ${t("card_compare")}`;
      detailCompareBtn.classList.toggle("is-active", cmp);
    }
  }

  function syncAuthControls() {
    const user = getUser();
    const isBuyer = user?.role === "buyer" && Boolean(getToken());
    const isOtherRole = Boolean(user && user.role !== "buyer");
    checkoutConfirm.hidden = !isBuyer;
    authNotice.hidden = isBuyer;
    authActions.hidden = isBuyer;

    if (isBuyer) {
      if (deliveryAddressInput && !deliveryAddressInput.value && user.default_delivery_address) {
        deliveryAddressInput.value = user.default_delivery_address;
      }
      if (deliveryPhoneInput && !deliveryPhoneInput.value && user.phone) {
        deliveryPhoneInput.value = user.phone;
      }
      checkoutConfirm.textContent = t("checkout_confirm_btn");
    } else if (isOtherRole) {
      authNotice.textContent = t("checkout_auth_seller");
      checkoutLogin.textContent = t("card_switch_buyer");
    } else {
      authNotice.textContent = t("checkout_auth_guest");
      checkoutLogin.textContent = t("checkout_login_btn");
    }
  }

  function syncPaymentPanels(grandTotal = 0) {
    const method = getPaymentMethod();
    if (cardSandboxBox) cardSandboxBox.hidden = method !== "card_sandbox";
    if (kaspiSandboxBox) {
      kaspiSandboxBox.hidden = method !== "kaspi_qr_sandbox";
      if (method === "kaspi_qr_sandbox" && kaspiQrPreview) {
        kaspiQrPreview.innerHTML = renderQrSvg(`KASPI-SANDBOX-${Math.round(grandTotal)}-KZT`, {
          size: 140,
          fg: "#b8291e",
        });
      }
    }
  }

  function renderCheckout() {
    updateBadge();
    const hasItems = cart.length > 0;
    checkoutEmpty.hidden = hasItems;
    checkoutBody.hidden = !hasItems;
    checkoutStoreGroups.replaceChildren();
    if (!hasItems) return;

    const totals = computeTotals();
    const isPickup = getFulfillment() === "pickup";

    // Render pickup locations list
    if (pickupLocations) {
      pickupLocations.replaceChildren(
        ...totals.groups.map((g) => {
          const li = createElement("li", "pickup-location-item");
          li.append(
            createElement("strong", "", `${g.storeName} (${venueTypeLabel(g.storeType)})`),
            createElement("span", "", ` — ${g.storeCity}, ${g.storeAddress}`),
          );
          return li;
        }),
      );
    }

    // Render grouped store cards
    for (const group of totals.groups) {
      const box = createElement("div", "checkout-store-group");
      const header = createElement("div", "checkout-store-header");
      const titleWrap = createElement("div");
      const badge = createElement("span", "venue-pill-sm", venueTypeLabel(group.storeType));
      const storeTitle = createElement("h3", "", localizeStoreName(group.storeName));
      const storeMeta = createElement("p", "product-meta", `${localizeCity(group.storeCity)}, ${group.storeAddress}`);
      titleWrap.append(badge, storeTitle, storeMeta);
      header.append(titleWrap);
      box.append(header);

      const ul = createElement("ul", "checkout-items");
      ul.setAttribute("role", "list");
      for (const item of group.items) {
        const unit = unitLabel(item.unit);
        const itemTitle = localizeProductName(item.name);
        const li = createElement("li", "checkout-item");
        const left = createElement("div", "checkout-item-left");
        const thumb = createElement("div", "checkout-thumb");
        thumb.append(createProductImage(item.imageUrl, itemTitle));
        const info = createElement("div", "checkout-item-info");
        info.append(
          createElement("strong", "", itemTitle),
          createElement(
            "p",
            "product-meta",
            `${formatMoney(item.discountPrice)} ₸ / ${unit} · ${t("card_stock", { qty: formatQty(item.available), unit })}`,
          ),
        );
        left.append(thumb, info);

        const controls = createElement("div", "checkout-item-controls");
        const qtyInput = createElement("input", "checkout-qty");
        qtyInput.type = "number";
        qtyInput.min = "0.001";
        qtyInput.step = item.unit === "kg" ? "0.5" : "1";
        qtyInput.max = String(item.available);
        qtyInput.value = String(item.quantity);
        qtyInput.setAttribute("aria-label", `${t("detail_qty_label")}: ${item.name}`);
        qtyInput.addEventListener("change", () => {
          const next = Math.max(0.001, Math.min(item.available, Number(qtyInput.value) || 1));
          item.quantity = Number(next.toFixed(3));
          saveCart();
          renderCheckout();
        });

        const linePrice = createElement(
          "strong",
          "checkout-line-price",
          `${formatMoney(item.discountPrice * item.quantity)} ₸`,
        );

        const removeBtn = createElement("button", "button button-text button-small", t("checkout_remove"));
        removeBtn.type = "button";
        removeBtn.addEventListener("click", () => {
          cart = cart.filter((c) => c.batchId !== item.batchId);
          saveCart();
          renderCheckout();
        });

        controls.append(qtyInput, linePrice, removeBtn);
        li.append(left, controls);
        ul.append(li);
      }
      box.append(ul);

      // Per-store subtotal & delivery footer
      const footer = createElement("div", "checkout-store-footer");
      const subRow = createElement("div", "store-foot-row");
      subRow.append(
        createElement("span", "", t("checkout_store_subtotal")),
        createElement("strong", "", `${formatMoney(group.subtotal)} ₸`),
      );
      const delRow = createElement("div", "store-foot-row");
      delRow.append(
        createElement("span", "", t("checkout_store_delivery")),
        createElement(
          "strong",
          group.deliveryFee === 0 ? "savings-text" : "",
          group.deliveryFee === 0 ? t("checkout_delivery_free") : `${formatMoney(group.deliveryFee)} ₸`,
        ),
      );
      footer.append(subRow, delRow);
      if (group.freeShortfall > 0) {
        footer.append(
          createElement(
            "p",
            "free-delivery-hint",
            t("checkout_free_delivery_hint", { amount: formatMoney(Math.ceil(group.freeShortfall)) }),
          ),
        );
      }
      box.append(footer);
      checkoutStoreGroups.append(box);
    }

    pickupBox.hidden = !isPickup;
    deliveryBox.hidden = isPickup;

    // Summary totals
    if (sumStores) sumStores.textContent = String(totals.groups.length);
    sumOriginal.textContent = `${formatMoney(totals.originalTotal)} ₸`;
    sumSavings.textContent = totals.savings > 0 ? `−${formatMoney(totals.savings)} ₸` : "0 ₸";
    if (sumDelivery) {
      sumDelivery.textContent =
        totals.totalDeliveryFee === 0 ? t("checkout_delivery_free") : `${formatMoney(totals.totalDeliveryFee)} ₸`;
    }
    sumTotal.textContent = `${formatMoney(totals.grandTotal)} ₸`;

    syncPaymentPanels(totals.grandTotal);
    syncAuthControls();
  }

  function renderConfirmation(result = lastCheckoutResult) {
    if (!result) return;
    lastCheckoutResult = result;
    const orders = result.orders || [];
    const errors = result.errors || [];

    if (confirmSubtitle) {
      confirmSubtitle.textContent = t("confirm_subtitle", { count: orders.length });
    }
    if (confirmGrandTotal) {
      confirmGrandTotal.textContent = t("confirm_grand_total", { amount: formatMoney(result.grand_total) });
    }

    if (confirmErrorsBox) {
      if (errors.length > 0) {
        confirmErrorsBox.hidden = false;
        const lines = errors
          .map((e) => `<li><strong>${escapeHtml(e.store_name || "")}:</strong> ${escapeHtml(e.detail)}</li>`)
          .join("");
        confirmErrorsBox.innerHTML = `<p><strong>${escapeHtml(t("confirm_partial_errors"))}</strong></p><ul>${lines}</ul>`;
      } else {
        confirmErrorsBox.hidden = true;
        confirmErrorsBox.innerHTML = "";
      }
    }

    if (confirmOrdersList) {
      confirmOrdersList.replaceChildren(
        ...orders.map((order) => {
          const code = order.pickup_code || `OB-${order.id.slice(0, 8).toUpperCase()}`;
          const card = createElement("article", "surface confirm-card");

          const qrCol = createElement("div", "confirm-qr-col");
          const qrBox = createElement("div", "confirm-qr");
          qrBox.innerHTML = renderQrSvg(code);
          const codeEl = createElement("strong", "pickup-code", code);
          const statusEl = createElement("span", "seller-order-status", orderStatusLabel(order.status));
          statusEl.dataset.status = order.status;
          const payBadge = createElement("span", "pay-status-badge", paymentStatusLabel(order.payment_status));
          payBadge.dataset.payStatus = order.payment_status;
          qrCol.append(qrBox, codeEl, statusEl, payBadge);

          const body = createElement("div", "stack");
          const storeTitle = order.store?.name || order.store_name || "";
          const storeCity = order.store?.city || order.store_city || "";
          const storeAddr = order.store?.address || order.store_address || "";
          body.append(createElement("h2", "", storeTitle));

          const addrText =
            order.fulfillment_method === "delivery"
              ? `${fulfillmentLabel("delivery")}: ${order.delivery_address || ""} · ${storeCity}, ${storeAddr}`
              : `${fulfillmentLabel("pickup")}: ${storeCity}, ${storeAddr}`;
          body.append(createElement("p", "product-meta", addrText));

          const payMeta = [
            paymentMethodLabel(order.payment_method),
            order.payment_reference ? t("confirm_payment_ref", { ref: order.payment_reference }) : null,
            Number(order.delivery_fee) > 0
              ? t("confirm_delivery_fee", { amount: formatMoney(order.delivery_fee) })
              : null,
          ]
            .filter(Boolean)
            .join(" · ");
          body.append(createElement("p", "panel-help", payMeta));

          const ul = createElement("ul", "seller-order-items");
          ul.setAttribute("role", "list");
          for (const item of order.items || []) {
            ul.append(
              createElement(
                "li",
                "",
                `${item.product_name} × ${formatQty(item.quantity)} ${unitLabel(item.unit)} — ${formatMoney(item.line_total)} ₸`,
              ),
            );
          }
          body.append(ul);

          const totalLine = createElement("p", "product-price");
          totalLine.append(createElement("strong", "", `${formatMoney(order.total_amount)} ₸`));
          body.append(totalLine);

          const sav = Number(order.savings_amount || 0);
          if (sav > 0) {
            body.append(createElement("p", "savings-text", t("confirm_savings", { amount: formatMoney(sav) })));
          }

          card.append(qrCol, body);
          return card;
        }),
      );
    }
  }

  async function submitCheckout() {
    if (busy || cart.length === 0) return;
    if (getUser()?.role !== "buyer" || !getToken()) {
      syncAuthControls();
      return;
    }

    const fulfillment = getFulfillment();
    const deliveryAddr = fulfillment === "delivery" ? deliveryAddressInput.value.trim() : null;
    const deliveryPhone = deliveryPhoneInput?.value.trim() || null;
    if (fulfillment === "delivery" && !deliveryAddr) {
      setFeedback(checkoutFeedback, t("checkout_need_address"), "error");
      deliveryAddressInput.focus();
      return;
    }

    const paymentMethod = getPaymentMethod();
    let sandboxCard = null;
    if (paymentMethod === "card_sandbox") {
      const num = cardNumberInput.value.trim();
      const exp = cardExpiryInput.value.trim();
      const cvc = cardCvcInput.value.trim();
      if (!luhnCheck(num) || !/^\d{2}\/\d{2}$/.test(exp) || !/^\d{3,4}$/.test(cvc)) {
        setFeedback(checkoutFeedback, t("checkout_invalid_card"), "error");
        cardNumberInput.focus();
        return;
      }
      sandboxCard = { card_number: num, card_expiry: exp, card_cvc: cvc };
    }

    const body = {
      fulfillment_method: fulfillment,
      payment_method: paymentMethod,
      items: cart.map((item) => ({
        batch_id: item.batchId,
        quantity: String(item.quantity),
      })),
    };
    if (fulfillment === "delivery") body.delivery_address = deliveryAddr;
    if (deliveryPhone) body.delivery_phone = deliveryPhone;
    if (sandboxCard) body.sandbox_card = sandboxCard;

    busy = true;
    checkoutConfirm.disabled = true;
    setFeedback(checkoutFeedback, t("checkout_submitting"));
    try {
      const result = await api("/api/orders/checkout", {
        method: "POST",
        authorized: true,
        body,
      });
      cart = [];
      saveCart();
      setFeedback(checkoutFeedback);
      renderCheckout();
      renderConfirmation(result);
      onOrderCreated?.(result);
      onNavigate("confirmation");
    } catch (error) {
      setFeedback(checkoutFeedback, errorText(error), "error");
    } finally {
      busy = false;
      checkoutConfirm.disabled = false;
    }
  }

  // Event bindings
  document.querySelectorAll('input[name="fulfillment_method"]').forEach((radio) => {
    radio.addEventListener("change", () => renderCheckout());
  });
  document.querySelectorAll('input[name="payment_method"]').forEach((radio) => {
    radio.addEventListener("change", () => renderCheckout());
  });
  cardFillBtn?.addEventListener("click", () => {
    cardNumberInput.value = "4242 4242 4242 4242";
    cardExpiryInput.value = "12/28";
    cardCvcInput.value = "424";
    setFeedback(checkoutFeedback);
  });
  checkoutClear?.addEventListener("click", () => {
    cart = [];
    setFeedback(checkoutFeedback);
    saveCart();
    renderCheckout();
  });
  checkoutConfirm?.addEventListener("click", submitCheckout);
  checkoutLogin?.addEventListener("click", () => onRequireBuyerAuth("login"));
  checkoutRegister?.addEventListener("click", () => onRequireBuyerAuth("register"));

  detailAddCart?.addEventListener("click", () => {
    if (!activeDetailBatch) return;
    const res = addBatch(activeDetailBatch, detailQty.value);
    setFeedback(detailFeedback, res.message, res.ok ? "success" : "error");
  });
  detailBuyNow?.addEventListener("click", () => {
    if (!activeDetailBatch) return;
    const res = addBatch(activeDetailBatch, detailQty.value);
    if (!res.ok) setFeedback(detailFeedback, res.message, "error");
    else onNavigate("checkout");
  });
  detailFavBtn?.addEventListener("click", async () => {
    if (!activeDetailBatch) return;
    await onToggleFavorite?.(activeDetailBatch.batch_id);
    syncDetailActionButtons();
  });
  detailCompareBtn?.addEventListener("click", () => {
    if (!activeDetailBatch) return;
    onToggleCompare?.(activeDetailBatch);
    syncDetailActionButtons();
  });
  detailSwitchBuyer?.addEventListener("click", () => onRequireBuyerAuth("login", activeDetailBatch));

  updateBadge();

  async function refreshDetailLanguage() {
    if (!activeDetailBatch) return;
    try {
      const fresh = await api(
        `/api/catalog/${encodeURIComponent(activeDetailBatch.batch_id)}?lang=${encodeURIComponent(getLang())}`,
      );
      if (fresh) activeDetailBatch = fresh;
    } catch {
      // keep existing batch if offline
    }
    renderDetailContent();
  }

  return {
    addBatch,
    addBundle,
    openDetail,
    renderDetailContent,
    refreshDetailLanguage,
    syncDetailActionButtons,
    renderCheckout,
    renderConfirmation,
    syncAuthControls,
    updateBadge,
    count: () => cart.length,
  };
}
