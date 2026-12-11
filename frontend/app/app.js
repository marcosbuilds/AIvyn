const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];
const configuredOrigins = Array.isArray(window.AIVYN_CONFIG?.apiOrigins)
  ? window.AIVYN_CONFIG.apiOrigins
  : [window.AIVYN_CONFIG?.apiOrigin || window.location.origin];
const API_ORIGINS = [...new Set(configuredOrigins.map((item) => String(item).replace(/\/$/, "")).filter(Boolean))];
const TURNSTILE_SITE_KEY = String(window.AIVYN_CONFIG?.turnstileSiteKey || "").trim();
let apiOriginIndex = 0;

const desktopFlow = (() => {
  const params = new URLSearchParams(window.location.search);
  if (params.get("desktop") !== "1") return null;
  const rawReturnUri = params.get("return_uri");
  try {
    const callback = new URL(rawReturnUri || "");
    const state = callback.searchParams.get("state") || "";
    const queryKeys = [...callback.searchParams.keys()];
    if (callback.protocol !== "http:" || callback.hostname !== "127.0.0.1" || !callback.port || callback.pathname !== "/auth/callback/" || callback.hash || queryKeys.length !== 1 || queryKeys[0] !== "state" || !/^[A-Za-z0-9_-]{16,128}$/.test(state)) {
      return { invalid: true };
    }
    return { returnUri: callback.toString(), state };
  } catch {
    return { invalid: true };
  }
})();

for (const legacyKey of ["aivyn.accountSession", "aivyn.deviceSession", "aivyn.deviceId", "aivyn.deviceOwner"]) {
  localStorage.removeItem(legacyKey);
}

const state = {
  accountToken: sessionStorage.getItem("aivyn.accountSession") || "",
  account: null,
  deviceToken: sessionStorage.getItem("aivyn.deviceSession") || "",
  deviceId: sessionStorage.getItem("aivyn.deviceId") || "",
  deviceConnected: false,
  connectionStatus: "loading",
  socket: null,
  pairingCode: "",
  pairingDeviceId: "",
  pairingBusy: false,
  chat: [],
  pendingLoginEmail: "",
  pendingLoginAccount: null,
  captchaToken: "",
  turnstileWidgetId: null,
  turnstileLoadPromise: null,
};

const apiUrl = (path, origin = API_ORIGINS[apiOriginIndex] || window.location.origin) => `${origin}${path}`;

function iconImage(name, size) {
  const image = document.createElement("img");
  image.src = `/assets/icons/ui/${name}.svg`;
  image.alt = "";
  image.width = size;
  image.height = size;
  image.loading = "lazy";
  image.decoding = "async";
  return image;
}

function emptyPanel(icon, title, message) {
  const panel = document.createElement("div");
  panel.className = "empty-panel";
  const mark = document.createElement("span");
  mark.className = "empty-mark";
  mark.append(iconImage(icon, 22));
  const heading = document.createElement("h2");
  heading.textContent = title;
  const copy = document.createElement("p");
  copy.textContent = message;
  panel.append(mark, heading, copy);
  return panel;
}

async function apiFetch(path, options = {}) {
  let lastError;
  for (let offset = 0; offset < API_ORIGINS.length; offset += 1) {
    const index = (apiOriginIndex + offset) % API_ORIGINS.length;
    try {
      const response = await fetch(apiUrl(path, API_ORIGINS[index]), options);
      if ((response.status === 404 || response.status === 405 || response.status >= 500) && offset < API_ORIGINS.length - 1) continue;
      apiOriginIndex = index;
      return response;
    } catch (error) {
      lastError = error;
    }
  }
  throw new Error("Não foi possível alcançar a AIvyn agora. Tente novamente em instantes.");
}

function responseMessage(payload, fallback) {
  return payload?.error?.message || payload?.detail || payload?.message || fallback;
}

function pairingErrorMessage(code) {
  const messages = {
    account_session_invalid: "Sua sessão da conta expirou. Entre novamente.",
    device_owner_conflict: "Este computador já está conectado a outra conta.",
    device_revoked: "Este dispositivo não está mais autorizado. Conecte-o novamente.",
    pairing_code_required: "Informe o código exibido no AIvyn do computador.",
    pairing_expired: "O tempo para conectar terminou. Tente novamente.",
    pairing_rate_limited: "Muitas tentativas de conexão. Tente novamente em instantes.",
    session_invalid: "A conexão expirou. Conecte o computador novamente.",
  };
  return messages[code] || "Não foi possível conectar o PC. Tente novamente.";
}

