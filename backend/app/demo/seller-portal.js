import {
  askConfirm,
  batchStatusLabel,
  createProductImage,
  formatDate,
  formatExpiryPill,
  formatMoney,
  formatQty,
  getLang,
  hoursUntil,
  riskLabel,
  setupDialogLightDismiss,
  t,
  unitLabel,
  venueTypeLabel,
} from "./i18n.js";

function toLocalDatetimeValue(dateObj) {
  const pad = (n) => String(n).padStart(2, "0");
  return `${dateObj.getFullYear()}-${pad(dateObj.getMonth() + 1)}-${pad(dateObj.getDate())}T${pad(dateObj.getHours())}:${pad(dateObj.getMinutes())}`;
}

export function createSellerPortal({
  api,
  uploadImage,
  getUser,
  getToken,
  getCategories,
  setFeedback,
  errorText,
  createElement,
  sellerOrders,
  onNavigateCatalogSearch,
  onCatalogMutated,
}) {
  const byId = (id) => document.getElementById(id);

  // Workspace gate
  const sellerGate = byId("seller-gate");
  const sellerGateMessage = byId("seller-gate-message");
  const sellerWorkspace = byId("seller-workspace");

  // Store elements
  const sellerFeedback = byId("seller-feedback");
  const storeDetails = byId("store-details");
  const storeTitle = byId("store-title");
  const storeTypeBadge = byId("store-type-badge");
  const storeStatusBadge = byId("store-status-badge");
  const storeLocation = byId("store-location");
  const storeExtra = byId("store-extra");
  const storeEditBtn = byId("store-edit-btn");
  const storeForm = byId("store-form");
  const storeCancelEditBtn = byId("store-cancel-edit");
  const storeActiveRow = byId("store-active-row");

  // Seller AI Insights
  const aiSummary = byId("seller-ai-summary");
  const aiRefreshBtn = byId("seller-ai-refresh");
  const aiFeedback = byId("seller-ai-feedback");
  const aiList = byId("seller-ai-list");

  // Publish batch form
  const batchPlaceholder = byId("batch-placeholder");
  const batchForm = byId("batch-form");
  const batchCategorySelect = byId("batch-category");
  const batchFileInput = byId("batch-photo-file");
  const batchImageUrlInput = byId("batch-image-url");
  const batchPhotoPreview = byId("batch-photo-preview");
  const batchUploadStatus = byId("batch-upload-status");
  const publishFeedback = byId("publish-feedback");
  const publishedLink = byId("published-link");

  // Existing batches list
  const batchesRefresh = byId("seller-batches-refresh");
  const batchesState = byId("seller-batches-state");
  const batchesFeedback = byId("seller-batches-feedback");
  const batchesList = byId("seller-batches-list");

  // Edit batch dialog
  const editDialog = byId("edit-batch-dialog");
  const editClose = byId("edit-batch-close");
  const editForm = byId("edit-batch-form");
  const editCategorySelect = byId("edit-batch-category");
  const editFileInput = byId("edit-batch-file");
  const editImageUrlInput = byId("edit-batch-image-url");
  const editPhotoPreview = byId("edit-batch-preview");
  const editUploadStatus = byId("edit-batch-upload-status");
  const editFeedback = byId("edit-batch-feedback");

  setupDialogLightDismiss(editDialog);

  let currentStore = null;
  let editingStore = false;
  let sellerBatches = [];
  let editingBatchId = null;
  let publishedBatch = null;
  let storeRequestGen = 0;

  function populateCategorySelects() {
    const cats = getCategories() || [];
    for (const select of [batchCategorySelect, editCategorySelect]) {
      if (!select) continue;
      const prev = select.value;
      select.replaceChildren();
      const emptyOpt = document.createElement("option");
      emptyOpt.value = "";
      emptyOpt.textContent = "—";
      select.append(emptyOpt);
      for (const cat of cats) {
        const opt = document.createElement("option");
        opt.value = cat.slug;
        opt.textContent = cat.name;
        select.append(opt);
      }
      if (prev) select.value = prev;
    }
  }

  function setDefaultExpiry() {
    const input = batchForm?.elements.namedItem("expires_at");
    if (input && !input.value) {
      const def = new Date(Date.now() + 12 * 3600 * 1000);
      input.value = toLocalDatetimeValue(def);
    }
  }

  function renderStoreView() {
    const store = currentStore;
    const showForm = !store || editingStore;
    storeForm.hidden = !showForm;
    storeDetails.hidden = showForm;
    if (storeCancelEditBtn) storeCancelEditBtn.hidden = !store;
    if (storeActiveRow) storeActiveRow.hidden = !store;

    if (store && !editingStore) {
      storeTitle.textContent = store.name;
      storeTypeBadge.textContent = venueTypeLabel(store.store_type);
      storeStatusBadge.textContent = store.is_active ? t("admin_active") : t("admin_inactive");
      storeStatusBadge.dataset.active = String(store.is_active);
      storeLocation.textContent = `${store.city} · ${store.address}`;
      const extraParts = [store.phone, store.working_hours, store.description].filter(Boolean);
      storeExtra.textContent = extraParts.join(" · ");
      storeExtra.hidden = extraParts.length === 0;
    }

    if (store && editingStore) {
      storeForm.elements.namedItem("name").value = store.name || "";
      storeForm.elements.namedItem("store_type").value = store.store_type || "restaurant";
      storeForm.elements.namedItem("city").value = store.city || "";
      storeForm.elements.namedItem("address").value = store.address || "";
      storeForm.elements.namedItem("phone").value = store.phone || "";
      storeForm.elements.namedItem("working_hours").value = store.working_hours || "";
      storeForm.elements.namedItem("description").value = store.description || "";
      storeForm.elements.namedItem("is_active").checked = Boolean(store.is_active);
    }

    const canPublish = Boolean(store && store.is_active);
    batchForm.hidden = !canPublish;
    batchPlaceholder.hidden = canPublish;
    batchPlaceholder.textContent = store ? t("seller_batch_inactive_store") : t("seller_batch_need_store");
    const submitBtn = batchForm.querySelector("button[type=submit]");
    if (submitBtn) submitBtn.disabled = !canPublish;
    if (canPublish) {
      populateCategorySelects();
      setDefaultExpiry();
    }
  }

  async function refresh() {
    const gen = ++storeRequestGen;
    const user = getUser();
    const isSeller = user?.role === "seller" && Boolean(getToken());

    sellerGate.hidden = isSeller;
    sellerWorkspace.hidden = !isSeller;
    if (sellerGateMessage) {
      sellerGateMessage.textContent = user && !isSeller ? t("seller_gate_wrong_role") : t("seller_gate_guest");
    }
    sellerGate.querySelectorAll("[data-auth]").forEach((btn) => {
      btn.hidden = Boolean(user);
    });
    if (!isSeller) return;

    editingStore = false;
    populateCategorySelects();
    sellerOrders.load();
    setFeedback(sellerFeedback, t("catalog_loading"));

    try {
      const store = await api("/api/seller/store", { authorized: true });
      if (gen !== storeRequestGen) return;
      currentStore = store;
      setFeedback(sellerFeedback);
      renderStoreView();
      void Promise.all([loadSellerBatches(), loadSellerInsights()]);
    } catch (error) {
      if (gen !== storeRequestGen) return;
      if (error.status === 404) {
        currentStore = null;
        setFeedback(sellerFeedback);
        renderStoreView();
        void loadSellerInsights();
        sellerBatches = [];
        renderSellerBatches();
      } else {
        setFeedback(sellerFeedback, errorText(error), "error");
      }
    }
  }

  // ==================== STORE CREATE / EDIT ====================

  storeEditBtn?.addEventListener("click", () => {
    editingStore = true;
    setFeedback(sellerFeedback);
    renderStoreView();
  });

  storeCancelEditBtn?.addEventListener("click", () => {
    editingStore = false;
    renderStoreView();
  });

  storeForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = storeForm.querySelector("button[type=submit]");
    btn.disabled = true;
    setFeedback(sellerFeedback);

    const fd = new FormData(storeForm);
    const body = {
      name: String(fd.get("name") || "").trim(),
      store_type: String(fd.get("store_type") || "restaurant"),
      city: String(fd.get("city") || "").trim(),
      address: String(fd.get("address") || "").trim(),
      phone: String(fd.get("phone") || "").trim() || null,
      working_hours: String(fd.get("working_hours") || "").trim() || null,
      description: String(fd.get("description") || "").trim() || null,
    };
    const isUpdate = Boolean(currentStore);
    if (isUpdate) {
      body.is_active = Boolean(storeForm.elements.namedItem("is_active")?.checked);
    }

    try {
      currentStore = await api("/api/seller/store", {
        method: isUpdate ? "PATCH" : "POST",
        authorized: true,
        body,
      });
      editingStore = false;
      renderStoreView();
      setFeedback(sellerFeedback, t("seller_store_saved"), "success");
      onCatalogMutated?.();
      void Promise.all([loadSellerBatches(), loadSellerInsights()]);
    } catch (error) {
      setFeedback(sellerFeedback, errorText(error), "error");
    } finally {
      btn.disabled = false;
    }
  });

  // ==================== IMAGE UPLOAD HELPER ====================

  async function handleFileUpload(fileInput, urlInput, previewEl, statusEl) {
    const file = fileInput?.files?.[0];
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) {
      setFeedback(statusEl, t("err_file_too_big"), "error");
      fileInput.value = "";
      return;
    }
    setFeedback(statusEl, t("seller_batch_uploading"));
    try {
      const res = await uploadImage(file);
      urlInput.value = res.image_url;
      updatePhotoPreview(previewEl, res.image_url);
      setFeedback(statusEl, t("seller_batch_uploaded"), "success");
    } catch (error) {
      setFeedback(statusEl, errorText(error), "error");
    }
  }

  function updatePhotoPreview(previewEl, url) {
    if (!previewEl) return;
    const trimmed = String(url || "").trim();
    if (!trimmed) {
      previewEl.hidden = true;
      previewEl.replaceChildren();
      return;
    }
    previewEl.hidden = false;
    previewEl.replaceChildren(createProductImage(trimmed, "Preview"));
  }

  batchFileInput?.addEventListener("change", () =>
    handleFileUpload(batchFileInput, batchImageUrlInput, batchPhotoPreview, batchUploadStatus),
  );
  batchImageUrlInput?.addEventListener("input", () =>
    updatePhotoPreview(batchPhotoPreview, batchImageUrlInput.value),
  );
  editFileInput?.addEventListener("change", () =>
    handleFileUpload(editFileInput, editImageUrlInput, editPhotoPreview, editUploadStatus),
  );
  editImageUrlInput?.addEventListener("input", () =>
    updatePhotoPreview(editPhotoPreview, editImageUrlInput.value),
  );

  // ==================== PUBLISH BATCH ====================

  batchForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(batchForm);
    const expiresAt = new Date(String(fd.get("expires_at") || ""));
    publishedLink.hidden = true;

    if (!Number.isFinite(expiresAt.getTime()) || expiresAt.getTime() <= Date.now()) {
      setFeedback(publishFeedback, t("err_future_expiry"), "error");
      return;
    }
    if (Number(fd.get("discount_price")) > Number(fd.get("regular_price"))) {
      setFeedback(publishFeedback, t("err_discount_gt_reg"), "error");
      return;
    }

    const btn = batchForm.querySelector("button[type=submit]");
    btn.disabled = true;
    setFeedback(publishFeedback);
    try {
      const product = {
        name: String(fd.get("product_name") || "").trim(),
        unit: String(fd.get("unit") || "portion"),
        description: String(fd.get("description") || "").trim() || null,
        image_url: String(fd.get("image_url") || "").trim() || null,
        category_slug: String(fd.get("category_slug") || "").trim() || null,
      };
      const result = await api("/api/seller/batches", {
        method: "POST",
        authorized: true,
        body: {
          product,
          quantity: String(fd.get("quantity")),
          regular_price: String(fd.get("regular_price")),
          discount_price: String(fd.get("discount_price")),
          expires_at: expiresAt.toISOString(),
        },
      });
      publishedBatch = result;
      batchForm.reset();
      updatePhotoPreview(batchPhotoPreview, "");
      setFeedback(batchUploadStatus);
      setDefaultExpiry();
      setFeedback(publishFeedback, t("seller_batch_published", { name: result.product.name }), "success");
      publishedLink.hidden = false;
      onCatalogMutated?.();
      void Promise.all([loadSellerBatches(), loadSellerInsights()]);
    } catch (error) {
      setFeedback(publishFeedback, errorText(error), "error");
    } finally {
      btn.disabled = false;
    }
  });

  publishedLink?.addEventListener("click", () => {
    if (publishedBatch) onNavigateCatalogSearch?.(publishedBatch.product.name);
  });

  // ==================== SELLER AI INSIGHTS ====================

  async function loadSellerInsights() {
    if (!aiList || getUser()?.role !== "seller" || !getToken()) return;
    setFeedback(aiFeedback, t("ai_loading"));
    try {
      const data = await api(`/api/ai/seller/insights?lang=${encodeURIComponent(getLang())}`, {
        authorized: true,
      });
      if (aiSummary) aiSummary.textContent = data.summary || "";
      setFeedback(aiFeedback);
      const items = data.insights || [];
      aiList.replaceChildren(
        ...items.map((ins) => {
          const card = createElement("article", "insight-card");
          card.dataset.risk = ins.risk_level;

          const top = createElement("div", "insight-top");
          const riskBadge = createElement("span", "risk-badge", riskLabel(ins.risk_level));
          riskBadge.dataset.risk = ins.risk_level;
          top.append(
            createElement("strong", "", ins.product_name),
            riskBadge,
          );

          const metrics = createElement(
            "p",
            "product-meta",
            `${formatMoney(ins.current_discount_price)} ₸ (−${ins.current_discount_percent}%) · ${ins.hours_left}h · ${Math.round(ins.remaining_ratio * 100)}% stock`,
          );
          const expl = createElement("p", "ai-explanation", ins.explanation);
          card.append(top, metrics, expl);

          if (ins.action === "lower_price") {
            const applyBtn = createElement(
              "button",
              "button button-primary button-small",
              t("seller_ai_apply", { price: formatMoney(ins.recommended_discount_price) }),
            );
            applyBtn.type = "button";
            applyBtn.addEventListener("click", async () => {
              applyBtn.disabled = true;
              try {
                await api(`/api/seller/batches/${encodeURIComponent(ins.batch_id)}`, {
                  method: "PATCH",
                  authorized: true,
                  body: { discount_price: String(ins.recommended_discount_price) },
                });
                setFeedback(
                  aiFeedback,
                  t("seller_ai_applied", {
                    name: ins.product_name,
                    price: formatMoney(ins.recommended_discount_price),
                  }),
                  "success",
                );
                onCatalogMutated?.();
                await Promise.all([loadSellerInsights(), loadSellerBatches()]);
              } catch (error) {
                setFeedback(aiFeedback, errorText(error), "error");
                applyBtn.disabled = false;
              }
            });
            card.append(applyBtn);
          } else {
            card.append(createElement("span", "insight-optimal", `✓ ${t("seller_ai_optimal")}`));
          }
          return card;
        }),
      );
    } catch (error) {
      setFeedback(aiFeedback, errorText(error), "error");
    }
  }

  aiRefreshBtn?.addEventListener("click", () => loadSellerInsights());

  // ==================== SELLER BATCHES LIST & CRUD ====================

  async function loadSellerBatches() {
    if (!batchesList || getUser()?.role !== "seller" || !getToken()) return;
    setFeedback(batchesState, t("catalog_loading"));
    try {
      sellerBatches = (await api("/api/seller/batches?limit=100", { authorized: true })) || [];
      renderSellerBatches();
    } catch (error) {
      setFeedback(batchesState, errorText(error), "error");
    }
  }

  function renderSellerBatches() {
    if (!batchesList) return;
    if (!sellerBatches.length) {
      batchesList.replaceChildren();
      setFeedback(batchesState, t("seller_batches_empty"));
      return;
    }
    setFeedback(batchesState);

    batchesList.replaceChildren(
      ...sellerBatches.map((b) => {
        const hrs = hoursUntil(b.expires_at);
        const expiringSoon = b.status === "active" && hrs > 0 && hrs < 8;
        const card = createElement("article", `seller-batch-card ${expiringSoon ? "is-expiring" : ""}`);

        const thumb = createElement("div", "seller-batch-thumb");
        thumb.append(createProductImage(b.product.image_url, b.product.name));

        const body = createElement("div", "seller-batch-body");
        const top = createElement("div", "seller-order-heading");
        const title = createElement("h3", "", b.product.name);
        const badges = createElement("div", "order-badges");
        const stBadge = createElement("span", "seller-order-status", batchStatusLabel(b.status));
        stBadge.dataset.batchStatus = b.status;
        badges.append(stBadge);
        if (expiringSoon) {
          badges.append(createElement("span", "urgency-pill", t("seller_batch_expiring_soon")));
        }
        top.append(title, badges);

        const unit = unitLabel(b.product.unit);
        const priceMeta = createElement(
          "p",
          "seller-order-meta",
          `${formatMoney(b.discount_price)} ₸ (← ${formatMoney(b.regular_price)} ₸) · ${formatQty(b.quantity_available)} / ${formatQty(b.quantity_total)} ${unit}`,
        );
        const expPill = formatExpiryPill(b.expires_at);
        const expMeta = createElement(
          "p",
          "seller-order-meta",
          `${formatDate(b.expires_at)} · ${expPill.text}${b.product.category_name ? ` · ${b.product.category_name}` : ""}`,
        );

        const actions = createElement("div", "card-actions");
        const editBtn = createElement("button", "button button-outline button-small", t("seller_batch_edit"));
        editBtn.type = "button";
        editBtn.addEventListener("click", () => openEditBatch(b));
        actions.append(editBtn);

        if (b.status === "active" || b.status === "paused") {
          const nextStatus = b.status === "active" ? "paused" : "active";
          const toggleBtn = createElement(
            "button",
            "button button-outline button-small",
            b.status === "active" ? t("seller_batch_pause") : t("seller_batch_resume"),
          );
          toggleBtn.type = "button";
          toggleBtn.addEventListener("click", () => toggleBatchStatus(b, nextStatus, toggleBtn));
          actions.append(toggleBtn);
        }

        const delBtn = createElement("button", "button button-danger-outline button-small", t("seller_batch_delete"));
        delBtn.type = "button";
        delBtn.addEventListener("click", () => deleteBatch(b, delBtn));
        actions.append(delBtn);

        body.append(top, priceMeta, expMeta, actions);
        card.append(thumb, body);
        return card;
      }),
    );
  }

  function openEditBatch(batch) {
    editingBatchId = batch.batch_id;
    populateCategorySelects();
    setFeedback(editFeedback);
    setFeedback(editUploadStatus);
    if (editFileInput) editFileInput.value = "";

    editForm.elements.namedItem("name").value = batch.product.name || "";
    editForm.elements.namedItem("unit").value = batch.product.unit || "portion";
    editForm.elements.namedItem("category_slug").value = batch.product.category_slug || "";
    editForm.elements.namedItem("description").value = batch.product.description || "";
    editForm.elements.namedItem("quantity_available").value = String(batch.quantity_available);
    editForm.elements.namedItem("regular_price").value = String(batch.regular_price);
    editForm.elements.namedItem("discount_price").value = String(batch.discount_price);
    editForm.elements.namedItem("expires_at").value = toLocalDatetimeValue(new Date(batch.expires_at));
    editForm.elements.namedItem("image_url").value = batch.product.image_url || "";
    updatePhotoPreview(editPhotoPreview, batch.product.image_url || "");

    if (!editDialog.open) editDialog.showModal();
  }

  editClose?.addEventListener("click", () => editDialog.close());

  editForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!editingBatchId) return;
    const fd = new FormData(editForm);
    const expiresAt = new Date(String(fd.get("expires_at") || ""));
    if (!Number.isFinite(expiresAt.getTime()) || expiresAt.getTime() <= Date.now()) {
      setFeedback(editFeedback, t("err_future_expiry"), "error");
      return;
    }
    if (Number(fd.get("discount_price")) > Number(fd.get("regular_price"))) {
      setFeedback(editFeedback, t("err_discount_gt_reg"), "error");
      return;
    }

    const btn = editForm.querySelector("button[type=submit]");
    btn.disabled = true;
    setFeedback(editFeedback);
    const payload = {
      name: String(fd.get("name") || "").trim(),
      unit: String(fd.get("unit") || "portion"),
      description: String(fd.get("description") || "").trim() || "",
      quantity_available: String(fd.get("quantity_available")),
      regular_price: String(fd.get("regular_price")),
      discount_price: String(fd.get("discount_price")),
      expires_at: expiresAt.toISOString(),
    };
    const imgUrl = String(fd.get("image_url") || "").trim();
    if (imgUrl) payload.image_url = imgUrl;
    const catSlug = String(fd.get("category_slug") || "").trim();
    if (catSlug) payload.category_slug = catSlug;

    try {
      await api(`/api/seller/batches/${encodeURIComponent(editingBatchId)}`, {
        method: "PATCH",
        authorized: true,
        body: payload,
      });
      editDialog.close();
      onCatalogMutated?.();
      await Promise.all([loadSellerBatches(), loadSellerInsights()]);
    } catch (error) {
      setFeedback(editFeedback, errorText(error), "error");
    } finally {
      btn.disabled = false;
    }
  });

  async function toggleBatchStatus(batch, nextStatus, btn) {
    btn.disabled = true;
    setFeedback(batchesFeedback);
    try {
      await api(`/api/seller/batches/${encodeURIComponent(batch.batch_id)}`, {
        method: "PATCH",
        authorized: true,
        body: { status: nextStatus },
      });
      onCatalogMutated?.();
      await Promise.all([loadSellerBatches(), loadSellerInsights()]);
    } catch (error) {
      setFeedback(batchesFeedback, errorText(error), "error");
      btn.disabled = false;
    }
  }

  async function deleteBatch(batch, btn) {
    const ok = await askConfirm(t("seller_batch_delete_confirm", { name: batch.product.name }), {
      okLabel: t("seller_batch_delete"),
      danger: true,
    });
    if (!ok) return;
    btn.disabled = true;
    setFeedback(batchesFeedback);
    try {
      await api(`/api/seller/batches/${encodeURIComponent(batch.batch_id)}`, {
        method: "DELETE",
        authorized: true,
      });
      onCatalogMutated?.();
      await Promise.all([loadSellerBatches(), loadSellerInsights()]);
    } catch (error) {
      setFeedback(batchesFeedback, errorText(error), "error");
      btn.disabled = false;
    }
  }

  batchesRefresh?.addEventListener("click", () => loadSellerBatches());

  function reset() {
    storeRequestGen += 1;
    currentStore = null;
    editingStore = false;
    sellerBatches = [];
    publishedBatch = null;
    publishedLink.hidden = true;
    storeForm?.reset();
    batchForm?.reset();
    updatePhotoPreview(batchPhotoPreview, "");
    setFeedback(sellerFeedback);
    setFeedback(publishFeedback);
    setFeedback(aiFeedback);
    setFeedback(batchesFeedback);
    aiList?.replaceChildren();
    batchesList?.replaceChildren();
  }

  function onLanguageUpdated() {
    if (getUser()?.role === "seller" && !sellerWorkspace.hidden) {
      renderStoreView();
      renderSellerBatches();
      sellerOrders.render();
      void loadSellerInsights();
    }
  }

  return {
    refresh,
    reset,
    populateCategorySelects,
    onLanguageUpdated,
  };
}
