import {
  formatDate,
  formatMoney,
  formatQty,
  fulfillmentLabel,
  orderStatusLabel,
  paymentMethodLabel,
  paymentStatusLabel,
  t,
  unitLabel,
} from "./i18n.js";

const PAGE_SIZE = 50;

export function createSellerOrders({ api, setFeedback, errorText, createElement }) {
  const list = document.getElementById("seller-orders-list");
  const state = document.getElementById("seller-orders-state");
  const actionFeedback = document.getElementById("seller-orders-action-feedback");
  const refresh = document.getElementById("seller-orders-refresh");
  const more = document.getElementById("seller-orders-more");
  const filterBar = document.getElementById("seller-orders-filters");

  const inFlight = new Map();
  let orders = [];
  let statusFilter = "";
  let offset = 0;
  let hasMore = false;
  let generation = 0;
  let listRequest = null;

  function updateControls() {
    const loading = Boolean(listRequest);
    list?.setAttribute("aria-busy", String(loading));
    if (refresh) refresh.disabled = loading;
    if (more) {
      more.hidden = !hasMore;
      more.disabled = loading;
    }
  }

  function render() {
    if (!list) return;
    list.replaceChildren(
      ...orders.map((order) => {
        const code = `OB-${order.id.slice(0, 8).toUpperCase()}`;
        const card = createElement("li", "seller-order");

        const heading = createElement("div", "seller-order-heading");
        const titleWrap = createElement("div", "order-title-group");
        titleWrap.append(
          createElement("strong", "pickup-code-sm", code),
          createElement("h3", "", `${formatMoney(order.total_amount)} ₸`),
        );
        const badges = createElement("div", "order-badges");
        const statusEl = createElement("span", "seller-order-status", orderStatusLabel(order.status));
        statusEl.dataset.status = order.status;
        const payEl = createElement("span", "pay-status-badge", paymentStatusLabel(order.payment_status));
        payEl.dataset.payStatus = order.payment_status;
        badges.append(statusEl, payEl);
        heading.append(titleWrap, badges);

        const metaLine = [
          formatDate(order.created_at),
          fulfillmentLabel(order.fulfillment_method),
          paymentMethodLabel(order.payment_method),
          Number(order.delivery_fee) > 0
            ? t("confirm_delivery_fee", { amount: formatMoney(order.delivery_fee) })
            : null,
        ]
          .filter(Boolean)
          .join(" · ");
        const meta = createElement("p", "seller-order-meta", metaLine);

        const buyerParts = [order.buyer_name, order.buyer_email, order.buyer_phone || order.delivery_phone].filter(Boolean);
        const buyerEl = buyerParts.length
          ? createElement("p", "seller-order-meta", t("seller_order_buyer", { buyer: buyerParts.join(" · ") }))
          : null;

        const addrEl =
          order.fulfillment_method === "delivery" && order.delivery_address
            ? createElement(
                "p",
                "seller-order-address",
                `📍 ${fulfillmentLabel("delivery")}: ${order.delivery_address}`,
              )
            : null;

        const items = createElement("ul", "seller-order-items");
        items.setAttribute("role", "list");
        for (const item of order.items || []) {
          items.append(
            createElement(
              "li",
              "",
              `${item.product_name} × ${formatQty(item.quantity)} ${unitLabel(item.unit)} — ${formatMoney(item.line_total)} ₸`,
            ),
          );
        }

        card.append(heading, meta);
        if (buyerEl) card.append(buyerEl);
        if (addrEl) card.append(addrEl);
        card.append(items);

        const actions = buildActions(order, code);
        if (actions.length > 0) {
          const footer = createElement("div", "seller-order-footer card-actions");
          footer.append(...actions);
          card.append(footer);
        }

        return card;
      }),
    );
  }

  function buildActions(order, code) {
    const busy = inFlight.has(order.id);
    const makeBtn = (label, cls, action) => {
      const btn = createElement("button", `button ${cls} button-small`, label);
      btn.type = "button";
      btn.disabled = busy;
      btn.addEventListener("click", () => transitionOrder(order.id, code, action, btn));
      return btn;
    };

    if (order.status === "reserved") {
      return [
        makeBtn(t("seller_order_accept"), "button-primary", "accept"),
        makeBtn(t("seller_order_reject"), "button-danger-outline", "reject"),
      ];
    }
    if (order.status === "accepted") {
      return [
        makeBtn(t("seller_order_ready"), "button-outline", "ready"),
        makeBtn(t("seller_order_complete"), "button-primary", "complete"),
      ];
    }
    if (order.status === "ready") {
      return [makeBtn(t("seller_order_complete"), "button-primary", "complete")];
    }
    return [];
  }

  async function load({ append = false } = {}) {
    if (!list) return;
    if (append && (!hasMore || listRequest)) return;
    listRequest?.abort();
    const request = new AbortController();
    listRequest = request;
    const start = append ? offset : 0;
    updateControls();
    setFeedback(state, orders.length ? "" : t("buyer_orders_loading"));

    const params = new URLSearchParams({
      limit: String(PAGE_SIZE),
      offset: String(start),
    });
    if (statusFilter) params.set("status", statusFilter);

    try {
      const page = await api(`/api/seller/orders?${params}`, {
        authorized: true,
        signal: request.signal,
      });
      if (listRequest !== request) return;
      const uniqueOrders = new Map((append ? orders : []).map((order) => [order.id, order]));
      for (const order of page) uniqueOrders.set(order.id, order);
      orders = [...uniqueOrders.values()];
      offset = start + page.length;
      hasMore = page.length === PAGE_SIZE;
      render();
      setFeedback(state, orders.length ? "" : t("seller_orders_empty"));
    } catch (error) {
      if (listRequest !== request || error.name === "AbortError") return;
      setFeedback(state, errorText(error), "error");
    } finally {
      if (listRequest === request) {
        listRequest = null;
        updateControls();
      }
    }
  }

  async function transitionOrder(id, code, action, button) {
    if (inFlight.has(id)) return;
    const session = generation;
    const request = new AbortController();
    inFlight.set(id, request);
    button.disabled = true;
    setFeedback(actionFeedback);
    try {
      const res = await api(`/api/seller/orders/${encodeURIComponent(id)}/${action}`, {
        method: "PATCH",
        authorized: true,
        signal: request.signal,
      });
      if (generation !== session) return;
      orders = orders.map((o) => (o.id === id ? { ...o, status: res.status } : o));
      render();
      setFeedback(
        actionFeedback,
        t("seller_order_updated", { code, status: orderStatusLabel(res.status) }),
        "success",
      );
      void load();
    } catch (error) {
      if (generation !== session || error.name === "AbortError") return;
      setFeedback(actionFeedback, errorText(error), "error");
      void load();
    } finally {
      if (inFlight.get(id) === request) {
        inFlight.delete(id);
        render();
      }
    }
  }

  function reset() {
    generation += 1;
    listRequest?.abort();
    listRequest = null;
    for (const req of inFlight.values()) req.abort();
    inFlight.clear();
    orders = [];
    offset = 0;
    hasMore = false;
    render();
    updateControls();
    setFeedback(state);
    setFeedback(actionFeedback);
  }

  filterBar?.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-seller-order-status]");
    if (!btn) return;
    statusFilter = btn.dataset.sellerOrderStatus || "";
    filterBar.querySelectorAll("[data-seller-order-status]").forEach((b) => {
      b.classList.toggle("active", b === btn);
    });
    orders = [];
    offset = 0;
    void load();
  });

  refresh?.addEventListener("click", () => {
    setFeedback(actionFeedback);
    void load();
  });
  more?.addEventListener("click", () => load({ append: true }));

  return { load, reset, render };
}