function authHeaders(token = state.accountToken) {
  return token ? { Authorization: `Bearer ${token}`, ...(state.deviceId && state.deviceConnected ? { "X-Aivyn-Device": state.deviceId } : {}) } : {};
}

function setBodyReady() { document.body.classList.remove("booting"); }
function setLoginVisible(visible) { $("#login-screen").hidden = !visible; $("#workspace-screen").hidden = visible; }
function showToast(message) { const toast = $("#toast"); toast.textContent = message; toast.classList.add("is-visible"); window.clearTimeout(showToast.timer); showToast.timer = window.setTimeout(() => toast.classList.remove("is-visible"), 4200); }
function setLoginError(message = "") { $("#login-error").textContent = message; $("#password-error").textContent = message; $("#confirm-error").textContent = message; }
function localPart(email = "") { return String(email).split("@")[0] || ""; }
function setButtonBusy(button, busy, label = "") { if (!button) return; button.disabled = busy; button.classList.toggle("is-loading", busy); if (label && !busy) button.textContent = label; }

const CONNECTION_LABELS = {
  loading: "Carregando conexão",
  finding: "Encontrando o PC",
  waiting: "Aguardando aprovação",
  connected: "PC conectado",
  unavailable: "PC indisponível",
  retrying: "Tentando novamente",
};

function setConnectionState(status) {
  const next = CONNECTION_LABELS[status] ? status : "unavailable";
  state.connectionStatus = next;
  state.deviceConnected = next === "connected";
  const label = CONNECTION_LABELS[next];
  const stateTarget = $("#device-state");
  const dot = $("#device-dot");
  if (stateTarget) {
    stateTarget.textContent = label;
    stateTarget.dataset.state = next;
  }
  if (dot) {
    dot.dataset.state = next;
    dot.classList.toggle("connected", next === "connected");
  }
}

function clearDeviceSession() {
  state.deviceToken = "";
  state.deviceId = "";
  state.deviceConnected = false;
  sessionStorage.removeItem("aivyn.deviceSession");
  sessionStorage.removeItem("aivyn.deviceId");
  sessionStorage.removeItem("aivyn.deviceOwner");
}

function renderSavedAccounts() {
  const container = $("#saved-accounts");
  let accounts = [];
  try { accounts = JSON.parse(localStorage.getItem("aivyn.savedAccounts") || "[]"); } catch { accounts = []; }
  container.replaceChildren();
  if (!accounts.length) {
    const empty = document.createElement("p"); empty.className = "picker-empty"; empty.textContent = "Nenhuma conta salva neste navegador."; container.append(empty); return;
  }
  accounts.forEach((account) => {
    const button = document.createElement("button"); button.type = "button"; button.className = "account-row";
    const avatar = document.createElement("span"); avatar.className = "account-avatar"; avatar.textContent = (account.display_name || localPart(account.email) || "A").slice(0, 1).toUpperCase();
    const copy = document.createElement("span"); const name = document.createElement("strong"); name.textContent = account.display_name || localPart(account.email); const email = document.createElement("small"); email.textContent = account.email; copy.append(name, email);
    const arrow = document.createElement("span"); arrow.className = "row-arrow"; arrow.append(iconImage("arrow-right", 16)); button.append(avatar, copy, arrow); button.addEventListener("click", () => selectLoginAccount(account.email)); container.append(button);
  });
}

function savedAccount(email = "") {
  try { return JSON.parse(localStorage.getItem("aivyn.savedAccounts") || "[]").find((item) => item.email === email) || null; } catch { return null; }
}

function setLoginStep(step) {
  $$("[data-login-step]").forEach((item) => { item.hidden = item.dataset.loginStep !== step; item.classList.toggle("is-active", item.dataset.loginStep === step); });
  if (step === "email") $("#login-email")?.focus();
  if (step === "confirm") { $("#confirm-title")?.focus(); initializeTurnstile(); }
  if (step === "password") $("#login-password")?.focus();
}

function setTurnstileStatus(message, error = false) {
  const target = $("#turnstile-status");
  if (!target) return;
  target.textContent = message;
  target.classList.toggle("is-error", error);
}

