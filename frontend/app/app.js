import { installMarkdownNavigation, renderMarkdown } from "./markdown.js";
import { initializeLibrary, showLibrary } from "./library.js?v=20261224-3";

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];
const configuredOrigins = Array.isArray(window.AIVYN_CONFIG?.apiOrigins)
  ? window.AIVYN_CONFIG.apiOrigins
  : [window.AIVYN_CONFIG?.apiOrigin || window.location.origin];
const API_ORIGINS = [...new Set(configuredOrigins.map((item) => String(item).replace(/\/$/, "")).filter(Boolean))];
const TURNSTILE_SITE_KEY = String(window.AIVYN_CONFIG?.turnstileSiteKey || "").trim();
const LOCAL_DEVELOPMENT = window.AIVYN_CONFIG?.localDevelopment === true
  && ["localhost", "127.0.0.1"].includes(window.location.hostname);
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
localStorage.removeItem("aivyn.savedAccounts");
// Drop the pre-cookie bearer left by older previews. The server session is
// re-established through the HttpOnly cookie on the next login.
sessionStorage.removeItem("aivyn.accountSession");

const state = {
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
  usage: null,
  agents: [],
  agentTab: "recent",
  agentExamplesOpen: false,
  agentEditingId: "",
  agentDialogReturnFocus: "#create-agent",
  accountMenuOpen: false,
  hasOlderMessages: false,
  conversationId: null,
  conversations: [],
  hasMoreConversations: false,
  memoryHasMore: false,
  memoryBeforeId: null,
  memoryPreference: "ask",
  memoryMessageIds: new Set(),
  pendingLoginEmail: "",
  pendingLoginAccount: null,
  accountRestoreError: "",
  captchaToken: "",
  turnstileWidgetId: null,
  turnstileLoadPromise: null,
  identityPopup: null,
  identityPopupState: "",
  identityPopupMonitor: null,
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
  // Cookie-authenticated requests must never be redirected to a different API
  // origin. The current configuration intentionally exposes one canonical
  // origin; keeping the guard here prevents a future config from widening it.
  const canFailOver = false;
  const startIndex = canFailOver ? apiOriginIndex : 0;
  for (let offset = 0; offset < API_ORIGINS.length; offset += 1) {
    const index = (startIndex + offset) % API_ORIGINS.length;
    try {
      const response = await fetch(apiUrl(path, API_ORIGINS[index]), { credentials: "include", ...options });
      if (canFailOver && (response.status === 404 || response.status === 405 || response.status >= 500) && offset < API_ORIGINS.length - 1) continue;
      apiOriginIndex = index;
      return response;
    } catch {
      if (!canFailOver || offset === API_ORIGINS.length - 1) break;
    }
  }
  throw new Error("Não foi possível alcançar a AIvyn agora. Tente novamente em instantes.");
}

function responseMessage(payload, fallback) {
  const detail = payload?.detail;
  return payload?.error?.message || (typeof detail === "string" ? detail : detail?.message) || payload?.message || fallback;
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

function authHeaders() {
  return state.deviceId && state.deviceConnected ? { "X-Aivyn-Device": state.deviceId } : {};
}

function setBodyReady() { document.body.classList.remove("booting"); }
function setLoginVisible(visible) {
  $("#login-screen").hidden = !visible;
  $("#workspace-screen").hidden = visible;
  document.body.classList.toggle("is-authenticated", !visible);
  document.title = visible ? "Entrar · AIvyn" : "AIvyn · Conversa";
}
function showToast(message) { const toast = $("#toast"); toast.textContent = message; toast.classList.add("is-visible"); window.clearTimeout(showToast.timer); showToast.timer = window.setTimeout(() => toast.classList.remove("is-visible"), 4200); }
function setLoginError(message = "") { $("#login-error").textContent = message; $("#password-error").textContent = message; $("#confirm-error").textContent = message; }
function localPart(email = "") { return String(email).split("@")[0] || ""; }
function setButtonBusy(button, busy, label = "") { if (!button) return; button.disabled = busy; button.classList.toggle("is-loading", busy); if (label && !busy) button.textContent = label; }
function applyEnvironmentUi() { $$('[data-local-only]').forEach((element) => { element.hidden = !LOCAL_DEVELOPMENT; }); }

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
  if (LOCAL_DEVELOPMENT) {
    state.captchaToken = "local-development-only";
    if (widget) widget.hidden = true;
    if (retryButton) retryButton.hidden = true;
    nextButton.disabled = false;
    setTurnstileStatus("A verificação humana fica ativa no AIvyn publicado. Neste acesso local ela não bloqueia o desenvolvimento.");
    return;
  }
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
  const name = account?.display_name || "Bem-vindo de volta";
  const initial = (account?.display_name || localPart(email) || "A").slice(0, 1).toUpperCase();
  [$("#confirm-email"), $("#password-email")].forEach((element) => { if (element) element.textContent = email; });
  [$("#confirm-name"), $("#password-name")].forEach((element) => { if (element) element.textContent = name; });
  [$("#confirm-avatar"), $("#password-avatar")].forEach((element) => { if (element) element.textContent = initial; });
}

function showAccountPicker() {
  state.pendingLoginEmail = ""; state.pendingLoginAccount = null;
  $("#account-picker").hidden = false; $("#login-form").hidden = true; $("#login-status").hidden = true; $("#login-status").textContent = ""; $("#login-email").value = ""; $("#login-password").value = ""; setLoginError("");
  $("#open-native-login")?.setAttribute("aria-expanded", "false");
}

function identityEntryUrl() {
  return `${API_ORIGINS[0]}/api/auth/itsaivyn/start`;
}

function createPopupState() {
  const bytes = crypto.getRandomValues(new Uint8Array(32));
  let binary = "";
  bytes.forEach((byte) => { binary += String.fromCharCode(byte); });
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/g, "");
}

function setPopupLoginStatus(message, error = false) {
  const target = $("#login-status");
  if (!target) return;
  target.textContent = message;
  target.hidden = false;
  target.classList.toggle("is-error", error);
}

