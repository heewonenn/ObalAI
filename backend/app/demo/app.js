import { createAdminPanel } from "./admin.js";
import { createAiFeatures } from "./ai-features.js";
import { createBuyerPortal } from "./buyer-portal.js";
import { createCheckout } from "./checkout.js";
import {
  applyStaticTranslations,
  createProductImage,
  formatDate,
  formatExpiryPill,
  formatMoney,
  formatQty,
  getLang,
  initConfirmDialog,
  localizeCategoryName,
  localizeCity,
  localizeProductDesc,
  localizeProductName,
  localizeStoreName,
  onLangChange,
  roleLabel,
  setLang,
  setupDialogLightDismiss,
  t,
  translateError,
  unitLabel,
  venueTypeLabel,
} from "./i18n.js";
import { createSellerOrders } from "./seller-orders.js";
import { createSellerPortal } from "./seller-portal.js";

const byId = (id) => document.getElementById(id);

// Views
const catalogView = byId("catalog-view");
const detailView = byId("detail-view");
const checkoutView = byId("checkout-view");
const confirmationView = byId("confirmation-view");
const buyerView = byId("buyer-view");
const sellerView = byId("seller-view");
const adminView = byId("admin-view");

// Header & session controls
const navBuyerLink = byId("nav-buyer-link");
const navAdminLink = byId("nav-admin-link");
const sessionLabel = byId("session-label");
const signInBtn = byId("sign-in");
const signOutBtn = byId("sign-out");

// Auth dialog
const authDialog = byId("auth-dialog");
const authTitle = byId("auth-title");
const authContext = byId("auth-context");
const authForm = byId("auth-form");
const authRegisterFields = byId("auth-register-fields");
const authConfirmWrap = byId("auth-confirm-wrap");
const authRoleFieldset = byId("auth-role");
const authSellerStore = byId("auth-seller-store");
const authSubmit = byId("auth-submit");
const authToggle = byId("auth-toggle");
const authFeedback = byId("auth-feedback");

// Catalog controls
const catalogSearch = byId("catalog-search");
const catalogFilters = byId("catalog-filters");
const filterCategorySelect = byId("filter-category");
const categoryPills = byId("category-pills");
const filtersReset = byId("filters-reset");
const venuePills = byId("venue-pills");
const catalogList = byId("catalog-list");
const catalogState = byId("catalog-state");
const catalogCount = byId("catalog-count");
const catalogClear = byId("catalog-clear");
const catalogMore = byId("catalog-more");
const catalogBookingFeedback = byId("catalog-booking-feedback");

const TOKEN_KEY = "obalai.demo.token";
const PAGE_SIZE = 24;

let token = readToken();
let user = null;
let view = "catalog";
let authMode = "login";
let authBusy = false;
let returnToCheckoutAfterAuth = false;
let categories = [];
let selectedVenueType = "";
let catalogOffset = 0;
let catalogQuery = "";
let catalogRequest = null;
let loadedBatches = [];

function readToken() {
  try {
    return localStorage.getItem(TOKEN_KEY) || sessionStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

function persistToken(nextToken) {
  try {
    if (nextToken) {
      localStorage.setItem(TOKEN_KEY, nextToken);
      sessionStorage.setItem(TOKEN_KEY, nextToken);
    } else {
      localStorage.removeItem(TOKEN_KEY);
      sessionStorage.removeItem(TOKEN_KEY);
    }
  } catch {
    // ignore storage failures
  }
}

class ApiError extends Error {
  constructor(status, detail) {
    super("API request failed");
    this.status = status;
    this.detail = detail;
  }
}

async function api(path, { method = "GET", body, authorized = false, signal, idempotencyKey } = {}) {
  const requestToken = authorized ? token : null;
  const headers = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (requestToken) headers.Authorization = `Bearer ${requestToken}`;
  if (idempotencyKey) headers["Idempotency-Key"] = idempotencyKey;

  const response = await fetch(path, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
    signal,
  });
  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    let detail = err.detail;
    if (Array.isArray(detail) && detail.length > 0) {
      detail = detail.map((d) => d.msg || "").filter(Boolean).join("; ");
    }
    if (response.status === 401 && requestToken && requestToken === token) {
      saveSession(null, null);
      if (view === "seller" || view === "buyer" || view === "admin") navigate("catalog");
    }
    throw new ApiError(response.status, detail);
  }
  return response.json();
}