function loadTurnstile() {
  if (window.turnstile?.render) return Promise.resolve(window.turnstile);
  if (state.turnstileLoadPromise) return state.turnstileLoadPromise;
  state.turnstileLoadPromise = new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
    script.async = true;
    script.defer = true;
    script.onload = () => window.turnstile?.render ? resolve(window.turnstile) : reject(new Error("verification unavailable"));
    script.onerror = () => reject(new Error("verification unavailable"));
    document.head.append(script);
  }).catch((error) => {
    state.turnstileLoadPromise = null;
    throw error;
  });
  return state.turnstileLoadPromise;
}

function initializeTurnstile() {
  const nextButton = $("#confirm-next");
  const retryButton = $("#turnstile-retry");
  const widget = $("#login-turnstile");
  if (!nextButton) return;
  nextButton.disabled = true;
  state.captchaToken = "";
  if (!TURNSTILE_SITE_KEY) {
    if (widget) widget.hidden = true;
    setTurnstileStatus("A verificação não está disponível agora. Tente novamente mais tarde.", true);
    if (retryButton) retryButton.hidden = true;
    return;
  }
  if (widget) widget.hidden = false;
  if (state.turnstileWidgetId !== null && window.turnstile?.reset) {
    window.turnstile.reset(state.turnstileWidgetId);
    setTurnstileStatus("Conclua a verificação para continuar.");
    if (retryButton) retryButton.hidden = true;
    return;
  }
  setTurnstileStatus("Carregando verificação…");
  if (retryButton) retryButton.hidden = true;
  loadTurnstile().then((turnstile) => {
    if (state.turnstileWidgetId !== null) return;
    state.turnstileWidgetId = turnstile.render("#login-turnstile", {
      sitekey: TURNSTILE_SITE_KEY,
      size: "compact",
      callback: (token) => {
        state.captchaToken = token;
        nextButton.disabled = false;
        setTurnstileStatus("Verificação concluída.");
      },
      "expired-callback": () => {
        state.captchaToken = "";
        nextButton.disabled = true;
        setTurnstileStatus("A verificação expirou. Conclua novamente.", true);
      },
      "error-callback": () => {
        state.captchaToken = "";
        nextButton.disabled = true;
        setTurnstileStatus("Não foi possível concluir a verificação. Tente novamente.", true);
        if (retryButton) retryButton.hidden = false;
      },
    });
    setTurnstileStatus("Conclua a verificação para continuar.");
  }).catch(() => {
    setTurnstileStatus("Não foi possível abrir a verificação. Tente novamente.", true);
    if (retryButton) retryButton.hidden = false;
  });
}

function resetTurnstileAfterAttempt() {
  state.captchaToken = "";
  const nextButton = $("#confirm-next");
  if (nextButton) nextButton.disabled = true;
  if (state.turnstileWidgetId !== null && window.turnstile?.reset) {
    window.turnstile.reset(state.turnstileWidgetId);
    setTurnstileStatus("Conclua a verificação para continuar.");
  }
}

function renderPendingLogin(account = null) {
  const email = state.pendingLoginEmail || "—";
  const name = account?.display_name || localPart(email) || "Conta AIvyn";
  [$("#confirm-email"), $("#password-email")].forEach((element) => { if (element) element.textContent = email; });
  [$("#confirm-name"), $("#password-name")].forEach((element) => { if (element) element.textContent = name; });
  [$("#confirm-avatar"), $("#password-avatar")].forEach((element) => { if (element) element.textContent = name.slice(0, 1).toUpperCase(); });
}

function selectLoginAccount(email = "") {
  state.pendingLoginEmail = email ? `${localPart(email)}@itsaivyn.com` : "";
  state.pendingLoginAccount = savedAccount(state.pendingLoginEmail);
  $("#account-picker").hidden = true; $("#login-form").hidden = false; $("#login-email").value = localPart(email); $("#login-password").value = ""; setLoginError("");
  renderPendingLogin(state.pendingLoginAccount);
  setLoginStep(email ? "confirm" : "email");
}

function showAccountPicker() { state.pendingLoginEmail = ""; state.pendingLoginAccount = null; $("#account-picker").hidden = false; $("#login-form").hidden = true; setLoginError(""); renderSavedAccounts(); }

function saveAccount(account) {
  let accounts = [];
  try { accounts = JSON.parse(localStorage.getItem("aivyn.savedAccounts") || "[]"); } catch { accounts = []; }
  accounts = accounts.filter((item) => item.email !== account.email); accounts.unshift({ email: account.email, display_name: account.display_name, profile: account.profile }); localStorage.setItem("aivyn.savedAccounts", JSON.stringify(accounts.slice(0, 6)));
}