function beginIdentityLogin(event) {
  event?.preventDefault();
  if (desktopFlow) {
    const target = new URL(identityEntryUrl());
    if (desktopFlow.invalid) {
      setLoginError("Não foi possível concluir o login no app.");
      return;
    }
    target.searchParams.set("desktop", "1");
    target.searchParams.set("return_uri", desktopFlow.returnUri);
    target.searchParams.set("state", desktopFlow.state);
    window.location.assign(target.toString());
    return;
  }
  if (state.identityPopup && !state.identityPopup.closed) {
    state.identityPopup.focus();
    return;
  }
  const flowState = createPopupState();
  const target = new URL(identityEntryUrl());
  target.searchParams.set("popup", "1");
  target.searchParams.set("popup_state", flowState);
  target.searchParams.set("popup_origin", window.location.origin);
  const width = 440;
  const height = 680;
  const left = Math.max(0, Math.round(window.screenX + (window.outerWidth - width) / 2));
  const top = Math.max(0, Math.round(window.screenY + (window.outerHeight - height) / 2));
  const popup = window.open(target.toString(), "itsaivyn-account", `popup=yes,width=${width},height=${height},left=${left},top=${top},resizable=yes,scrollbars=yes`);
  if (!popup) {
    setPopupLoginStatus("Seu navegador bloqueou a janela de entrada. Permita a abertura desta janela e tente novamente.", true);
    return;
  }
  state.identityPopup = popup;
  state.identityPopupState = flowState;
  $("#login-status").hidden = true;
  window.clearInterval(state.identityPopupMonitor);
  state.identityPopupMonitor = window.setInterval(() => {
    if (state.identityPopup && state.identityPopup.closed) {
      window.clearInterval(state.identityPopupMonitor);
      state.identityPopupMonitor = null;
      state.identityPopup = null;
      state.identityPopupState = "";
      setPopupLoginStatus("A janela de entrada foi fechada antes de concluir o acesso.");
    }
  }, 350);
}

window.addEventListener("message", async (event) => {
  if (event.origin !== window.location.origin || event.source !== state.identityPopup) return;
  const message = event.data;
  if (!message || message.type !== "aivyn:itsaivyn:complete" || message.state !== state.identityPopupState) return;
  window.clearInterval(state.identityPopupMonitor);
  state.identityPopupMonitor = null;
  const popup = state.identityPopup;
  state.identityPopup = null;
  state.identityPopupState = "";
  try { popup?.close(); } catch { /* janela já foi encerrada */ }
  if (message.result === "complete") {
    setPopupLoginStatus("Finalizando sua entrada…");
    const restored = await consumeIdentityTicket();
    if (restored) {
      if (desktopFlow) await completeDesktopLogin(); else await openWorkspace();
      return;
    }
    setPopupLoginStatus(state.accountRestoreError || "Não foi possível concluir o acesso. Tente novamente.", true);
    return;
  }
  const errors = {
    account_conflict: "Esta identidade está vinculada a outra conta AIvyn. Entre por essa conta para continuar.",
    account_unavailable: "Esta conta não está disponível agora. Tente novamente mais tarde.",
    unavailable: "O acesso pela identidade itsaivyn não está disponível agora.",
    sign_in_failed: "Não foi possível confirmar sua identidade. Tente novamente.",
  };
  setPopupLoginStatus(errors[message.reason] || "A entrada foi cancelada. Você pode tentar novamente.", true);
});

function openNativeLogin() {
  const form = $("#login-form");
  const button = $("#open-native-login");
  const opening = form.hidden;
  if (opening) {
    $("#account-picker").hidden = true;
    form.hidden = false;
    button?.setAttribute("aria-expanded", "true");
    setLoginError("");
    setLoginStep("email");
  } else {
    showAccountPicker();
  }
}

function setAccountSession(account) {
  state.account = account;
}

function clearAccountSession() {
  state.account = null;
}

async function login(event) {
  event.preventDefault(); const email = state.pendingLoginEmail || $("#login-email").value.trim().toLowerCase(); const password = $("#login-password").value; setLoginError("");
  if (!state.captchaToken) { setLoginStep("confirm"); $("#confirm-error").textContent = "A verificação expirou. Conclua novamente para entrar."; return; }
  if (!email || !$("#login-email").checkValidity()) { $("#password-error").textContent = "Informe o e-mail da sua conta AIvyn."; return; }
  const button = $("#login-button"); setButtonBusy(button, true); button.textContent = "Entrando";
  try {
    const response = await apiFetch("/api/auth/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email, password, captcha_token: state.captchaToken }) });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const message = response.status === 401 ? "E-mail ou senha incorretos. Confira os dados e tente novamente."
        : response.status === 429 ? "Muitas tentativas. Aguarde alguns minutos e tente novamente."
          : response.status >= 500 ? "O acesso está temporariamente indisponível. Tente novamente em instantes."
            : responseMessage(payload, "Não foi possível entrar agora. Revise os dados e tente novamente.");
      throw new Error(message);
    }
    setAccountSession(payload.account);
    if (desktopFlow) { await completeDesktopLogin(); return; }
    await openWorkspace();
  } catch (error) {
    $("#password-error").textContent = error?.message || "Não foi possível entrar agora. Tente novamente.";
  } finally { setButtonBusy(button, false, "Entrar"); resetTurnstileAfterAttempt(); }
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
  const typed = $("#login-email").value.trim().toLowerCase();
  setLoginError("");
  if (!typed || !$("#login-email").checkValidity()) { $("#login-error").textContent = "Informe um endereço de e-mail válido."; $("#login-email").focus(); return; }
  state.pendingLoginEmail = typed; state.pendingLoginAccount = null; renderPendingLogin(null); setLoginStep("confirm");
}

function continueFromConfirm() {
  setLoginError(""); if (!state.captchaToken) { $("#confirm-error").textContent = "Conclua a verificação para continuar."; return; } setLoginStep("password");
}

async function restoreAccount() {
  state.accountRestoreError = "";
  try {
    const response = await apiFetch("/api/auth/me", { cache: "no-store" });
    if (!response.ok) {
      if ([401, 403].includes(response.status)) { clearAccountSession(); return false; }
      state.accountRestoreError = "Não foi possível verificar sua sessão agora. Tente entrar novamente.";
      return false;
    }
    const payload = await response.json(); state.account = payload.account; return true;
  } catch {
    state.accountRestoreError = "Não foi possível conectar para verificar sua sessão. Tente novamente em instantes.";
    return false;
  }
}

async function restoreSessionBeforeShowingLogin() {
  document.body.classList.remove("session-check-failed");
  document.body.classList.add("booting");
  $("#session-restore").hidden = false;
  $("#session-restore-message").textContent = "Verificando sua sessão…";
  $("#session-restore-retry").hidden = true;
  state.accountRestoreError = "";
  try {
    const ticketConsumed = await consumeIdentityTicket();
    const restored = ticketConsumed || await restoreAccount();
    if (restored) {
      $("#session-restore").hidden = true;
      if (desktopFlow) await completeDesktopLogin(); else await openWorkspace();
      return;
    }
    if (state.accountRestoreError) {
      document.body.classList.remove("booting");
      document.body.classList.add("session-check-failed");
      $("#session-restore-message").textContent = state.accountRestoreError;
      $("#session-restore-retry").hidden = false;
      return;
    }
    $("#session-restore").hidden = true;
    setLoginVisible(true);
    showAccountPicker();
    setBodyReady();
    if (desktopFlow?.invalid) setLoginError("Não foi possível concluir o login no app.");
  } catch {
    document.body.classList.remove("booting");
    document.body.classList.add("session-check-failed");
    $("#session-restore-message").textContent = "Não foi possível confirmar sua sessão agora. Tente novamente.";
    $("#session-restore-retry").hidden = false;
  }
}