async function uploadImage(file) {
  const formData = new FormData();
  formData.append("file", file);
  const headers = { Accept: "application/json" };
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch("/api/uploads/image", {
    method: "POST",
    headers,
    body: formData,
  });
  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new ApiError(response.status, err.detail);
  }
  return response.json();
}

function errorText(error) {
  return translateError(error);
}

function setFeedback(element, message = "", tone = "") {
  if (!element) return;
  element.textContent = message;
  element.hidden = !message;
  element.dataset.tone = tone;
}

function createElement(tag, className, value) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (value !== undefined) element.textContent = value;
  return element;
}

function field(form, name) {
  return form?.elements.namedItem(name);
}

function formValues(form) {
  return Object.fromEntries(new FormData(form));
}

// ==================== SUB-MODULES ====================

const sellerOrders = createSellerOrders({
  api,
  setFeedback,
  errorText,
  createElement,
});

const sellerPortal = createSellerPortal({
  api,
  uploadImage,
  getUser: () => user,
  getToken: () => token,
  getCategories: () => categories,
  setFeedback,
  errorText,
  createElement,
  sellerOrders,
  onNavigateCatalogSearch: (name) => {
    if (catalogSearch) field(catalogSearch, "q").value = name;
    navigate("catalog", true);
  },
  onCatalogMutated: () => {
    aiFeatures.loadRecommendations();
  },
});

const buyerPortal = createBuyerPortal({
  api,
  getUser: () => user,
  getToken: () => token,
  setFeedback,
  errorText,
  createElement,
  onAddBatch: (batch) => handleAddToCart(batch),
  onOpenDetail: (batch) => checkout.openDetail(batch),
  onUserUpdated: (updatedUser) => {
    user = updatedUser;
    renderSession();
  },
  onFavoritesChanged: () => {
    renderCatalogCards();
    checkout.syncDetailActionButtons();
  },
  onAiRefresh: () => aiFeatures.loadRecommendations(),
});

const adminPanel = createAdminPanel({
  api,
  getUser: () => user,
  getToken: () => token,
  setFeedback,
  errorText,
  createElement,
});

const aiFeatures = createAiFeatures({
  api,
  getUser: () => user,
  getToken: () => token,
  setFeedback,
  errorText,
  createElement,
  onAddBatch: (batch) => handleAddToCart(batch),
  onAddBundle: (batches) => checkout.addBundle(batches),
  onOpenDetail: (batch) => checkout.openDetail(batch),
  onNavigate: navigate,
  onCompareChange: () => {
    renderCatalogCards();
    checkout.syncDetailActionButtons();
  },
});

const checkout = createCheckout({
  api,
  getUser: () => user,
  getToken: () => token,
  setFeedback,
  errorText,
  createElement,
  onNavigate: navigate,
  onRequireBuyerAuth: (mode, batch) => {
    if (batch) checkout.addBatch(batch);
    returnToCheckoutAfterAuth = true;
    openAuth(mode, "buyer", { context: t("checkout_auth_guest") });
  },
  onOrderCreated: () => {
    loadCatalog();
    aiFeatures.loadRecommendations();
  },
  isFavorite: (id) => buyerPortal.isFavorite(id),
  onToggleFavorite: (id) => handleToggleFavorite(id),
  isCompared: (id) => aiFeatures.isCompared(id),
  onToggleCompare: (batch) => aiFeatures.toggleCompare(batch),
});

// ==================== SHARED ACTIONS ====================

function handleAddToCart(batch) {
  const res = checkout.addBatch(batch);
  setFeedback(
    catalogBookingFeedback,
    res.message,
    res.ok ? "success" : "error",
  );
  return res;
}

async function handleToggleFavorite(batchId) {
  const res = await buyerPortal.toggleFavorite(batchId);
  if (res?.requireLogin) {
    openAuth("login", "buyer", { context: t("card_fav_login_hint") });
  } else if (res && !res.ok && res.message) {
    setFeedback(catalogBookingFeedback, res.message, "error");
  }
}

// ==================== SESSION & AUTH ====================