function setAccountSession(token, account) {
  state.accountToken = token; state.account = account; sessionStorage.setItem("aivyn.accountSession", token); saveAccount(account);
}

function clearAccountSession() {
  state.accountToken = ""; state.account = null; sessionStorage.removeItem("aivyn.accountSession");
}

async function login(event) {
  event.preventDefault(); const local = localPart(state.pendingLoginEmail || $("#login-email").value.trim().toLowerCase()); const password = $("#login-password").value; setLoginError("");
  if (!state.captchaToken) { setLoginStep("confirm"); $("#confirm-error").textContent = "A verificação expirou. Conclua novamente para entrar."; return; }
  if (!/^[a-z0-9](?:[a-z0-9._-]{1,62}[a-z0-9])?$/.test(local)) { $("#password-error").textContent = "Use um endereço itsaivyn.com válido."; return; }
  const button = $("#login-button"); setButtonBusy(button, true); button.textContent = "Entrando";
  try { const response = await apiFetch("/api/auth/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email: `${local}@itsaivyn.com`, password, captcha_token: state.captchaToken }) }); const payload = await response.json().catch(() => ({})); if (!response.ok) throw new Error(responseMessage(payload, "E-mail ou senha incorretos.")); setAccountSession(payload.session_token, payload.account); if (desktopFlow) { await completeDesktopLogin(); return; } await openWorkspace(); } catch (error) { $("#password-error").textContent = error.message; } finally { setButtonBusy(button, false, "Entrar"); resetTurnstileAfterAttempt(); }
}

async function completeDesktopLogin() {
  if (!desktopFlow) return;
  if (desktopFlow.invalid) throw new Error("Não foi possível concluir o login no app.");
  const response = await apiFetch("/api/auth/desktop/code", { method: "POST", headers: { ...authHeaders(), "Content-Type": "application/json" }, body: JSON.stringify({ return_uri: desktopFlow.returnUri, state: desktopFlow.state }) });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok || !payload.code) throw new Error(responseMessage(payload, "Não foi possível concluir o login no app."));
  const callback = new URL(desktopFlow.returnUri);
  callback.searchParams.set("state", desktopFlow.state);
  callback.searchParams.set("code", payload.code);
  window.location.assign(callback.toString());
}

function continueFromEmail() {
  const local = $("#login-email").value.trim().toLowerCase(); setLoginError("");
  if (!/^[a-z0-9](?:[a-z0-9._-]{1,62}[a-z0-9])?$/.test(local)) { $("#login-error").textContent = "Use um endereço itsaivyn.com válido."; $("#login-email").focus(); return; }
  state.pendingLoginEmail = `${local}@itsaivyn.com`; state.pendingLoginAccount = savedAccount(state.pendingLoginEmail); renderPendingLogin(state.pendingLoginAccount); setLoginStep("confirm");
}

function continueFromConfirm() {
  setLoginError(""); if (!state.captchaToken) { $("#confirm-error").textContent = "Conclua a verificação para continuar."; return; } setLoginStep("password");
}

async function restoreAccount() {
  if (!state.accountToken) return false;
  try { const response = await apiFetch("/api/auth/me", { headers: authHeaders(), cache: "no-store" }); if (!response.ok) throw new Error("session expired"); const payload = await response.json(); state.account = payload.account; saveAccount(payload.account); return true; } catch { clearAccountSession(); return false; }
}

function routeName() { return location.hash.replace(/^#/, "") || "home"; }
function selectRoute(route = routeName()) {
  const valid = ["home", "activity", "accounts", "memory", "devices", "settings"].includes(route) ? route : "home";
  $$("[data-view]").forEach((view) => view.classList.toggle("is-active", view.dataset.view === valid));
  $$(`[data-route]`).forEach((link) => { if (link.dataset.route === valid) link.setAttribute("aria-current", "page"); else link.removeAttribute("aria-current"); });
  if (location.hash !== `#${valid}`) history.replaceState(null, "", `#${valid}`);
  $("#app-content")?.focus({ preventScroll: true });
  if (valid === "devices") loadDevices();
  if (valid === "memory") loadMemory();
}

function accountName() { return state.account?.display_name || localPart(state.account?.email) || "Conta AIvyn"; }
function renderAccountChrome() {
  const nameTarget = $("#account-name"); const emailTarget = $("#account-email"); const settingsEmail = $("#settings-email"); const settingsProfile = $("#settings-profile");
  if (nameTarget) nameTarget.textContent = accountName(); if (emailTarget) emailTarget.textContent = state.account?.email || ""; if (settingsEmail) settingsEmail.textContent = state.account?.email || "—";
  const details = [accountName(), "Preferências da conta ficam aqui."]; if (settingsProfile) settingsProfile.textContent = details.join(" · ");
}

function renderChat() {
  const container = $("#chat-messages"); container.replaceChildren();
  if (!state.chat.length) {
    const empty = document.createElement("div"); empty.className = "chat-empty";
    const detail = document.createElement("span"); detail.textContent = "Peça um plano, uma ideia ou o próximo passo.";
    empty.append(document.createTextNode("Ainda não há uma conversa aqui."), document.createElement("br"), detail);
    container.append(empty); return;
  }
  state.chat.forEach((message) => { const item = document.createElement("article"); item.className = `chat-message ${message.role}`; item.textContent = message.content; container.append(item); }); container.scrollTop = container.scrollHeight;
}

async function loadHome() {
  $("#ai-state").textContent = "VERIFICANDO";
  try {
    const response = await apiFetch("/api/ai/status", { headers: authHeaders(), cache: "no-store" });
    if (!response.ok) throw new Error("status unavailable");
    const status = await response.json();
    const ready = Boolean(status.available || status.selected);
    $("#ai-state").textContent = ready ? "PRONTA" : "AGUARDANDO";
  } catch {
    $("#ai-state").textContent = "INDISPONÍVEL";
  }
}

async function sendChat(event) {
  event.preventDefault(); const input = $("#chat-input"); const content = input.value.trim(); if (!content) return; input.value = ""; input.style.height = ""; state.chat.push({ role: "user", content }); renderChat(); setButtonBusy($("#chat-send"), true);
  try { const response = await apiFetch("/api/ai/chat", { method: "POST", headers: { ...authHeaders(), "Content-Type": "application/json" }, body: JSON.stringify({ messages: state.chat.slice(-20), max_tokens: 512 }) }); const payload = await response.json().catch(() => ({})); if (!response.ok) throw new Error(responseMessage(payload, "Vyn não conseguiu responder agora.")); state.chat.push({ role: "assistant", content: payload.content || "Vyn não retornou uma resposta." }); } catch (error) { state.chat.push({ role: "assistant", content: error.message }); } finally { setButtonBusy($("#chat-send"), false); renderChat(); }
}

async function loadMemory() {
  const target = $("#memory-count"); target.classList.add("skeleton-line"); target.textContent = "Carregando";
  try { const response = await apiFetch("/api/memory/status", { headers: authHeaders(), cache: "no-store" }); const payload = await response.json().catch(() => ({})); if (!response.ok) throw new Error(responseMessage(payload, "Indisponível agora")); target.textContent = `${payload.entries || 0} registros da sua conta`; } catch (error) { target.textContent = error.message || "Indisponível agora"; } finally { target.classList.remove("skeleton-line"); }
}

async function loadDevices() {
  const list = $("#device-list");
  const skeleton = document.createElement("div"); skeleton.className = "device-skeleton"; skeleton.setAttribute("aria-hidden", "true"); skeleton.append(document.createElement("span"), document.createElement("span")); list.replaceChildren(skeleton);
  try {
    const response = await apiFetch("/api/devices", { headers: authHeaders(), cache: "no-store" }); const payload = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(responseMessage(payload, "Não foi possível carregar"));
    const devices = payload.devices || [];
    if (!devices.length) { list.replaceChildren(emptyPanel("device", "Conecte um computador", "O computador aparecerá aqui depois da aprovação.")); return; }
    list.replaceChildren();
    devices.forEach((device) => {
      const item = document.createElement("article"); item.className = "device-item";
      const symbol = document.createElement("span"); symbol.className = "device-symbol"; symbol.append(iconImage(device.platform?.includes("Windows") ? "device" : "monitor-off", 20));
      const copy = document.createElement("span"); const name = document.createElement("strong"); name.textContent = device.device_name; const meta = document.createElement("small"); meta.textContent = `${device.platform} · ${device.approved_at ? "aprovado" : "não aprovado"}`; copy.append(name, meta);
      const stateLabel = document.createElement("span"); stateLabel.className = "device-state";
      const connected = device.device_id === state.deviceId && state.deviceConnected;
      const awaitingApproval = !device.approved_at && device.device_id === state.pairingDeviceId && state.connectionStatus === "waiting";
      stateLabel.textContent = device.revoked_at ? "REVOGADO" : connected ? "CONECTADO" : awaitingApproval ? "AGUARDANDO" : device.approved_at ? "VINCULADO" : "NÃO APROVADO";
      item.append(symbol, copy, stateLabel); list.append(item);
    });
  } catch (error) {
    const failure = error.message || "Não foi possível carregar";
    list.replaceChildren(emptyPanel("refresh", failure, "Tente atualizar esta área quando a conexão voltar."));
  }
}

function b64url(bytes) { let binary = ""; new Uint8Array(bytes).forEach((value) => { binary += String.fromCharCode(value); }); return btoa(binary).replaceAll("+", "-").replaceAll("/", "_").replaceAll("=", ""); }
function stableJson(value) { return JSON.stringify(value, Object.keys(value).sort()); }
function openIdentityDb() { return new Promise((resolve, reject) => { const request = indexedDB.open("aivyn-identity", 1); request.onupgradeneeded = () => request.result.createObjectStore("keys"); request.onsuccess = () => resolve(request.result); request.onerror = () => reject(request.error); }); }
async function readIdentity() { const db = await openIdentityDb(); return new Promise((resolve, reject) => { const request = db.transaction("keys").objectStore("keys").get("current"); request.onsuccess = () => resolve(request.result || null); request.onerror = () => reject(request.error); }); }
async function writeIdentity(value) { const db = await openIdentityDb(); return new Promise((resolve, reject) => { const request = db.transaction("keys", "readwrite").objectStore("keys").put(value, "current"); request.onsuccess = resolve; request.onerror = () => reject(request.error); }); }
async function ensureIdentity() { const stored = await readIdentity(); if (stored?.privateKey && stored.publicKey && stored.deviceId) return stored; const pair = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, false, ["sign", "verify"]); const publicKey = await crypto.subtle.exportKey("jwk", pair.publicKey); const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(stableJson(publicKey))); const identity = { privateKey: pair.privateKey, publicKey, deviceId: `orb_${b64url(digest).slice(0, 24)}`, deviceName: `${navigator.platform || "Navegador"} / aivyn`, platform: "mobile-browser" }; await writeIdentity(identity); return identity; }
async function sha256Hex(value) { const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(value)); return [...new Uint8Array(digest)].map((item) => item.toString(16).padStart(2, "0")).join(""); }
function wsUrl() { const origin = API_ORIGINS[apiOriginIndex] || window.location.origin; return origin.replace(/^http/, "ws") + "/ws/mobile"; }
function pairingPayload(message, identity) { return new TextEncoder().encode(stableJson({ challenge: message.challenge, client_nonce: identity.clientNonce, device_id: message.device_id, device_name: identity.deviceName, platform: identity.platform })); }
function formatPairingCode(value) { const compact = value.toUpperCase().replace(/[^0-9A-Z]/g, "").slice(0, 10); return compact.length > 5 ? `${compact.slice(0, 5)}-${compact.slice(5)}` : compact; }
function setPairStatus(message, error = false) { const element = $("#pair-status"); element.textContent = message; element.style.color = error ? "var(--oxide)" : ""; }