async function consumeIdentityTicket() {
  try {
    const response = await fetch(apiUrl("/api/auth/itsaivyn/session", API_ORIGINS[0]), {
      credentials: "include",
      cache: "no-store",
    });
    if ([401, 404].includes(response.status)) return false;
    const payload = await response.json().catch(() => ({}));
    if (!response.ok || !payload.account) {
      throw new Error(responseMessage(payload, "Não foi possível concluir o acesso."));
    }
    setAccountSession(payload.account);
    return true;
  } catch {
    state.accountRestoreError = "Não foi possível concluir o acesso. Tente novamente em instantes.";
    return false;
  }
}

function applyIdentityCallbackMessage() {
  const params = new URLSearchParams(window.location.search);
  const code = params.get("auth_error");
  if (!code) return;
  const messages = {
    account_conflict: "Esta identidade corresponde a uma conta AIvyn independente. Entre por essa conta para continuar.",
    account_unavailable: "Esta conta não está disponível. Entre em contato com o suporte.",
    sign_in_failed: "Não foi possível confirmar sua identidade. Tente novamente.",
    unavailable: "O acesso pela identidade itsaivyn não está disponível agora.",
  };
  const target = $("#login-status");
  target.textContent = messages[code] || "Não foi possível concluir o acesso. Tente novamente.";
  target.hidden = false;
  params.delete("auth_error");
  const query = params.toString();
  history.replaceState(null, "", `${window.location.pathname}${query ? `?${query}` : ""}${window.location.hash}`);
}