function saveSession(nextToken, nextUser) {
  token = nextToken;
  user = nextUser;
  persistToken(nextToken);
  sellerOrders.reset();
  sellerPortal.reset();
  buyerPortal.reset();
  adminPanel.reset();
  setFeedback(catalogBookingFeedback);
  renderSession();
  if (user?.role === "buyer" && token) {
    void buyerPortal.loadFavoriteIds();
  }
}

function renderSession() {
  signInBtn.hidden = user !== null;
  signOutBtn.hidden = user === null;
  sessionLabel.hidden = user === null;

  if (navBuyerLink) navBuyerLink.hidden = user?.role !== "buyer";
  if (navAdminLink) navAdminLink.hidden = user?.role !== "admin";

  if (user) {
    const display = user.full_name || user.email;
    sessionLabel.textContent = `${roleLabel(user.role)} · ${display}`;
  } else {
    sessionLabel.textContent = "";
  }

  checkout.syncAuthControls();
  checkout.updateBadge();
  aiFeatures.loadRecommendations();
}

function syncSellerRegistrationFields() {
  const registering = authMode === "register";
  const selectedRole = authForm.querySelector('input[name="role"]:checked')?.value || "buyer";
  if (authSellerStore) {
    authSellerStore.hidden = !(registering && selectedRole === "seller");
  }
}

function setAuthMode(mode, role) {
  authMode = mode === "register" ? "register" : "login";
  const registering = authMode === "register";

  authTitle.textContent = registering ? t("auth_register_title") : t("auth_login_title");
  authRegisterFields.hidden = !registering;
  authConfirmWrap.hidden = !registering;
  authRoleFieldset.hidden = !registering;

  authForm.querySelectorAll("[name=role]").forEach((input) => {
    input.disabled = !registering;
  });
  if (role && registering) {
    const radio = authForm.querySelector(`input[name="role"][value="${role}"]`);
    if (radio) radio.checked = true;
  }

  const passwordInput = field(authForm, "password");
  const confirmInput = field(authForm, "confirm_password");
  passwordInput.autocomplete = registering ? "new-password" : "current-password";
  passwordInput.minLength = registering ? 8 : 1;
  if (confirmInput) {
    confirmInput.required = registering;
    confirmInput.disabled = !registering;
  }

  authSubmit.textContent = registering ? t("auth_register_btn") : t("auth_login_btn");
  authToggle.textContent = registering ? t("auth_switch_to_login") : t("auth_switch_to_register");
  syncSellerRegistrationFields();
}

function openAuth(mode = "login", role = view === "seller" ? "seller" : "buyer", { context = "" } = {}) {
  if (authBusy) return;
  authForm.reset();
  setAuthMode(mode, role);
  setFeedback(authContext, context);
  setFeedback(authFeedback);
  if (!authDialog.open) authDialog.showModal();
  const focusTarget = authMode === "register" ? field(authForm, "full_name") : field(authForm, "email");
  focusTarget?.focus();
}

function closeAuth() {
  if (authBusy) return;
  if (authDialog.open) authDialog.close();
  authForm.reset();
  setFeedback(authContext);
  setFeedback(authFeedback);
}

setupDialogLightDismiss(authDialog, () => !authBusy);

authForm?.addEventListener("change", (e) => {
  if (e.target.name === "role") syncSellerRegistrationFields();
});

