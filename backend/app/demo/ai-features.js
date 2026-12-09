import {
  createProductImage,
  formatExpiryPill,
  formatMoney,
  formatQty,
  getLang,
  localizeCity,
  localizeProductName,
  localizeStoreName,
  setupDialogLightDismiss,
  t,
  unitLabel,
  venueTypeLabel,
} from "./i18n.js";

const DEFAULT_QUICK_PROMPTS = {
  kk: [
    "Мейрамханадан 2500 ₸ дейін кешкі ас жинап бер",
    "Бүгін мерзімі бітетін ең арзан тағамдар",
    "Жеңілдігі жоғары нан мен десерттер",
    "Екі адамға тиімді сет ұсын",
  ],
  ru: [
    "Собери ужин из ресторана до 2500 ₸",
    "Что истекает сегодня с максимальной скидкой?",
    "Лучшая выпечка и десерты к кофе",
    "Выгодный набор на двоих до 4000 ₸",
  ],
  en: [
    "Build a restaurant dinner under 2500 ₸",
    "Best deals expiring today",
    "Fresh bakery & desserts with high discount",
    "Value combo for two under 4000 ₸",
  ],
};

export function createAiFeatures({
  api,
  getUser,
  getToken,
  setFeedback,
  errorText,
  createElement,
  onAddBatch,
  onAddBundle,
  onOpenDetail,
  onNavigate,
  onCompareChange,
}) {
  const byId = (id) => document.getElementById(id);

  // Catalog AI Recommendations panel
  const aiSection = byId("ai-recommendations");
  const aiTitle = byId("ai-title");
  const aiMeta = byId("ai-meta");
  const aiProgressWrap = byId("ai-progress-wrap");
  const aiProgressFill = byId("ai-progress-fill");
  const aiState = byId("ai-state");
  const aiList = byId("ai-list");
  const aiRefresh = byId("ai-refresh");

  // AI Assistant modal
  const assistantDialog = byId("ai-assistant-dialog");
  const assistantForm = byId("ai-assistant-form");
  const assistantQuery = byId("ai-assistant-query");
  const assistantBudget = byId("ai-assistant-budget");
  const assistantVenue = byId("ai-assistant-venue");
  const assistantSubmit = byId("ai-assistant-submit");
  const assistantPrompts = byId("ai-quick-prompts");
  const assistantState = byId("ai-assistant-state");
  const assistantResult = byId("ai-assistant-result");
  const assistantAnswer = byId("ai-assistant-answer");
  const assistantStats = byId("ai-assistant-stats");
  const assistantPicks = byId("ai-assistant-picks");
  const assistantBundleActions = byId("ai-bundle-actions");
  const assistantAddBundle = byId("ai-add-bundle");
  const assistantAddBundleGo = byId("ai-add-bundle-go");
  const assistantClose = byId("ai-assistant-close");

  // WSM Comparison bar + modal
  const compareBar = byId("wsm-compare-bar");
  const compareCount = byId("wsm-bar-count");
  const comparePills = byId("wsm-bar-pills");
  const compareOpenBtn = byId("wsm-bar-open");
  const compareClearBtn = byId("wsm-bar-clear");

  const wsmDialog = byId("wsm-dialog");
  const wsmClose = byId("wsm-close");
  const wsmForm = byId("wsm-weights-form");
  const wsmDiscountInput = byId("wsm-w-discount");
  const wsmFreshnessInput = byId("wsm-w-freshness");
  const wsmPriceInput = byId("wsm-w-price");
  const wsmMeta = byId("wsm-meta");
  const wsmState = byId("wsm-state");
  const wsmResults = byId("wsm-results");

  let lastAssistantPicks = [];
  let lastPrompts = null;
  let assistantBusy = false;
  let aiReqSeq = 0;
  const compareMap = new Map();

  setupDialogLightDismiss(assistantDialog);
  setupDialogLightDismiss(wsmDialog);

  // ==================== 1. ALWAYS-VISIBLE AI RECOMMENDATIONS ====================

  function buildAiDealCard({ batch, badgeText, extraBadge = "", reasonText = "" }) {
    const card = createElement("article", "ai-card");
    const reg = Number(batch.regular_price);
    const disc = Number(batch.discount_price);
    const pct = reg > 0 && disc < reg ? Math.round(((reg - disc) / reg) * 100) : 0;
    const unit = unitLabel(batch.product.unit);
    const expPill = formatExpiryPill(batch.expires_at);

    const media = createElement("div", "ai-card-media");
    media.append(createProductImage(batch.product.image_url, batch.product.name));
    if (pct > 0) {
      media.append(createElement("span", "media-badge-discount", `−${pct}%`));
    }
    const expTag = createElement("span", "media-badge-expiry", expPill.text);
    expTag.dataset.urgent = String(expPill.urgent);
    media.append(expTag);
    media.addEventListener("click", () => onOpenDetail?.(batch));

    const body = createElement("div", "ai-card-body");
    const badges = createElement("div", "ai-card-badges");
    badges.append(createElement("span", "ai-badge", badgeText));
    if (extraBadge) {
      badges.append(createElement("span", "venue-pill-sm", extraBadge));
    }

    const pName = localizeProductName(batch.product.name);
    const sName = localizeStoreName(batch.store.name);
    const title = createElement("h4", "", pName);
    const meta = createElement(
      "p",
      "product-meta",
      `${sName} · ${venueTypeLabel(batch.store.store_type)}`,
    );

    const priceRow = createElement("div", "product-price ai-price");
    priceRow.append(createElement("strong", "", `${formatMoney(disc)} ₸`));
    if (reg > disc) priceRow.append(createElement("del", "", `${formatMoney(reg)} ₸`));
    priceRow.append(
      createElement("span", "ai-stock-inline", `${formatQty(batch.quantity_available)} ${unit}`),
    );

    body.append(badges, title, meta, priceRow);
    if (reasonText) {
      body.append(createElement("p", "ai-explanation", reasonText));
    }

    const actions = createElement("div", "card-actions");
    const role = getUser()?.role;
    if (role !== "seller" && role !== "admin") {
      const addBtn = createElement("button", "button button-primary button-small", t("card_add_cart"));
      addBtn.type = "button";
      addBtn.addEventListener("click", () => onAddBatch?.(batch));
      actions.append(addBtn);
    }
    const detBtn = createElement("button", "button button-outline button-small", t("card_details"));
    detBtn.type = "button";
    detBtn.addEventListener("click", () => onOpenDetail?.(batch));
    actions.append(detBtn);
    body.append(actions);

    card.append(media, body);
    return card;
  }

  async function loadRecommendations() {
    if (!aiSection) return;
    const reqId = ++aiReqSeq;
    aiSection.hidden = false;
    aiList.replaceChildren();
    if (aiProgressWrap) aiProgressWrap.hidden = true;
    setFeedback(aiState, t("ai_loading"));

    const user = getUser();
    const isBuyer = user?.role === "buyer" && Boolean(getToken());
    const lang = getLang();

    try {
      if (isBuyer) {
        aiTitle.textContent = t("ai_section_title_buyer");
        const data = await api(`/api/ai/recommendations?limit=4&lang=${encodeURIComponent(lang)}`, { authorized: true });
        if (reqId !== aiReqSeq) return;
        if (data.status === "ok" && data.items?.length > 0) {
          aiMeta.textContent = t("ai_section_sub_ready", { cur: data.current_interactions });
          setFeedback(aiState);
          aiList.replaceChildren(
            ...data.items.map((rec) =>
              buildAiDealCard({
                batch: rec.batch,
                badgeText: t("ai_score_badge", { score: Number(rec.score).toFixed(2) }),
                extraBadge:
                  rec.lift_vs_baseline > 0.01
                    ? t("ai_lift_badge", { lift: Number(rec.lift_vs_baseline).toFixed(2) })
                    : venueTypeLabel(rec.batch.store.store_type),
                reasonText: rec.explanation,
              }),
            ),
          );
          return;
        }

        // Honest progress + fallback items
        const cur = Number(data.current_interactions || 0);
        const req = Number(data.required_interactions || 3);
        aiMeta.textContent = t("ai_section_sub_progress", { cur, req });
        if (aiProgressWrap && aiProgressFill) {
          aiProgressWrap.hidden = false;
          const pct = Math.min(100, Math.round((cur / Math.max(1, req)) * 100));
          aiProgressFill.style.width = `${pct}%`;
        }
        const fallbacks = data.fallback_items || [];
        if (fallbacks.length > 0) {
          setFeedback(aiState, data.reason || "");
          aiList.replaceChildren(
            ...fallbacks.map((rec) =>
              buildAiDealCard({
                batch: rec.batch,
                badgeText: t("ai_score_badge", { score: Number(rec.score).toFixed(2) }),
                extraBadge: venueTypeLabel(rec.batch.store.store_type),
                reasonText: rec.explanation,
              }),
            ),
          );
        } else {
          setFeedback(aiState, data.reason || t("ai_empty"));
        }
      } else {
        // Guests, sellers, admins see public live AI Highlights
        aiTitle.textContent = t("ai_section_title_guest");
        aiMeta.textContent = t("ai_section_sub_guest");
        const data = await api(`/api/ai/highlights?lang=${encodeURIComponent(lang)}&limit=4`);
        if (reqId !== aiReqSeq) return;
        const items = data.items || [];
        if (!items.length) {
          setFeedback(aiState, t("ai_empty"));
          return;
        }
        setFeedback(aiState);
        aiList.replaceChildren(
          ...items.map((item) =>
            buildAiDealCard({
              batch: item.batch,
              badgeText: `${item.tag} · ${Number(item.score).toFixed(2)}`,
              extraBadge: venueTypeLabel(item.batch.store.store_type),
              reasonText: item.reason,
            }),
          ),
        );
      }
    } catch (error) {
      if (reqId !== aiReqSeq) return;
      setFeedback(aiState, errorText(error), "error");
    }
  }

  // ==================== 2. INTERACTIVE AI ASSISTANT MODAL ====================

  function renderQuickPrompts(prompts) {
    if (!assistantPrompts) return;
    const list = Array.isArray(prompts) && prompts.length ? prompts : DEFAULT_QUICK_PROMPTS[getLang()] || DEFAULT_QUICK_PROMPTS.kk;
    assistantPrompts.replaceChildren(
      ...list.map((promptText) => {
        const btn = createElement("button", "prompt-chip", promptText);
        btn.type = "button";
        btn.addEventListener("click", () => {
          assistantQuery.value = promptText;
          runAssistantQuery(promptText);
        });
        return btn;
      }),
    );
  }

  function openAssistant(initialQuery = "") {
    renderQuickPrompts(lastPrompts);
    if (initialQuery) {
      assistantQuery.value = initialQuery;
    }
    if (!assistantDialog.open) assistantDialog.showModal();
    assistantQuery.focus();
    if (initialQuery) {
      runAssistantQuery(initialQuery);
    }
  }

  async function runAssistantQuery(explicitQuery = null) {
    if (assistantBusy) return;
    const query = (explicitQuery ?? assistantQuery.value).trim();
    if (!query) return;

    const budgetVal = assistantBudget?.value.trim();
    const venueVal = assistantVenue?.value.trim();
    const body = {
      query,
      lang: getLang(),
    };
    if (budgetVal && Number(budgetVal) > 0) body.max_budget = Number(budgetVal);
    if (venueVal) body.store_type = venueVal;

    assistantBusy = true;
    assistantSubmit.disabled = true;
    setFeedback(assistantState, t("ai_modal_thinking"));

    try {
      const res = await api("/api/ai/assistant", {
        method: "POST",
        authorized: Boolean(getToken()),
        body,
      });
      setFeedback(assistantState);
      lastPrompts = res.quick_prompts || null;
      renderQuickPrompts(lastPrompts);

      assistantResult.hidden = false;
      assistantAnswer.textContent = res.answer || "";

      assistantStats.replaceChildren(
        createStatChip(t("ai_modal_bundle_total"), `${formatMoney(res.total_price_kzt)} ₸`),
        createStatChip(t("ai_modal_bundle_savings"), `−${formatMoney(res.total_savings_kzt)} ₸`, "savings"),
        createStatChip(t("ai_modal_food_saved"), `≈ ${res.estimated_food_saved_kg} kg`, "eco"),
      );

      const picks = res.picks || [];
      lastAssistantPicks = picks.map((p) => p.batch);
      assistantPicks.replaceChildren(
        ...picks.map((pick) => {
          const b = pick.batch;
          const pct = Math.round(Number(pick.match_score || 0) * 100);
          const item = createElement("article", "assistant-pick-card");

          const thumb = createElement("div", "assistant-pick-thumb");
          thumb.append(createProductImage(b.product.image_url, b.product.name));
          thumb.addEventListener("click", () => {
            assistantDialog.close();
            onOpenDetail?.(b);
          });

          const info = createElement("div", "assistant-pick-info");
          const top = createElement("div", "assistant-pick-top");
          top.append(
            createElement("span", "ai-badge", t("ai_modal_match", { pct })),
            createElement("span", "venue-pill-sm", venueTypeLabel(b.store.store_type)),
          );
          info.append(
            top,
            createElement("h4", "", localizeProductName(b.product.name)),
            createElement("p", "product-meta", `${localizeStoreName(b.store.name)} · ${localizeCity(b.store.city)}`),
            createElement("p", "ai-explanation", pick.why || ""),
          );

          const right = createElement("div", "assistant-pick-right");
          const price = createElement("div", "product-price ai-price");
          price.append(createElement("strong", "", `${formatMoney(b.discount_price)} ₸`));
          if (Number(b.regular_price) > Number(b.discount_price)) {
            price.append(createElement("del", "", `${formatMoney(b.regular_price)} ₸`));
          }
          right.append(price);

          const role = getUser()?.role;
          if (role !== "seller" && role !== "admin") {
            const addOne = createElement("button", "button button-outline button-small", t("card_add_cart"));
            addOne.type = "button";
            addOne.addEventListener("click", () => {
              onAddBatch?.(b);
              addOne.textContent = "✓";
            });
            right.append(addOne);
          }

          item.append(thumb, info, right);
          return item;
        }),
      );

      const role = getUser()?.role;
      const canBuy = role !== "seller" && role !== "admin" && lastAssistantPicks.length > 0;
      assistantBundleActions.hidden = !canBuy;
      if (canBuy) {
        assistantAddBundle.textContent = t("ai_modal_add_bundle", { count: lastAssistantPicks.length });
        assistantAddBundleGo.textContent = t("ai_modal_add_bundle_go");
      }
    } catch (error) {
      setFeedback(assistantState, errorText(error), "error");
    } finally {
      assistantBusy = false;
      assistantSubmit.disabled = false;
    }
  }

  function createStatChip(label, value, tone = "") {
    const chip = createElement("div", `ai-stat-chip ${tone}`);
    chip.append(createElement("span", "ai-stat-label", label), createElement("strong", "", value));
    return chip;
  }

  assistantForm?.addEventListener("submit", (e) => {
    e.preventDefault();
    runAssistantQuery();
  });
  assistantClose?.addEventListener("click", () => assistantDialog.close());
  assistantAddBundle?.addEventListener("click", () => {
    const count = onAddBundle?.(lastAssistantPicks) || 0;
    if (count > 0) {
      setFeedback(assistantState, t("ai_modal_bundle_added", { count }), "success");
    }
  });
  assistantAddBundleGo?.addEventListener("click", () => {
    const count = onAddBundle?.(lastAssistantPicks) || 0;
    if (count > 0) {
      assistantDialog.close();
      onNavigate?.("checkout");
    }
  });

  // ==================== 3. WSM SMART COMPARISON ====================

  function isCompared(batchId) {
    return compareMap.has(batchId);
  }

  function toggleCompare(batch) {
    if (!batch?.batch_id) return false;
    if (compareMap.has(batch.batch_id)) {
      compareMap.delete(batch.batch_id);
    } else {
      if (compareMap.size >= 6) {
        // drop oldest
        const firstKey = compareMap.keys().next().value;
        compareMap.delete(firstKey);
      }
      compareMap.set(batch.batch_id, batch);
    }
    renderCompareBar();
    onCompareChange?.();
    return compareMap.has(batch.batch_id);
  }

  function clearCompare() {
    compareMap.clear();
    renderCompareBar();
    onCompareChange?.();
  }

  function renderCompareBar() {
    if (!compareBar) return;
    const count = compareMap.size;
    compareBar.hidden = count === 0;
    if (count === 0) return;

    compareCount.textContent = t("wsm_bar_selected", { count });
    comparePills.replaceChildren(
      ...[...compareMap.values()].map((b) => {
        const pLabel = localizeProductName(b.product.name);
        const pill = createElement("span", "compare-pill");
        pill.append(createElement("span", "", pLabel));
        const rm = createElement("button", "compare-pill-rm", "×");
        rm.type = "button";
        rm.setAttribute("aria-label", `${t("checkout_remove")} ${pLabel}`);
        rm.addEventListener("click", () => toggleCompare(b));
        pill.append(rm);
        return pill;
      }),
    );

    compareOpenBtn.disabled = count < 2;
    compareOpenBtn.textContent = count < 2 ? t("wsm_bar_min_hint") : `${t("wsm_bar_compare")} (${count})`;
    compareClearBtn.textContent = t("wsm_bar_clear");
  }

  async function runWsmComparison() {
    const ids = [...compareMap.keys()];
    if (ids.length < 2) return;

    const wDisc = Math.max(0, Number(wsmDiscountInput.value) || 0);
    const wFresh = Math.max(0, Number(wsmFreshnessInput.value) || 0);
    const wPrice = Math.max(0, Number(wsmPriceInput.value) || 0);
    const total = wDisc + wFresh + wPrice;
    const weights =
      total > 0
        ? {
            discount: Number((wDisc / total).toFixed(4)),
            freshness: Number((wFresh / total).toFixed(4)),
            price: Number((wPrice / total).toFixed(4)),
          }
        : { discount: 0.45, freshness: 0.35, price: 0.2 };

    setFeedback(wsmState, t("wsm_loading"));
    wsmResults.replaceChildren();

    try {
      const data = await api(`/api/compare/wsm?lang=${encodeURIComponent(getLang())}`, {
        method: "POST",
        body: { batch_ids: ids, weights },
      });

      const excluded = (data.excluded_criteria || []).join(", ");
      const wu = data.weights_used || {};
      wsmMeta.textContent = `${t("wsm_excluded_note", { excluded: excluded || "distance" })} (${Math.round((wu.discount || 0) * 100)}% / ${Math.round((wu.freshness || 0) * 100)}% / ${Math.round((wu.price || 0) * 100)}%)`;

      if (data.status !== "ok" || !data.items?.length) {
        setFeedback(wsmState, data.reason || t("err_generic"), "error");
        return;
      }

      setFeedback(wsmState);
      wsmResults.replaceChildren(
        ...data.items.map((item) => {
          const b = item.batch;
          const isBest = item.rank === 1;
          const card = createElement("article", `wsm-card ${isBest ? "is-best" : ""}`);

          const thumb = createElement("div", "wsm-thumb");
          thumb.append(createProductImage(b.product.image_url, b.product.name));

          const info = createElement("div", "wsm-info");
          const top = createElement("div", "wsm-card-top");
          const rankBadge = createElement(
            "span",
            isBest ? "wsm-best-badge" : "wsm-rank-badge",
            isBest ? t("wsm_best_badge") : t("wsm_rank_badge", { rank: item.rank }),
          );
          const scoreBadge = createElement(
            "span",
            "ai-badge",
            t("wsm_score_label", { score: (Number(item.score) * 100).toFixed(1) }),
          );
          top.append(rankBadge, scoreBadge);

          info.append(
            top,
            createElement("h4", "", localizeProductName(b.product.name)),
            createElement(
              "p",
              "product-meta",
              `${localizeStoreName(b.store.name)} · ${formatMoney(b.discount_price)} ₸ (−${item.discount_percent}%) · ${item.hours_left}h`,
            ),
            createElement("p", "ai-explanation", item.explanation || ""),
          );

          const bars = createElement("div", "wsm-bars");
          bars.append(
            createMetricBar(t("wsm_weight_discount"), item.normalized?.discount ?? 0),
            createMetricBar(t("wsm_weight_freshness"), item.normalized?.freshness ?? 0),
            createMetricBar(t("wsm_weight_price"), item.normalized?.price ?? 0),
          );
          info.append(bars);

          const role = getUser()?.role;
          if (role !== "seller" && role !== "admin") {
            const btn = createElement("button", "button button-primary button-small", t("card_add_cart"));
            btn.type = "button";
            btn.addEventListener("click", () => {
              onAddBatch?.(b);
              wsmDialog.close();
            });
            info.append(btn);
          }

          card.append(thumb, info);
          return card;
        }),
      );
    } catch (error) {
      setFeedback(wsmState, errorText(error), "error");
    }
  }

  function createMetricBar(label, value01) {
    const pct = Math.max(0, Math.min(100, Math.round(Number(value01 || 0) * 100)));
    const row = createElement("div", "wsm-bar-row");
    row.append(
      createElement("span", "wsm-bar-label", label),
      (() => {
        const track = createElement("div", "wsm-bar-track");
        const fill = createElement("div", "wsm-bar-fill");
        fill.style.width = `${pct}%`;
        track.append(fill);
        return track;
      })(),
      createElement("span", "wsm-bar-val", `${pct}%`),
    );
    return row;
  }

  compareOpenBtn?.addEventListener("click", () => {
    if (compareMap.size < 2) return;
    if (!wsmDialog.open) wsmDialog.showModal();
    runWsmComparison();
  });
  compareClearBtn?.addEventListener("click", clearCompare);
  wsmClose?.addEventListener("click", () => wsmDialog.close());
  wsmForm?.addEventListener("submit", (e) => {
    e.preventDefault();
    runWsmComparison();
  });
  aiRefresh?.addEventListener("click", () => loadRecommendations());

  function onLanguageUpdated() {
    lastPrompts = null;
    renderQuickPrompts();
    renderCompareBar();
    loadRecommendations();
  }

  return {
    loadRecommendations,
    openAssistant,
    toggleCompare,
    isCompared,
    clearCompare,
    renderCompareBar,
    onLanguageUpdated,
  };
}
