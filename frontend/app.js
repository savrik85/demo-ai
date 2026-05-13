const API_BASE = "/api/v1";
const TOKEN_KEY = "minibank.token";

const state = {
  token: null,
  accounts: [],
  currentAccountId: null,
};

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

function show(viewId) {
  $$(".view").forEach((v) => (v.hidden = true));
  $(`#${viewId}`).hidden = false;
}

function showModal(id) { $(`#${id}`).hidden = false; }
function closeModal(id) { $(`#${id}`).hidden = true; }

function toast(message, kind = "success") {
  const t = $("#toast");
  t.textContent = message;
  t.className = `toast ${kind}`;
  t.hidden = false;
  setTimeout(() => (t.hidden = true), 2500);
}

function formatMoney(amount) {
  return new Intl.NumberFormat("cs-CZ", { minimumFractionDigits: 2 }).format(amount);
}

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") node.className = v;
    else if (k === "dataset") Object.assign(node.dataset, v);
    else if (k.startsWith("on") && typeof v === "function") {
      node.addEventListener(k.slice(2).toLowerCase(), v);
    } else if (v !== undefined && v !== null) {
      node.setAttribute(k, v);
    }
  }
  for (const child of children) {
    if (child === null || child === undefined) continue;
    node.appendChild(typeof child === "string" ? document.createTextNode(child) : child);
  }
  return node;
}

function clearChildren(node) {
  while (node.firstChild) node.removeChild(node.firstChild);
}

async function api(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${state.token}`,
      ...(options.headers || {}),
    },
  });
  const body = res.status !== 204 ? await res.json().catch(() => null) : null;
  if (!res.ok) {
    const err = new Error(body?.message || `HTTP ${res.status}`);
    err.status = res.status;
    err.field = body?.field;
    err.body = body;
    throw err;
  }
  return body;
}

async function login(token) {
  state.token = token;
  try {
    await loadAccounts();
    localStorage.setItem(TOKEN_KEY, token);
    $("#user-area").hidden = false;
    show("view-accounts");
  } catch (err) {
    state.token = null;
    throw err;
  }
}

function logout() {
  state.token = null;
  localStorage.removeItem(TOKEN_KEY);
  $("#user-area").hidden = true;
  $("#token-input").value = "";
  show("view-login");
}

async function loadAccounts() {
  state.accounts = await api("/accounts");
  renderAccounts();
}

function renderAccounts() {
  const list = $("#accounts-list");
  clearChildren(list);
  if (!state.accounts.length) {
    $("#accounts-empty").hidden = false;
    return;
  }
  $("#accounts-empty").hidden = true;
  for (const acc of state.accounts) {
    const card = el(
      "div",
      {
        class: "account-card",
        "data-testid": "account-card",
        "data-account-id": acc.id,
        onclick: () => openAccount(acc.id),
      },
      el("div", { class: "owner", "data-testid": "account-owner-name" }, acc.owner),
      el("div", { class: "iban", "data-testid": "account-iban-display" }, acc.iban),
      el(
        "div",
        { class: "balance", "data-testid": "account-balance-display" },
        formatMoney(acc.balance),
        el("span", { class: "ccy" }, acc.currency),
      ),
    );
    list.appendChild(card);
  }
}

async function openAccount(id) {
  state.currentAccountId = id;
  const acc = state.accounts.find((a) => a.id === id);
  if (!acc) return;
  $("#detail-owner").textContent = acc.owner;
  $("#detail-iban").textContent = acc.iban;
  $("#detail-balance").textContent = formatMoney(acc.balance);
  $("#detail-currency").textContent = acc.currency;
  show("view-account-detail");
  await loadTransactions(id);
}

async function loadTransactions(accountId) {
  const data = await api(`/accounts/${accountId}/transactions`);
  const ul = $("#tx-list");
  clearChildren(ul);
  if (!data.items.length) {
    $("#tx-empty").hidden = false;
    return;
  }
  $("#tx-empty").hidden = true;
  for (const tx of data.items) {
    const amountClass = tx.amount < 0 ? "negative" : "positive";
    const li = el(
      "li",
      { "data-testid": "tx-item" },
      el(
        "div",
        {},
        el("div", { "data-testid": "tx-counterparty" }, tx.counterpartyIban),
        el("div", { class: "tx-iban" }, new Date(tx.createdAt).toLocaleString("cs-CZ")),
      ),
      el(
        "div",
        { class: `tx-amount ${amountClass}`, "data-testid": "tx-amount" },
        `${formatMoney(tx.amount)} ${tx.currency}`,
      ),
    );
    ul.appendChild(li);
  }
}

// ---- Event wiring ----

$("#login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const token = $("#token-input").value.trim();
  const errEl = $("#login-error");
  errEl.hidden = true;
  try {
    await login(token);
  } catch (err) {
    errEl.textContent = err.status === 401 ? "Neplatný token." : err.message;
    errEl.hidden = false;
  }
});

$("#logout-btn").addEventListener("click", logout);
$("#new-account-btn").addEventListener("click", () => showModal("modal-new-account"));
$("#new-tx-btn").addEventListener("click", () => showModal("modal-new-tx"));

document.body.addEventListener("click", (e) => {
  const action = e.target.dataset?.action;
  if (action === "back-to-accounts") {
    show("view-accounts");
    loadAccounts();
  } else if (action === "close-modal") {
    closeModal("modal-new-account");
    closeModal("modal-new-tx");
  }
});

$("#new-account-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  const errEl = form.querySelector('[data-error-for="new-account"]');
  errEl.hidden = true;
  const payload = {
    owner: form.owner.value.trim(),
    iban: form.iban.value.replace(/\s+/g, ""),
    currency: form.currency.value,
    balance: Number(form.balance.value),
  };
  try {
    await api("/accounts", { method: "POST", body: JSON.stringify(payload) });
    closeModal("modal-new-account");
    form.reset();
    await loadAccounts();
    toast("Účet vytvořen.");
  } catch (err) {
    errEl.textContent = err.field ? `${err.field}: ${err.message}` : err.message;
    errEl.hidden = false;
  }
});

$("#new-tx-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  const errEl = form.querySelector('[data-error-for="new-tx"]');
  errEl.hidden = true;
  const payload = {
    amount: Number(form.amount.value),
    currency: form.currency.value,
    counterpartyIban: form.counterpartyIban.value.replace(/\s+/g, ""),
  };
  try {
    await api(`/accounts/${state.currentAccountId}/transactions`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    closeModal("modal-new-tx");
    form.reset();
    await loadTransactions(state.currentAccountId);
    toast("Transakce odeslána.");
  } catch (err) {
    errEl.textContent = err.field ? `${err.field}: ${err.message}` : err.message;
    errEl.hidden = false;
  }
});

// ---- Boot ----
(function init() {
  const saved = localStorage.getItem(TOKEN_KEY);
  if (saved) {
    $("#token-input").value = saved;
    login(saved).catch(() => {
      localStorage.removeItem(TOKEN_KEY);
      show("view-login");
    });
  } else {
    show("view-login");
  }
})();