authForm?.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (authBusy) return;

  const vals = formValues(authForm);
  const email = String(vals.email || "").trim();
  const password = String(vals.password || "");
  if (authMode === "register" && password !== String(vals.confirm_password || "")) {
    setFeedback(authFeedback, t("auth_pw_mismatch"), "error");
    return;
  }

  const goCheckout = returnToCheckoutAfterAuth;
  authBusy = true;
  authSubmit.disabled = true;
  authToggle.disabled = true;
  setFeedback(authFeedback);

  let signedIn = false;
  let registered = false;
  try {
    if (authMode === "register") {
      const regBody = {
        email,
        password,
        role: vals.role || "buyer",
      };
      if (String(vals.full_name || "").trim()) regBody.full_name = String(vals.full_name).trim();
      if (String(vals.phone || "").trim()) regBody.phone = String(vals.phone).trim();
      if (regBody.role === "seller") {
        const sName = String(vals.store_name || "").trim();
        const sCity = String(vals.store_city || "").trim();
        const sAddr = String(vals.store_address || "").trim();
        if (sName && sCity && sAddr) {
          regBody.store_name = sName;
          regBody.store_type = vals.store_type || "restaurant";
          regBody.store_city = sCity;
          regBody.store_address = sAddr;
        }
      }
      await api("/api/auth/register", { method: "POST", body: regBody });
      registered = true;
    }

    const result = await api("/api/auth/login", {
      method: "POST",
      body: { email, password },
    });
    saveSession(result.access_token, result.user);
    signedIn = true;
  } catch (error) {
    if (registered) setAuthMode("login");
    setFeedback(authFeedback, errorText(error), "error");
  } finally {
    authBusy = false;
    authSubmit.disabled = false;
    authToggle.disabled = false;
  }

  if (signedIn) {
    returnToCheckoutAfterAuth = false;
    closeAuth();
    if (goCheckout && user?.role === "buyer") {
      navigate("checkout");
    } else if (user?.role === "admin") {
      navigate("admin");
    } else if (user?.role === "seller") {
      navigate("seller");
    } else if (view === "checkout") {
      checkout.renderCheckout();
    } else if (view === "detail") {
      checkout.renderDetailContent();
    } else {
      loadCatalog();
    }
  }
});

authToggle?.addEventListener("click", () => {
  setAuthMode(authMode === "login" ? "register" : "login");
  setFeedback(authFeedback);
});
authDialog?.addEventListener("cancel", (e) => {
  if (authBusy) e.preventDefault();
});

// ==================== CATEGORIES & CATALOG ====================

async function loadCategories() {
  try {
    categories = (await api(`/api/categories?lang=${encodeURIComponent(getLang())}`)) || [];
    renderCategoryOptions();
    renderCategoryPills();
    sellerPortal.populateCategorySelects();
  } catch {
    categories = [];
  }
}

function renderCategoryOptions() {
  if (!filterCategorySelect) return;
  const prev = filterCategorySelect.value;
  filterCategorySelect.replaceChildren();
  const allOpt = document.createElement("option");
  allOpt.value = "";
  allOpt.textContent = t("filter_all_categories");
  filterCategorySelect.append(allOpt);
  for (const cat of categories) {
    const opt = document.createElement("option");
    opt.value = cat.slug;
    opt.textContent = cat.icon ? `${cat.icon} ${cat.name}` : cat.name;
    filterCategorySelect.append(opt);
  }
  if (prev) filterCategorySelect.value = prev;
}

function renderCategoryPills() {
  if (!categoryPills) return;
  const currentSlug = filterCategorySelect?.value || "";
  const totalCount = categories.reduce((acc, c) => acc + Number(c.active_count || 0), 0);
  const frag = document.createDocumentFragment();

  const makePill = (slug, label, count) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `category-pill ${currentSlug === slug ? "active" : ""}`;
    btn.dataset.categorySlug = slug;
    const textSpan = createElement("span", "", label);
    btn.append(textSpan);
    if (count > 0) {
      btn.append(createElement("span", "category-pill-count", String(count)));
    }
    return btn;
  };

  frag.append(makePill("", t("category_catalog_all"), totalCount));
  for (const cat of categories) {
    const label = cat.icon ? `${cat.icon} ${cat.name}` : cat.name;
    frag.append(makePill(cat.slug, label, Number(cat.active_count || 0)));
  }
  categoryPills.replaceChildren(frag);
}

function syncCategoryPillState() {
  if (!categoryPills) return;
  const currentSlug = filterCategorySelect?.value || "";
  categoryPills.querySelectorAll("[data-category-slug]").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.categorySlug === currentSlug);
  });
}