async function discoverPc() { setConnectionState(state.connectionStatus === "unavailable" ? "retrying" : "finding"); setPairStatus(state.connectionStatus === "retrying" ? "Tentando encontrar um PC…" : "Procurando um PC na rede…"); try { const response = await apiFetch("/api/pairing/discover", { cache: "no-store" }); const payload = await response.json().catch(() => ({})); if (!response.ok || !payload.available || !payload.pairing_code) throw new Error(responseMessage(payload, "Nenhum PC disponível agora.")); $("#pairing-code").value = formatPairingCode(payload.pairing_code); await startPairing(); } catch (error) { setConnectionState("unavailable"); setPairStatus(`${error.message} Você também pode informar o código manualmente.`, true); $("#pairing-code").focus(); } }

async function startPairing() {
  if (state.pairingBusy) return;

  const compactCode = $("#pairing-code").value.replace(/[^0-9A-Z]/gi, "").toUpperCase();
  if (compactCode.length !== 10) {
    setPairStatus("Informe o código mostrado no AIvyn do computador.", true);
    $("#pairing-code").focus();
    return;
  }

  state.pairingBusy = true;
  state.pairingCode = formatPairingCode(compactCode);
  setConnectionState("finding");
  setButtonBusy($("#pair-button"), true);
  $("#pair-button").textContent = "Conectando";
  setPairStatus("Encontrando o PC e preparando a solicitação…");

  try {
    const identity = await ensureIdentity();
    state.pairingDeviceId = identity.deviceId;
    identity.clientNonce = b64url(crypto.getRandomValues(new Uint8Array(24)));
    await writeIdentity(identity);
    const codeHash = await sha256Hex(compactCode);
    const socket = new WebSocket(wsUrl());
    state.socket = socket;

    socket.onopen = () => {
      socket.send(JSON.stringify({
        type: "hello",
        protocol: "1",
        device_name: identity.deviceName,
        platform: identity.platform,
        public_key: identity.publicKey,
        client_nonce: identity.clientNonce,
        pairing_code_hash: codeHash,
        account_session_token: state.accountToken,
      }));
    };

    socket.onmessage = async (event) => {
      const message = JSON.parse(event.data);
      if (message.type === "pairing_challenge") {
        const signature = await crypto.subtle.sign(
          { name: "ECDSA", hash: "SHA-256" },
          identity.privateKey,
          pairingPayload(message, identity),
        );
        socket.send(JSON.stringify({
          type: "pairing_response",
          request_id: message.request_id,
          signature: b64url(signature),
        }));
        setConnectionState("waiting");
        setPairStatus("Solicitação enviada. Aprove a conexão no computador.");
        await loadDevices();
      } else if (message.type === "pairing_pending") {
        setConnectionState("waiting");
        setPairStatus("Aguardando aprovação no PC…");
        await loadDevices();
      } else if (message.type === "session_authorized") {
        state.deviceToken = message.session_token;
        state.deviceId = message.device_id;
        state.pairingDeviceId = "";
        sessionStorage.setItem("aivyn.deviceSession", state.deviceToken);
        sessionStorage.setItem("aivyn.deviceId", state.deviceId);
        sessionStorage.setItem("aivyn.deviceOwner", state.account?.user_id || "");
        setConnectionState("connected");
        setPairStatus("PC conectado. A Vyn agora pode usar essa capacidade quando você autorizar.");
        socket.close();
        await loadHome();
        await loadDevices();
      } else if (message.type === "pairing_denied") {
        state.pairingDeviceId = "";
        setConnectionState("unavailable");
        setPairStatus("O PC não aprovou a conexão. Você pode tentar novamente.", true);
        socket.close();
        await loadDevices();
      } else if (message.type === "error") {
        state.pairingDeviceId = "";
        if (["device_revoked", "session_invalid", "account_session_invalid", "device_owner_conflict"].includes(message.code)) {
          clearDeviceSession();
        }
        setConnectionState("unavailable");
        setPairStatus(pairingErrorMessage(message.code), true);
        socket.close();
        await loadDevices();
      }
    };

    socket.onerror = () => {
      state.pairingDeviceId = "";
      setConnectionState("unavailable");
      setPairStatus("Não foi possível abrir o canal com o PC. Tente novamente.", true);
    };

    socket.onclose = () => {
      state.socket = null;
      state.pairingBusy = false;
      if (!state.deviceConnected) {
        state.pairingDeviceId = "";
        setConnectionState("unavailable");
      }
      setButtonBusy($("#pair-button"), false, "Encontrar meu PC");
    };
  } catch (error) {
    state.pairingDeviceId = "";
    setConnectionState("unavailable");
    setPairStatus(error.message || "Não foi possível iniciar a conexão.", true);
    state.pairingBusy = false;
    setButtonBusy($("#pair-button"), false, "Encontrar meu PC");
  }
}