function routeName() { return location.hash.replace(/^#/, "") || "home"; }
function selectRoute(route = routeName()) {
  const valid = ["home", "conversations", "agents", "memory", "devices", "settings", "library"].includes(route) ? route : "home";
  $$("[data-view]").forEach((view) => view.classList.toggle("is-active", view.dataset.view === valid));
  $$(`[data-route]`).forEach((link) => { if (link.dataset.route === valid) link.setAttribute("aria-current", "page"); else link.removeAttribute("aria-current"); });
  if (location.hash !== `#${valid}`) history.replaceState(null, "", `#${valid}`);
  const routeTitles = { home: "Conversa", conversations: "Histórico", agents: "Agentes", memory: "Memória", devices: "Dispositivos", settings: "Configurações", library: "Biblioteca" };
  if (!$("#workspace-screen")?.hidden) document.title = `AIvyn · ${routeTitles[valid]}`;
  if (valid === "conversations") loadConversations();
  if (valid === "agents") renderAgents();
  if (valid === "devices") loadDevices();
  if (valid === "memory") loadMemory();
  if (valid === "library") showLibrary();
}

function accountName() { return state.account?.display_name || localPart(state.account?.email) || "Conta AIvyn"; }
function renderAccountChrome() {
  const name = accountName();
  const initial = name.trim().slice(0, 1).toLocaleUpperCase("pt-BR");
  const nameTarget = $("#account-name"); const menuName = $("#account-menu-name"); const avatarTarget = $("#account-initial"); const menuAvatar = $("#account-menu-initial"); const workspaceAvatar = $("#agents-workspace-avatar"); const settingsEmail = $("#settings-email"); const settingsProfile = $("#settings-profile");
  if (nameTarget) nameTarget.textContent = name;
  if (menuName) menuName.textContent = name;
  if (avatarTarget) avatarTarget.textContent = initial;
  if (menuAvatar) menuAvatar.textContent = initial;
  if (workspaceAvatar) workspaceAvatar.textContent = initial;
  if (settingsEmail) settingsEmail.textContent = state.account?.email || "—";
  const loginMethod = state.account?.profile?.login_method === "itsaivyn_oidc" ? "Acesso via itsaivyn" : "Acesso com e-mail AIvyn";
  if (settingsProfile) settingsProfile.textContent = `${name} · ${loginMethod}`;
  state.agents = loadAgentDrafts();
  updateAgentCount();
}

const agentExamples = [
  { name: "Revisor de propostas", purpose: "Revise propostas, aponte ambiguidades e sugira melhorias mantendo o tom original." },
  { name: "Planejador de projetos", purpose: "Transforme um objetivo em etapas, dependências e próximos passos claros." },
  { name: "Organizador de estudos", purpose: "Divida um tema em sessões de estudo e prepare perguntas para revisar o conteúdo." },
];

function agentStorageKey() {
  const accountKey = state.account?.user_id || state.account?.email || "guest";
  return `aivyn.agent-drafts.v1.${encodeURIComponent(accountKey)}`;
}

function loadAgentDrafts() {
  try {
    const value = JSON.parse(localStorage.getItem(agentStorageKey()) || "[]");
    return Array.isArray(value) ? value.filter((item) => item && typeof item.id === "string" && typeof item.name === "string" && typeof item.purpose === "string").slice(0, 100) : [];
  } catch {
    return [];
  }
}

function saveAgentDrafts() {
  try {
    localStorage.setItem(agentStorageKey(), JSON.stringify(state.agents.slice(0, 100)));
    return true;
  } catch {
    showToast("Não foi possível salvar o rascunho neste dispositivo.");
    return false;
  }
}

function updateAgentCount() {
  const count = $("#agent-created-count");
  if (count) count.textContent = String(state.agents.length);
}

function renderAgents() {
  const list = $("#agents-list");
  const empty = $("#agents-empty");
  const examples = $("#agent-examples");
  if (!list || !empty || !examples) return;
  const query = $("#agent-search-input")?.value.trim().toLocaleLowerCase("pt-BR") || "";
  const createdTab = state.agentTab === "created";
  $("#agent-tab-recent")?.setAttribute("aria-selected", String(!createdTab));
  $("#agent-tab-created")?.setAttribute("aria-selected", String(createdTab));
  $("#agent-list-panel")?.setAttribute("aria-labelledby", createdTab ? "agent-tab-created" : "agent-tab-recent");
  examples.hidden = !state.agentExamplesOpen;
  if (state.agentExamplesOpen) {
    list.hidden = true;
    empty.hidden = true;
    renderAgentExamples(query);
    return;
  }
  examples.replaceChildren();
  const filtered = createdTab
    ? state.agents.filter((agent) => `${agent.name} ${agent.purpose}`.toLocaleLowerCase("pt-BR").includes(query))
    : [];
  list.replaceChildren();
  filtered.forEach((agent) => {
    const item = document.createElement("article");
    item.className = "agent-draft-row";
    const copy = document.createElement("div");
    copy.className = "agent-draft-copy";
    const heading = document.createElement("h2");
    heading.textContent = agent.name;
    const purpose = document.createElement("p");
    purpose.textContent = agent.purpose;
    const status = document.createElement("span");
    status.className = "agent-draft-status";
    status.textContent = "Rascunho";
    copy.append(heading, purpose, status);
    const actions = document.createElement("div");
    actions.className = "agent-draft-actions";
    actions.dataset.aivynCornerGroup = "row";
    const edit = document.createElement("button");
    edit.type = "button";
    edit.textContent = "Editar";
    edit.addEventListener("click", () => openAgentDialog(agent));
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "agent-draft-remove";
    remove.textContent = "Remover";
    remove.setAttribute("aria-label", `Remover rascunho ${agent.name}`);
    remove.addEventListener("click", () => {
      state.agents = state.agents.filter((entry) => entry.id !== agent.id);
      saveAgentDrafts();
      updateAgentCount();
      renderAgents();
    });
    actions.append(edit, remove);
    edit.dataset.aivynCornerItem = "";
    remove.dataset.aivynCornerItem = "";
    item.append(copy, actions);
    list.append(item);
  });
  const hasMatches = filtered.length > 0;
  list.hidden = !hasMatches;
  empty.hidden = hasMatches;
  if (createdTab && state.agents.length && !hasMatches) {
    $("#agents-empty-title").textContent = query ? "Nenhum agente encontrado" : "Nenhum agente criado";
    $("#agents-empty-copy").textContent = query ? "Tente outro termo de busca." : "Crie um rascunho ou comece com um exemplo.";
  } else {
    $("#agents-empty-title").textContent = "Nenhum agente usado recentemente";
    $("#agents-empty-copy").textContent = query ? "Não há agentes recentes com esse nome." : "Crie um rascunho ou comece com um exemplo.";
  }
  if (query) $("#agents-empty-title").textContent = "Nenhum agente encontrado";
}

function renderAgentExamples(query = "") {
  const container = $("#agent-examples");
  if (!container) return;
  container.replaceChildren();
  const matches = agentExamples.filter((item) => `${item.name} ${item.purpose}`.toLocaleLowerCase("pt-BR").includes(query));
  if (!matches.length) {
    const empty = document.createElement("p");
    empty.className = "agent-examples-empty";
    empty.textContent = "Nenhum exemplo corresponde à busca.";
    container.append(empty);
    return;
  }
  matches.forEach((example) => {
    const card = document.createElement("article");
    card.className = "agent-example-row";
    const heading = document.createElement("h2");
    heading.textContent = example.name;
    const purpose = document.createElement("p");
    purpose.textContent = example.purpose;
    const use = document.createElement("button");
    use.type = "button";
    use.textContent = "Usar exemplo";
    use.addEventListener("click", () => openAgentDialog(example));
    card.append(heading, purpose, use);
    container.append(card);
  });
}

function openAgentDialog(agent = null) {
  const dialog = $("#agent-dialog");
  if (!dialog) return;
  state.agentEditingId = agent?.id || "";
  $("#agent-dialog-title").textContent = agent ? "Editar rascunho" : "Criar agente";
  $("#agent-name-input").value = agent?.name || "";
  $("#agent-purpose-input").value = agent?.purpose || "";
  if (!dialog.open) dialog.showModal();
  window.requestAnimationFrame(() => $("#agent-name-input")?.focus());
}

function closeAgentDialog() {
  const dialog = $("#agent-dialog");
  state.agentDialogReturnFocus = "#create-agent";
  if (dialog?.open) dialog.close();
  else $("#create-agent")?.focus();
}

function formatTokens(value) {
  return new Intl.NumberFormat("pt-BR").format(Math.max(0, Number(value) || 0));
}

function formatUsageReset(value) {
  if (!value) return "Recomeça no próximo uso";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Horário de renovação indisponível";
  return `Renova ${date.toLocaleString("pt-BR", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" })}`;
}

function renderUsage(snapshot) {
  state.usage = snapshot;
  const windows = snapshot?.windows || {};
  const five = windows.five_hour;
  const weekly = windows.weekly;
  if (!five || !weekly) return;
  const ratio = (window) => Math.min(1, Math.max(0, window.used_tokens / Math.max(1, window.limit_tokens)));
  const maxUsed = Math.max(ratio(five), ratio(weekly));
  const circle = $("#usage-progress");
  if (circle) circle.style.strokeDashoffset = String(44 * maxUsed);
  const meter = $("#usage-meter");
  const limiting = ratio(five) >= ratio(weekly) ? five : weekly;
  const meterLabel = `Uso do plano grátis: ${formatTokens(limiting.used_tokens)} de ${formatTokens(limiting.limit_tokens)} tokens`;
  if (meter) { meter.setAttribute("aria-label", meterLabel); meter.title = meterLabel; }
  $("#usage-five-hour").textContent = `${formatTokens(five.used_tokens)} / ${formatTokens(five.limit_tokens)}`;
  $("#usage-weekly").textContent = `${formatTokens(weekly.used_tokens)} / ${formatTokens(weekly.limit_tokens)}`;
  $("#usage-five-hour-reset").textContent = formatUsageReset(five.reset_at);
  $("#usage-weekly-reset").textContent = formatUsageReset(weekly.reset_at);
  $("#usage-five-hour-bar").style.transform = `scaleX(${ratio(five)})`;
  $("#usage-weekly-bar").style.transform = `scaleX(${ratio(weekly)})`;
  $("#usage-refresh-state").textContent = snapshot?.estimated ? "Estimativa" : "Atualizado";
}

async function loadUsage() {
  try {
    const response = await apiFetch("/api/ai/usage", { headers: authHeaders(), cache: "no-store" });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(responseMessage(payload, "Uso indisponível"));
    renderUsage(payload);
  } catch {
    $("#usage-refresh-state").textContent = "Indisponível";
    const meter = $("#usage-meter");
    if (meter) meter.setAttribute("aria-label", "Uso do plano grátis indisponível");
  }
}

function openAccountMenu() {
  const trigger = $("#account-trigger");
  const menu = $("#account-menu");
  if (!trigger || !menu) return;
  state.accountMenuOpen = true;
  menu.hidden = false;
  trigger.setAttribute("aria-expanded", "true");
  menu.focus();
  loadUsage();
}

function closeAccountMenu(restoreFocus = false) {
  const trigger = $("#account-trigger");
  const menu = $("#account-menu");
  if (!menu || menu.hidden) return;
  state.accountMenuOpen = false;
  menu.hidden = true;
  trigger?.setAttribute("aria-expanded", "false");
  if (restoreFocus) trigger?.focus();
}

function renderChat() {
  const container = $("#chat-messages"); container.replaceChildren();
  installMarkdownNavigation(container);
  if (!state.chat.length) {
    const empty = document.createElement("div"); empty.className = "chat-empty";
    empty.textContent = "O que você quer resolver?";
    container.append(empty); return;
  }
  if (state.hasOlderMessages) {
    const older = document.createElement("button"); older.type = "button"; older.className = "load-older-messages"; older.textContent = "Carregar mensagens anteriores"; older.addEventListener("click", loadOlderMessages); container.append(older);
  }
  state.chat.forEach((message) => {
    const item = document.createElement("article"); item.className = `chat-message ${message.role}`;
    const content = document.createElement("div"); content.className = "message-content";
    const sharedContextMarker = "\n\n[Contexto local compartilhado após confirmação]\n";
    const sharedContextIndex = message.role === "user" ? String(message.content || "").indexOf(sharedContextMarker) : -1;
    if (sharedContextIndex >= 0) {
      renderMarkdown(content, message.content.slice(0, sharedContextIndex));
      const context = document.createElement("details"); context.className = "message-shared-local-context";
      const summary = document.createElement("summary"); summary.textContent = "Trecho local enviado após confirmação";
      const excerpt = document.createElement("div"); excerpt.className = "message-shared-local-context-content";
      renderMarkdown(excerpt, message.content.slice(sharedContextIndex + sharedContextMarker.length));
      context.append(summary, excerpt); content.append(context);
    } else {
      renderMarkdown(content, message.content);
    }
    item.append(content);
    window.aivynWindows?.renderMessageAttachments?.(item, message.attachments);
    if (message.role === "user" && message.message_id && ["pending", "unknown"].includes(message.state)) {
      const actions = document.createElement("div"); actions.className = "message-actions"; actions.dataset.aivynCornerGroup = "row";
      const check = document.createElement("button"); check.type = "button"; check.dataset.aivynCornerItem = ""; check.textContent = message.state === "unknown" ? "Consultar confirmação" : "Verificar envio"; check.addEventListener("click", () => verifyMessageDelivery(message)); actions.append(check);
      item.append(actions);
    }
    container.append(item);
  });
  container.scrollTop = container.scrollHeight;
}

async function loadHome() {
  $("#ai-state").textContent = "VERIFICANDO";
  try {
    const response = await apiFetch("/api/ai/status", { headers: authHeaders(), cache: "no-store" });
    if (!response.ok) throw new Error("status unavailable");
    const status = await response.json();
    const ready = Boolean(status.available || status.selected);
    $("#ai-state").textContent = ready ? "PRONTA" : "INDISPONÍVEL";
  } catch {
    $("#ai-state").textContent = "INDISPONÍVEL";
  }
}

async function sendChat(event) {
  event.preventDefault(); if ($("#chat-send")?.disabled) return;
  const input = $("#chat-input"); const typedContent = input.value.trim();
  const windows = window.aivynWindows;
  const attachments = windows?.peekPendingAttachments?.() || windows?.consumePendingAttachments?.() || [];
  if (!typedContent && attachments.length) { showToast("Os arquivos ficam neste computador. Escreva o que você quer fazer com eles."); return; }
  if (!typedContent) return;
  let modelContent = typedContent;
  let localContextApproved = false;
  if (attachments.length && windows?.prepareLocalAttachmentContext) {
    const prepared = await windows.prepareLocalAttachmentContext(typedContent, attachments);
    if (!prepared) return;
    modelContent = prepared.message || typedContent;
    localContextApproved = prepared.localContextApproved === true;
    windows.consumePendingAttachments?.();
  }
  const localAttachments = attachments.map(({ local_file, ...attachment }) => attachment);
  input.value = ""; input.style.height = "";
  const message = { role: "user", content: localContextApproved ? modelContent : typedContent, modelContent, local_context_approved: localContextApproved, attachments: localAttachments, project_id: state.conversationId ? null : windows?.getCurrentWorkProjectId?.() || null, message_id: crypto.randomUUID(), conversation_id: state.conversationId, state: "pending" };
  windows?.rememberLocalAttachments?.(message.message_id, attachments);
  state.chat.push(message); renderChat(); await postChatMessage(message);
}

async function postChatMessage(message) {
  const status = $("#chat-status"); status.textContent = "Enviando…"; setButtonBusy($("#chat-send"), true);
  try {
    const response = await apiFetch("/api/ai/chat", { method: "POST", headers: { ...authHeaders(), "Content-Type": "application/json" }, body: JSON.stringify({ message_id: message.message_id, conversation_id: message.conversation_id || state.conversationId, message: message.modelContent || message.content, local_context_approved: message.local_context_approved === true, max_tokens: 512 }) });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const error = new Error(responseMessage(payload, "Vyn não conseguiu responder agora."));
      error.status = response.status;
      error.code = payload?.detail?.code || payload?.error?.code || "";
      error.resetAt = payload?.detail?.reset_at || "";
      throw error;
    }
    if (!message.conversation_id && message.project_id) window.aivynWindows?.associateConversationProject?.(payload.conversation_id, message.project_id);
    state.conversationId = payload.conversation_id; status.textContent = "";
    await loadConversation(state.conversationId); await loadConversations();
    await loadUsage();
  } catch (error) {
    const quotaReached = error?.code === "usage_limit_reached";
    message.state = quotaReached ? "failed" : "pending";
    status.textContent = quotaReached
      ? `${error.message || "Limite de uso atingido."}${error.resetAt ? ` Renova ${formatUsageReset(error.resetAt).replace(/^Renova\s*/, "")}.` : ""}`
      : `${error.message || "Não foi possível confirmar o envio."} Você pode verificar o mesmo envio sem repetir a ação.`;
    if (quotaReached) await loadUsage();
  } finally { setButtonBusy($("#chat-send"), false); renderChat(); }
}

async function loadConversation(conversationId) {
  const response = await apiFetch(`/api/conversations/${encodeURIComponent(conversationId)}`, { headers: authHeaders(), cache: "no-store" });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(responseMessage(payload, "Não foi possível carregar a conversa."));
  state.conversationId = payload.conversation_id; syncConversationSelection(); window.aivynWindows?.markConversationRead?.(payload.conversation_id); window.aivynWindows?.setCurrentConversation?.(payload.conversation_id); state.chat = window.aivynWindows?.mergeLocalAttachments?.(payload.messages || []) || payload.messages || []; state.hasOlderMessages = Boolean(payload.has_more); renderChat(); return payload;
}

async function loadOlderMessages() {
  const first = state.chat[0]; if (!first?.message_id || !state.conversationId) return;
  const container = $("#chat-messages"); const oldHeight = container.scrollHeight; const oldTop = container.scrollTop;
  try {
    const response = await apiFetch(`/api/conversations/${encodeURIComponent(state.conversationId)}?before=${encodeURIComponent(first.message_id)}`, { headers: authHeaders(), cache: "no-store" });
    const payload = await response.json().catch(() => ({})); if (!response.ok) throw new Error(responseMessage(payload, "Não foi possível carregar as mensagens."));
    const older = window.aivynWindows?.mergeLocalAttachments?.(payload.messages || []) || payload.messages || [];
    state.chat = [...older, ...state.chat]; state.hasOlderMessages = Boolean(payload.has_more); renderChat(); container.scrollTop = container.scrollHeight - oldHeight + oldTop;
  } catch (error) { showToast(error.message || "Não foi possível carregar as mensagens."); }
}

function syncConversationSelection() {
  $$(".conversation-open[data-conversation-id]").forEach((button) => {
    button.setAttribute("aria-current", String(button.dataset.conversationId === state.conversationId));
  });
}

function renderConversations() {
  const list = $("#conversation-list"); if (!list) return; list.replaceChildren();
  const more = $("#load-more-conversations"); if (more) more.hidden = !state.hasMoreConversations;
  if (!state.conversations.length) { list.append(emptyPanel("focus", "Nenhuma conversa salva", "As conversas ficam aqui para você retomar ou apagar.")); window.aivynWindows?.refreshSidebarConversations?.(); return; }
  state.conversations.forEach((conversation) => {
    const row = document.createElement("article"); row.className = "conversation-row";
    const open = document.createElement("button"); open.type = "button"; open.className = "conversation-open"; open.setAttribute("aria-current", String(conversation.conversation_id === state.conversationId));
    open.dataset.conversationId = conversation.conversation_id;
    const visibleTitle = window.aivynWindows?.getConversationTitle?.(conversation.conversation_id, conversation.title || "Conversa") || conversation.title || "Conversa";
    open.title = visibleTitle;
    const title = document.createElement("strong"); title.textContent = visibleTitle; title.dataset.defaultTitle = conversation.title || "Conversa";
    const details = document.createElement("small"); details.textContent = `${conversation.message_count} mensagens · ${new Date(conversation.updated_at).toLocaleDateString("pt-BR")}`;
    open.append(title, details); open.addEventListener("click", async () => { try { await loadConversation(conversation.conversation_id); location.hash = "home"; } catch (error) { showToast(error.message); } });
    const remove = document.createElement("button"); remove.type = "button"; remove.className = "conversation-delete"; remove.textContent = "Apagar"; remove.addEventListener("click", () => deleteConversation(conversation));
    row.append(open, remove); list.append(row);
  });
  window.aivynWindows?.refreshSidebarConversations?.();
}

async function loadConversations({ openLatest = false, render = true, reset = true } = {}) {
  try {
    const params = new URLSearchParams({ limit: "50" });
    if (!reset && state.conversations.length) {
      const last = state.conversations.at(-1);
      params.set("before_updated_at", last.updated_at);
      params.set("before_conversation_id", last.conversation_id);
    }
    const response = await apiFetch(`/api/conversations?${params}`, { headers: authHeaders(), cache: "no-store" });
    const payload = await response.json().catch(() => ({})); if (!response.ok) throw new Error(responseMessage(payload, "Histórico indisponível agora."));
    const page = payload.conversations || [];
    state.conversations = reset ? page : [...state.conversations, ...page];
    state.hasMoreConversations = Boolean(payload.has_more); if (render) renderConversations();
    if (openLatest && !state.conversationId && state.conversations.length) await loadConversation(state.conversations[0].conversation_id);
  } catch (error) { if (render) { const list = $("#conversation-list"); if (list) list.replaceChildren(emptyPanel("refresh", "Histórico indisponível", error.message)); } }
}

async function loadMoreConversations() { await loadConversations({ reset: false }); }

async function deleteConversation(conversation) {
  try {
    const response = await apiFetch(`/api/conversations/${encodeURIComponent(conversation.conversation_id)}`, { method: "DELETE", headers: authHeaders() });
    const payload = await response.json().catch(() => ({})); if (!response.ok) throw new Error(responseMessage(payload, "Não foi possível apagar a conversa."));
    if (state.conversationId === conversation.conversation_id) { state.conversationId = null; state.chat = []; renderChat(); }
    await loadConversations(); showToast("Conversa apagada.");
  } catch (error) { showToast(error.message || "Não foi possível apagar a conversa."); }
}

window.aivynConversationActions = {
  async open(conversationId) {
    await loadConversation(conversationId);
    location.hash = "home";
    return true;
  },
  async branch(conversationId) {
    const response = await apiFetch(`/api/conversations/${encodeURIComponent(conversationId)}/branch`, { method: "POST", headers: authHeaders() });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(responseMessage(payload, "Não foi possível criar uma ramificação."));
    await loadConversations();
    await loadConversation(payload.conversation_id);
    location.hash = "home";
    return true;
  },
  openInNewWindow(conversationId) {
    return Boolean(window.aivynWindows?.openConversationInNewWindow?.(conversationId));
  },
  async delete(conversationId) {
    const conversation = state.conversations.find(item => item.conversation_id === conversationId);
    if (!conversation) throw new Error("Não encontrei essa conversa na lista atual.");
    await deleteConversation(conversation);
    return true;
  }
};

async function verifyMessageDelivery(message) {
  try {
    const response = await apiFetch(`/api/conversations/by-message/${encodeURIComponent(message.message_id)}`, { headers: authHeaders(), cache: "no-store" });
    const payload = await response.json().catch(() => ({})); if (!response.ok) throw new Error(responseMessage(payload, "Não encontrei o envio. Se quiser tentar de novo, envie uma nova mensagem."));
    if (payload.state === "pending") { showToast("A mensagem ainda está sendo processada."); return; }
    state.conversationId = payload.conversation_id; await loadConversation(payload.conversation_id); await loadConversations();
    if (payload.state === "unknown") showToast("O PC ainda não confirmou a ação. Confira o computador antes de pedir de novo.");
    else if (payload.state === "failed") showToast("A mensagem não foi concluída e não foi repetida.");
    else showToast("Resposta salva no histórico.");
  } catch (error) { showToast(error.message || "Não foi possível verificar o envio."); }
}

async function saveMessageMemory(message) {
  try {
    const response = await apiFetch("/api/memory/from-conversation", { method: "POST", headers: { ...authHeaders(), "Content-Type": "application/json" }, body: JSON.stringify({ conversation_id: message.conversation_id || state.conversationId, message_id: message.message_id }) });
    const payload = await response.json().catch(() => ({})); if (!response.ok) throw new Error(responseMessage(payload, "Não foi possível salvar essa memória."));
    message.memorySaved = true; state.memoryMessageIds.add(message.message_id); renderChat(); showToast("Salvo na sua memória pessoal.");
  } catch (error) { showToast(error.message || "Não foi possível salvar essa memória."); }
}

async function loadMemory({ reset = true } = {}) {
  const target = $("#memory-count"); const list = $("#memory-list"); target.classList.add("skeleton-line"); target.textContent = "Carregando";
  try {
    const params = new URLSearchParams({ limit: "50" });
    if (!reset && state.memoryBeforeId) params.set("before_id", String(state.memoryBeforeId));
    const response = await apiFetch(`/api/memory?${params}`, { headers: authHeaders(), cache: "no-store" }); const payload = await response.json().catch(() => ({})); if (!response.ok) throw new Error(responseMessage(payload, "Indisponível agora"));
    state.memoryPreference = payload.preference || "ask";
    if (reset) state.memoryMessageIds = new Set();
    for (const entry of (payload.entries || []).filter((item) => item.source === "aivyn-chat-confirmed")) if (entry.metadata?.message_id) state.memoryMessageIds.add(entry.metadata.message_id);
    state.memoryHasMore = Boolean(payload.has_more); state.memoryBeforeId = payload.entries?.at(-1)?.id || (reset ? null : state.memoryBeforeId);
    target.textContent = `${payload.confirmed_entries || 0} confirmadas · ${payload.pending_entries || 0} aguardando confirmação`;
    const more = $("#load-more-memory"); if (more) more.hidden = !state.memoryHasMore;
    if (reset) list.replaceChildren();
    if (!(payload.entries || []).length && reset) { list.append(emptyPanel("memory", "Sua memória está vazia", "Só guardaremos uma lembrança quando você confirmar.")); renderChat(); return; }
    payload.entries.forEach((entry) => {
      const card = document.createElement("article"); card.className = "memory-entry";
      const body = document.createElement("p"); body.textContent = entry.content;
      const status = document.createElement("small"); status.textContent = entry.consented_at ? "Confirmada" : "Aguardando sua confirmação";
      const actions = document.createElement("div"); actions.className = "memory-actions"; actions.dataset.aivynCornerGroup = "row";
      if (!entry.consented_at && state.memoryPreference !== "never") { const confirm = document.createElement("button"); confirm.type = "button"; confirm.dataset.aivynCornerItem = ""; confirm.textContent = "Confirmar"; confirm.addEventListener("click", () => confirmMemory(entry.id)); actions.append(confirm); }
      const remove = document.createElement("button"); remove.type = "button"; remove.dataset.aivynCornerItem = ""; remove.textContent = "Apagar"; remove.addEventListener("click", () => deleteMemory(entry.id)); actions.append(remove);
      card.append(body, status, actions); list.append(card);
    });
    renderChat();
  } catch (error) { target.textContent = error.message || "Indisponível agora"; if (reset) list.replaceChildren(); }
  finally { target.classList.remove("skeleton-line"); }
}

async function loadMoreMemory() { await loadMemory({ reset: false }); }

$("#load-more-conversations")?.addEventListener("click", loadMoreConversations);
$("#load-more-memory")?.addEventListener("click", loadMoreMemory);

async function confirmMemory(memoryId) {
  try { const response = await apiFetch(`/api/memory/${encodeURIComponent(memoryId)}/confirm`, { method: "POST", headers: authHeaders() }); const payload = await response.json().catch(() => ({})); if (!response.ok) throw new Error(responseMessage(payload, "Não foi possível confirmar.")); await loadMemory(); showToast("Memória confirmada."); }
  catch (error) { showToast(error.message || "Não foi possível confirmar."); }
}

async function deleteMemory(memoryId) {
  if (!window.confirm("Apagar esta memória pessoal?")) return;
  try { const response = await apiFetch(`/api/memory/${encodeURIComponent(memoryId)}`, { method: "DELETE", headers: authHeaders() }); const payload = await response.json().catch(() => ({})); if (!response.ok) throw new Error(responseMessage(payload, "Não foi possível apagar.")); await loadMemory(); showToast("Memória apagada."); }
  catch (error) { showToast(error.message || "Não foi possível apagar."); }
}

function startNewConversation() { state.conversationId = null; syncConversationSelection(); window.aivynWindows?.setCurrentConversation?.(null); state.chat = []; state.hasOlderMessages = false; $("#chat-status").textContent = ""; renderChat(); location.hash = "home"; $("#chat-input")?.focus(); }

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

async function discoverPc() { setConnectionState(state.connectionStatus === "unavailable" ? "retrying" : "finding"); setPairStatus(state.connectionStatus === "retrying" ? "Tentando encontrar um PC…" : "Procurando um PC na rede…"); try { const response = await apiFetch("/api/pairing/discover", { headers: authHeaders(), cache: "no-store" }); const payload = await response.json().catch(() => ({})); if (!response.ok || !payload.available || !payload.pairing_code) throw new Error(responseMessage(payload, "Nenhum PC disponível agora.")); $("#pairing-code").value = formatPairingCode(payload.pairing_code); await startPairing(); } catch (error) { setConnectionState("unavailable"); setPairStatus(`${error.message} Você também pode informar o código manualmente.`, true); $("#pairing-code").focus(); } }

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

async function resumeDevice() { if (sessionStorage.getItem("aivyn.deviceOwner") && sessionStorage.getItem("aivyn.deviceOwner") !== state.account?.user_id) clearDeviceSession(); if (!state.deviceToken || !state.deviceId) { setConnectionState("unavailable"); return; } setConnectionState("loading"); let authorized = false; try { const identity = await ensureIdentity(); identity.clientNonce = b64url(crypto.getRandomValues(new Uint8Array(24))); await writeIdentity(identity); const socket = new WebSocket(wsUrl()); state.socket = socket; socket.onopen = () => socket.send(JSON.stringify({ type: "hello", protocol: "1", device_name: identity.deviceName, platform: identity.platform, public_key: identity.publicKey, client_nonce: identity.clientNonce, session_token: state.deviceToken })); socket.onmessage = (event) => { const message = JSON.parse(event.data); if (message.type === "session_authorized") { authorized = true; state.deviceId = message.device_id; state.deviceConnected = true; sessionStorage.setItem("aivyn.deviceId", state.deviceId); sessionStorage.setItem("aivyn.deviceOwner", state.account?.user_id || ""); setConnectionState("connected"); loadDevices(); } else if (message.type === "session_revoked" || message.type === "error") { if (message.type === "session_revoked" || ["device_revoked", "session_invalid", "account_session_invalid", "device_owner_conflict"].includes(message.code)) clearDeviceSession(); setConnectionState("unavailable"); socket.close(); } }; socket.onerror = () => { if (!authorized) setConnectionState("unavailable"); }; socket.onclose = () => { state.socket = null; if (!authorized && !state.deviceConnected) setConnectionState("unavailable"); }; } catch { clearDeviceSession(); setConnectionState("unavailable"); } }

async function logout() { try { await apiFetch("/api/auth/logout", { method: "POST", headers: authHeaders() }); } catch { /* a sessão local ainda pode ser encerrada */ } if (state.socket) state.socket.close(); clearAccountSession(); state.chat = []; state.conversationId = null; state.conversations = []; setLoginVisible(true); showAccountPicker(); showToast("Você saiu da conta AIvyn."); }

async function openWorkspace() { renderAccountChrome(); setLoginVisible(false); setConnectionState("loading"); selectRoute(); setBodyReady(); await Promise.allSettled([loadHome(), loadDevices(), loadMemory(), loadConversations({ openLatest: true }), loadUsage(), resumeDevice()]); }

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

$("#use-other-account")?.addEventListener("click", beginIdentityLogin);
$("#session-restore-retry")?.addEventListener("click", restoreSessionBeforeShowingLogin);
$("#open-native-login")?.addEventListener("click", openNativeLogin);
$("#login-method-back")?.addEventListener("click", showAccountPicker);
$("#login-form")?.addEventListener("submit", login);
$("#chat-form")?.addEventListener("submit", sendChat);
$("#new-conversation")?.addEventListener("click", startNewConversation);
$("#new-conversation-history")?.addEventListener("click", startNewConversation);
$("#logout-button")?.addEventListener("click", logout);
$("#settings-logout")?.addEventListener("click", logout);
$("#account-trigger")?.addEventListener("click", () => $("#account-menu")?.hidden ? openAccountMenu() : closeAccountMenu());
$("#account-menu-logout")?.addEventListener("click", () => { closeAccountMenu(); logout(); });
$("#account-profile-link")?.addEventListener("click", () => closeAccountMenu());
$("#create-agent")?.addEventListener("click", () => openAgentDialog());
$("#create-agent-empty")?.addEventListener("click", () => openAgentDialog());
$("#explore-agent-examples")?.addEventListener("click", () => { state.agentExamplesOpen = true; renderAgents(); });
$("#agent-tab-recent")?.addEventListener("click", () => { state.agentTab = "recent"; state.agentExamplesOpen = false; renderAgents(); });
$("#agent-tab-created")?.addEventListener("click", () => { state.agentTab = "created"; state.agentExamplesOpen = false; renderAgents(); });
$("#agent-search-input")?.addEventListener("input", () => renderAgents());
$("#agent-dialog-close")?.addEventListener("click", closeAgentDialog);
$("#agent-dialog-cancel")?.addEventListener("click", closeAgentDialog);
$("#agent-dialog")?.addEventListener("close", () => {
  state.agentEditingId = "";
  window.requestAnimationFrame(() => $(state.agentDialogReturnFocus)?.focus());
});
$("#agent-form")?.addEventListener("submit", (event) => {
  event.preventDefault();
  const name = $("#agent-name-input").value.trim();
  const purpose = $("#agent-purpose-input").value.trim();
  if (!name || !purpose) return;
  const existing = state.agents.find((item) => item.id === state.agentEditingId);
  if (existing) {
    existing.name = name;
    existing.purpose = purpose;
    existing.updatedAt = new Date().toISOString();
  } else {
    state.agents.unshift({ id: crypto.randomUUID(), name, purpose, createdAt: new Date().toISOString(), updatedAt: new Date().toISOString(), state: "draft" });
  }
  if (!saveAgentDrafts()) return;
  updateAgentCount();
  state.agentTab = "created";
  state.agentExamplesOpen = false;
  $("#agent-search-input").value = "";
  state.agentDialogReturnFocus = "#agent-tab-created";
  $("#agent-dialog")?.close();
  renderAgents();
});
$("#pair-button")?.addEventListener("click", () => $("#pairing-code").value.replace(/[^0-9A-Z]/gi, "").length === 10 ? startPairing() : discoverPc());
$("#pair-reset")?.addEventListener("click", () => { $("#pairing-code").value = ""; setPairStatus("Conexão cancelada. Você pode tentar novamente."); });
$("#pairing-code")?.addEventListener("input", (event) => { event.target.value = formatPairingCode(event.target.value); });
$$(`[data-route]`).forEach((link) => link.addEventListener("click", () => { closeAccountMenu(); selectRoute(link.dataset.route); }));
window.addEventListener("hashchange", () => selectRoute());
initializeLibrary();
document.addEventListener("pointerdown", (event) => {
  const menu = $("#account-menu");
  if (state.accountMenuOpen && menu && !menu.contains(event.target) && !$("#account-trigger")?.contains(event.target)) closeAccountMenu();
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && state.accountMenuOpen) {
    event.preventDefault();
    closeAccountMenu(true);
  }
  if ((event.target === $("#agent-tab-recent") || event.target === $("#agent-tab-created")) && ["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) {
    event.preventDefault();
    const tabs = [$("#agent-tab-recent"), $("#agent-tab-created")];
    const active = tabs.indexOf(event.target);
    const next = event.key === "Home" ? 0 : event.key === "End" ? 1 : (active + (event.key === "ArrowRight" ? 1 : tabs.length - 1)) % tabs.length;
    tabs[next]?.focus();
    tabs[next]?.click();
  }
});
$("#chat-input")?.addEventListener("input", (event) => { event.target.style.height = "auto"; event.target.style.height = `${Math.min(event.target.scrollHeight, 140)}px`; });

(async () => {
  applyEnvironmentUi();
  applyIdentityCallbackMessage();
  await restoreSessionBeforeShowingLogin();
})();