function buildProductCard(batch) {
  const card = createElement("article", "product-card");
  const reg = Number(batch.regular_price);
  const disc = Number(batch.discount_price);
  const pct = reg > 0 && disc < reg ? Math.round(((reg - disc) / reg) * 100) : 0;
  const unit = unitLabel(batch.product.unit);
  const expPill = formatExpiryPill(batch.expires_at);

  // Media header (4:3 photo + overlays)
  const media = createElement("div", "product-media");
  const img = createProductImage(batch.product.image_url, batch.product.name);
  media.append(img);

  if (pct > 0) {
    media.append(createElement("span", "media-badge-discount", `−${pct}%`));
  }
  const expBadge = createElement("span", "media-badge-expiry", expPill.text);
  expBadge.dataset.urgent = String(expPill.urgent);
  media.append(expBadge);

  const isFav = buyerPortal.isFavorite(batch.batch_id);
  const favBtn = createElement("button", `fav-icon-btn ${isFav ? "is-fav" : ""}`, isFav ? "♥" : "♡");
  favBtn.type = "button";
  favBtn.setAttribute("aria-label", isFav ? t("card_fav_remove") : t("card_fav_add"));
  favBtn.setAttribute("aria-pressed", String(isFav));
  favBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    handleToggleFavorite(batch.batch_id);
  });
  media.append(favBtn);

  media.addEventListener("click", () => checkout.openDetail(batch));

  // Card body
  const copy = createElement("div", "product-copy");

  const pName = localizeProductName(batch.product.name);
  const pDesc = localizeProductDesc(batch.product.name, batch.product.description);
  const cName = localizeCategoryName(batch.product.category_slug, batch.product.category_name);
  const sName = localizeStoreName(batch.store.name);
  const sCity = localizeCity(batch.store.city);

  const tagsRow = createElement("div", "card-tags");
  tagsRow.append(createElement("span", "venue-pill-sm", venueTypeLabel(batch.store.store_type)));
  if (cName) {
    tagsRow.append(createElement("span", "category-pill-sm", cName));
  }
  copy.append(tagsRow);

  const titleEl = createElement("h3", "", pName);
  titleEl.addEventListener("click", () => checkout.openDetail(batch));
  titleEl.style.cursor = "pointer";
  copy.append(titleEl);

  if (pDesc) {
    copy.append(createElement("p", "product-description", pDesc));
  }

  copy.append(createElement("p", "product-meta", `${sName} · ${sCity}`));

  const price = createElement("div", "product-price");
  price.append(createElement("strong", "", `${formatMoney(disc)} ₸`));
  if (reg > disc) price.append(createElement("del", "", `${formatMoney(reg)} ₸`));
  copy.append(price);

  copy.append(
    createElement("p", "product-stock", t("card_stock", { qty: formatQty(batch.quantity_available), unit })),
    createElement("p", "product-expiry", t("card_expires", { date: formatDate(batch.expires_at) })),
  );

  const actions = createElement("div", "card-actions");
  const role = user?.role;
  if (role === "seller" || role === "admin") {
    const detBtn = createElement("button", "button button-outline button-small", t("card_details"));
    detBtn.type = "button";
    detBtn.addEventListener("click", () => checkout.openDetail(batch));
    actions.append(detBtn);
  } else {
    const addBtn = createElement("button", "button button-primary button-small", t("card_add_cart"));
    addBtn.type = "button";
    addBtn.addEventListener("click", () => handleAddToCart(batch));

    const detBtn = createElement("button", "button button-outline button-small", t("card_details"));
    detBtn.type = "button";
    detBtn.addEventListener("click", () => checkout.openDetail(batch));

    actions.append(addBtn, detBtn);
  }

  const compared = aiFeatures.isCompared(batch.batch_id);
  const cmpBtn = createElement(
    "button",
    `button button-compare button-small ${compared ? "is-active" : ""}`,
    compared ? `✓ ${t("card_comparing")}` : `⇄ ${t("card_compare")}`,
  );
  cmpBtn.type = "button";
  cmpBtn.setAttribute("aria-pressed", String(compared));
  cmpBtn.addEventListener("click", () => aiFeatures.toggleCompare(batch));
  actions.append(cmpBtn);

  copy.append(actions);
  card.append(media, copy);
  return card;
}

function renderCatalogCards() {
  if (!catalogList) return;
  catalogList.replaceChildren(...loadedBatches.map(buildProductCard));
  catalogCount.textContent = t("catalog_count", { count: loadedBatches.length });
  catalogCount.hidden = loadedBatches.length === 0;
}