async function resumeDevice() { if (sessionStorage.getItem("aivyn.deviceOwner") && sessionStorage.getItem("aivyn.deviceOwner") !== state.account?.user_id) clearDeviceSession(); if (!state.deviceToken || !state.deviceId) { setConnectionState("unavailable"); return; } setConnectionState("loading"); let authorized = false; try { const identity = await ensureIdentity(); identity.clientNonce = b64url(crypto.getRandomValues(new Uint8Array(24))); await writeIdentity(identity); const socket = new WebSocket(wsUrl()); state.socket = socket; socket.onopen = () => socket.send(JSON.stringify({ type: "hello", protocol: "1", device_name: identity.deviceName, platform: identity.platform, public_key: identity.publicKey, client_nonce: identity.clientNonce, session_token: state.deviceToken, account_session_token: state.accountToken })); socket.onmessage = (event) => { const message = JSON.parse(event.data); if (message.type === "session_authorized") { authorized = true; state.deviceId = message.device_id; state.deviceConnected = true; sessionStorage.setItem("aivyn.deviceId", state.deviceId); sessionStorage.setItem("aivyn.deviceOwner", state.account?.user_id || ""); setConnectionState("connected"); loadDevices(); } else if (message.type === "session_revoked" || message.type === "error") { if (message.type === "session_revoked" || ["device_revoked", "session_invalid", "account_session_invalid", "device_owner_conflict"].includes(message.code)) clearDeviceSession(); setConnectionState("unavailable"); socket.close(); } }; socket.onerror = () => { if (!authorized) setConnectionState("unavailable"); }; socket.onclose = () => { state.socket = null; if (!authorized && !state.deviceConnected) setConnectionState("unavailable"); }; } catch { clearDeviceSession(); setConnectionState("unavailable"); } }

async function logout() { try { if (state.accountToken) await apiFetch("/api/auth/logout", { method: "POST", headers: authHeaders() }); } catch { /* a sessão local ainda pode ser encerrada */ } if (state.socket) state.socket.close(); clearAccountSession(); state.chat = []; setLoginVisible(true); showAccountPicker(); showToast("Você saiu da conta AIvyn."); }

async function openWorkspace() { renderAccountChrome(); setLoginVisible(false); setConnectionState("loading"); selectRoute(); setBodyReady(); await Promise.allSettled([loadHome(), loadDevices(), loadMemory(), resumeDevice()]); if (new URLSearchParams(location.search).has("created")) showToast("Conta criada. Vyn está pronta para começar."); }

$("#email-next")?.addEventListener("click", continueFromEmail);
$("#confirm-back")?.addEventListener("click", () => setLoginStep("email"));
$("#confirm-next")?.addEventListener("click", continueFromConfirm);
$("#password-back")?.addEventListener("click", () => setLoginStep("confirm"));
$("#turnstile-retry")?.addEventListener("click", () => {
  if (state.turnstileWidgetId !== null && window.turnstile?.remove) window.turnstile.remove(state.turnstileWidgetId);
  state.turnstileWidgetId = null;
  $("#login-turnstile")?.replaceChildren();
  initializeTurnstile();
});