async function loadCatalog({ append = false } = {}) {
  catalogRequest?.abort();
  const request = new AbortController();
  catalogRequest = request;

  if (!append) {
    catalogOffset = 0;
    catalogQuery = field(catalogSearch, "q").value.trim();
    loadedBatches = [];
    catalogList.replaceChildren();
    catalogCount.hidden = true;
  }

  catalogClear.hidden = catalogQuery.length === 0;
  if (catalogMore) catalogMore.hidden = true;
  setFeedback(catalogState, t("catalog_loading"), "loading");

  const fv = catalogFilters ? formValues(catalogFilters) : {};
  const categoryFilter = String(fv.category || "").trim();
  const cityFilter = String(fv.city || "").trim();
  const unitFilter = String(fv.unit || "").trim();
  const maxPriceFilter = String(fv.max_price || "").trim();
  const minDiscountFilter = String(fv.min_discount || "").trim();
  const sortFilter = String(fv.sort || "expires_asc").trim();

  const hasFilters = Boolean(
    catalogQuery ||
      selectedVenueType ||
      categoryFilter ||
      cityFilter ||
      unitFilter ||
      maxPriceFilter ||
      minDiscountFilter,
  );

  const params = new URLSearchParams({
    limit: String(PAGE_SIZE),
    offset: String(catalogOffset),
    sort: sortFilter,
    lang: getLang(),
  });
  if (catalogQuery) params.set("q", catalogQuery);
  if (selectedVenueType) params.set("store_type", selectedVenueType);
  if (categoryFilter) params.set("category", categoryFilter);
  if (cityFilter) params.set("city", cityFilter);
  if (unitFilter) params.set("unit", unitFilter);
  if (maxPriceFilter) params.set("max_price", maxPriceFilter);
  if (minDiscountFilter) params.set("min_discount", minDiscountFilter);

  try {
    const batches = await api(`/api/catalog?${params}`, { signal: request.signal });
    if (catalogRequest !== request) return;
    loadedBatches = append ? [...loadedBatches, ...batches] : batches;
    catalogOffset = loadedBatches.length;
    renderCatalogCards();
    if (catalogMore) catalogMore.hidden = batches.length < PAGE_SIZE;

    if (loadedBatches.length === 0) {
      setFeedback(catalogState, hasFilters ? t("catalog_empty_filtered") : t("catalog_empty"), "empty");
    } else {
      setFeedback(catalogState);
    }
  } catch (error) {
    if (error.name === "AbortError" || catalogRequest !== request) return;
    if (append && catalogMore) catalogMore.hidden = false;
    setFeedback(catalogState, errorText(error), "error");
  }
}

// ==================== ROUTING / NAVIGATION ====================

function showView(nextView) {
  const valid = new Set(["catalog", "detail", "checkout", "confirmation", "buyer", "seller", "admin"]);
  let target = valid.has(nextView) ? nextView : "catalog";
  if (target === "buyer" && user?.role !== "buyer") target = "catalog";
  if (target === "admin" && user?.role !== "admin") target = "catalog";

  view = target;
  catalogView.hidden = view !== "catalog";
  detailView.hidden = view !== "detail";
  checkoutView.hidden = view !== "checkout";
  confirmationView.hidden = view !== "confirmation";
  buyerView.hidden = view !== "buyer";
  sellerView.hidden = view !== "seller";
  adminView.hidden = view !== "admin";

  document.querySelectorAll("nav [data-view]").forEach((link) => {
    const active = link.dataset.view === view || (view === "detail" && link.dataset.view === "catalog");
    if (active) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });

  const navCart = byId("nav-cart");
  if (navCart) navCart.dataset.active = String(view === "checkout" || view === "confirmation");

  if (view === "seller") {
    sellerPortal.refresh();
  } else if (view === "buyer") {
    buyerPortal.open("orders");
  } else if (view === "admin") {
    adminPanel.loadAll();
  } else if (view === "checkout") {
    checkout.renderCheckout();
  } else if (view === "catalog") {
    loadCatalog();
  }
}

function navigate(nextView, jumpToOffers = false) {
  const hashMap = {
    seller: "#seller",
    buyer: "#buyer",
    admin: "#admin",
    checkout: "#checkout",
    confirmation: "#confirmation",
    detail: "#detail",
  };
  const hash = hashMap[nextView] || (jumpToOffers ? "#offers" : "#catalog");
  if (location.hash !== hash) history.pushState(null, "", hash);
  showView(nextView);
  if (jumpToOffers) byId("offers")?.scrollIntoView();
  else window.scrollTo(0, 0);
}

function viewFromHash() {
  switch (location.hash) {
    case "#seller":
      return "seller";
    case "#buyer":
      return "buyer";
    case "#admin":
      return "admin";
    case "#checkout":
      return "checkout";
    default:
      return "catalog";
  }
}

// ==================== EVENT LISTENERS ====================

document.addEventListener("click", (event) => {
  const langBtn = event.target.closest("[data-lang-btn]");
  if (langBtn) {
    setLang(langBtn.getAttribute("data-lang-btn"));
    return;
  }

  const offersLink = event.target.closest('a[href="#offers"]');
  if (offersLink) {
    event.preventDefault();
    if (view !== "catalog") {
      navigate("catalog", true);
    } else {
      if (loadedBatches.length === 0) void loadCatalog();
      byId("offers")?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
    return;
  }

  const trigger = event.target.closest("[data-view], [data-auth], [data-auth-close]");
  if (!trigger) return;
  if (trigger.hasAttribute("data-auth-close")) {
    event.preventDefault();
    closeAuth();
  } else if (trigger.dataset.auth) {
    event.preventDefault();
    openAuth(trigger.dataset.auth, trigger.dataset.authRole);
  } else if (trigger.dataset.view) {
    event.preventDefault();
    navigate(trigger.dataset.view);
  }
});

// AI Assistant entry triggers
for (const id of ["header-ai-btn", "hero-ai-btn", "ai-panel-assistant", "floating-ai-btn"]) {
  byId(id)?.addEventListener("click", () => aiFeatures.openAssistant());
}

signOutBtn?.addEventListener("click", () => {
  saveSession(null, null);
  navigate("catalog");
});

// Category catalog pills (Drinks, Bread, Dairy, Meals, etc.)
categoryPills?.addEventListener("click", (e) => {
  const btn = e.target.closest("[data-category-slug]");
  if (!btn) return;
  const slug = btn.dataset.categorySlug || "";
  if (filterCategorySelect) filterCategorySelect.value = slug;
  syncCategoryPillState();
  loadCatalog();
});

// Venue-type filter pills
venuePills?.addEventListener("click", (e) => {
  const btn = e.target.closest("[data-venue-filter]");
  if (!btn) return;
  selectedVenueType = btn.dataset.venueFilter || "";
  venuePills.querySelectorAll("[data-venue-filter]").forEach((b) => {
    b.classList.toggle("active", b === btn);
  });
  loadCatalog();
});

catalogSearch?.addEventListener("submit", (e) => {
  e.preventDefault();
  loadCatalog();
});
catalogClear?.addEventListener("click", () => {
  catalogSearch.reset();
  loadCatalog();
  field(catalogSearch, "q").focus();
});
catalogFilters?.addEventListener("submit", (e) => {
  e.preventDefault();
  loadCatalog();
});
catalogFilters?.querySelectorAll("select").forEach((sel) => {
  sel.addEventListener("change", () => {
    if (sel === filterCategorySelect) syncCategoryPillState();
    loadCatalog();
  });
});
filtersReset?.addEventListener("click", () => {
  catalogSearch.reset();
  catalogFilters?.reset();
  selectedVenueType = "";
  venuePills?.querySelectorAll("[data-venue-filter]").forEach((b) => {
    b.classList.toggle("active", b.dataset.venueFilter === "");
  });
  syncCategoryPillState();
  loadCatalog();
});
catalogMore?.addEventListener("click", () => loadCatalog({ append: true }));

window.addEventListener("popstate", () => showView(viewFromHash()));

// Re-render all dynamic views when user switches language (KZ / RU / EN)
onLangChange(async () => {
  await loadCategories();
  renderSession();
  await loadCatalog();
  await checkout.refreshDetailLanguage();
  checkout.renderCheckout();
  checkout.renderConfirmation();
  aiFeatures.onLanguageUpdated();
  buyerPortal.rerender();
  sellerPortal.onLanguageUpdated();
  adminPanel.rerender();
  setAuthMode(authMode);
});

// ==================== BOOTSTRAP ====================

async function start() {
  document.documentElement.lang = getLang();
  document.title = t("page_title");
  applyStaticTranslations();
  initConfirmDialog();

  await loadCategories();

  if (token) {
    try {
      user = await api("/api/auth/me", { authorized: true });
    } catch {
      saveSession(null, null);
    }
  }

  renderSession();
  if (user?.role === "buyer" && token) {
    void buyerPortal.loadFavoriteIds();
  }
  showView(viewFromHash());
}

start();