$("#use-other-account")?.addEventListener("click", () => selectLoginAccount()); $("#back-picker")?.addEventListener("click", showAccountPicker); $("#login-form")?.addEventListener("submit", login); $("#chat-form")?.addEventListener("submit", sendChat); $("#logout-button")?.addEventListener("click", logout); $("#settings-logout")?.addEventListener("click", logout); $("#pair-button")?.addEventListener("click", () => $("#pairing-code").value.replace(/[^0-9A-Z]/gi, "").length === 10 ? startPairing() : discoverPc()); $("#pair-reset")?.addEventListener("click", () => { $("#pairing-code").value = ""; setPairStatus("Conexão cancelada. Você pode tentar novamente."); }); $("#pairing-code")?.addEventListener("input", (event) => { event.target.value = formatPairingCode(event.target.value); }); $("#account-menu-button")?.addEventListener("click", () => { const menu = $("#account-menu"); const open = menu.hidden; menu.hidden = !open; $("#account-menu-button").setAttribute("aria-expanded", String(open)); }); $$("[data-route]").forEach((link) => link.addEventListener("click", () => selectRoute(link.dataset.route))); window.addEventListener("hashchange", () => selectRoute()); $("#chat-input")?.addEventListener("input", (event) => { event.target.style.height = "auto"; event.target.style.height = `${Math.min(event.target.scrollHeight, 140)}px`; });

(async () => { renderSavedAccounts(); const restored = await restoreAccount(); if (restored) { if (desktopFlow) await completeDesktopLogin(); else await openWorkspace(); } else { setLoginVisible(true); showAccountPicker(); setBodyReady(); if (desktopFlow?.invalid) setLoginError("Não foi possível concluir o login no app."); } })().catch(() => { setLoginVisible(true); showAccountPicker(); setBodyReady(); setLoginError("Não foi possível abrir a conta agora."); });
