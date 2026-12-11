const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];
const configuredApiOrigins = Array.isArray(window.AIVYN_CONFIG?.apiOrigins)
  ? window.AIVYN_CONFIG.apiOrigins
  : [window.AIVYN_CONFIG?.apiOrigin || window.location.origin];
const API_ORIGINS = [...new Set(configuredApiOrigins.map((origin) => String(origin).replace(/\/$/, "")).filter(Boolean))];
let activeApiOriginIndex = 0;
let API_ORIGIN = API_ORIGINS[activeApiOriginIndex] || window.location.origin;
const apiUrl = (path) => `${API_ORIGIN}${path}`;

async function apiFetch(path, options = {}) {
  let lastError;
  for (let offset = 0; offset < API_ORIGINS.length; offset += 1) {
    const index = (activeApiOriginIndex + offset) % API_ORIGINS.length;
    const origin = API_ORIGINS[index];
    try {
      const response = await fetch(`${origin}${path}`, options);
      if (response.status >= 500 && offset < API_ORIGINS.length - 1) continue;
      activeApiOriginIndex = index;
      API_ORIGIN = origin;
      return response;
    } catch (error) {
      lastError = error;
    }
  }
  throw lastError || new Error("nenhum gateway AIvyn está disponível");
}

function rotateApiOrigin() {
  if (API_ORIGINS.length < 2) return;
  activeApiOriginIndex = (activeApiOriginIndex + 1) % API_ORIGINS.length;
  API_ORIGIN = API_ORIGINS[activeApiOriginIndex];
}

function responseMessage(payload, fallback) {
  return payload?.error?.message || payload?.detail || payload?.message || fallback;
}

const stateDot = $("#statusDot");
const stateLabel = $("#stateLabel");
const stateTitle = $("#stateTitle");
const stateMessage = $("#stateMessage");
const progressBar = $("#progressBar");
const connectButton = $("#connectButton");
const pairingCodeInput = $("#pairingCodeInput");
const resetButton = $("#resetButton");
const pairingView = $("#pairingView");
const authorizedView = $("#authorizedView");
const shellStatusDot = $("#shellStatusDot");
const shellStatusLabel = $("#shellStatusLabel");
const gatewayStateText = $("#gatewayStateText");
const overviewLastCheck = $("#overviewLastCheck");
const sessionExpiry = $("#sessionExpiry");
const dashboardPcName = $("#dashboardPcName");
const aiSummaryValue = $("#aiSummaryValue");
const aiSummaryNote = $("#aiSummaryNote");
const aiStatusDot = $("#aiStatusDot");
const aiStatusText = $("#aiStatusText");
const chatAiStatusText = $("#chatAiStatusText");
const aiModelName = $("#aiModelName");
const chatMessages = $("#chatMessages");
let chatEmpty = $("#chatEmpty");
const chatForm = $("#chatForm");
const chatInput = $("#chatInput");
const chatSubmit = $("#chatSubmit");
const appsGrid = $("#appsGrid");
const appsGridAll = $("#appsGridAll");
const activeAppsSection = $("#activeAppsSection");
const spotifyCard = $("#spotifyCard");
const spotifyCover = $("#spotifyCover");
const spotifyTrack = $("#spotifyTrack");
const spotifyArtist = $("#spotifyArtist");
const spotifyProgressBar = $("#spotifyProgressBar");
const spotifyPlayButton = $("#spotifyPlayButton");
const toast = $("#toast");
const skipLink = $("#skipLink");

const IDENTITY_DB = "orbit-identity";
const IDENTITY_STORE = "keys";
const IDENTITY_DB_VERSION = 2;

let identity;
let socket;
let sessionToken;
let sessionInfo;
let reconnectTimer;
let heartbeatTimer;
let expiryTimer;
let sessionInvalidating = false;
let pairingInProgress = false;
let pairingPhase = "idle";
let pairingRetryDelay = 1500;
let pairingRetryTimer;
let pairingCode = "";
let aiAvailable = false;
let activeProviderLabel = "AIvyn";
let authorizedShellVisible = false;
let initialDataLoaded = false;
let systemOverviewInFlight;
let systemPollTimer;
let overviewHasData = false;
let overviewErrorShown = false;
const chatHistory = [];
const CHAT_HISTORY_VERSION = 1;
const CHAT_HISTORY_MAX = 60;

function setState(kind, title, message, progress, label = "AIVYN") {
  stateLabel.textContent = label;
  stateTitle.textContent = title;
  stateMessage.textContent = message;
  progressBar.style.width = `${progress}%`;
  stateDot.classList.toggle("live", kind === "live");
  connectButton.disabled = kind === "busy";
  connectButton.classList.toggle("is-loading", kind === "busy");
  connectButton.setAttribute("aria-busy", String(kind === "busy"));
  const step = progress >= 90 ? 3 : progress >= 55 ? 2 : 1;
  $$(".connection-step").forEach((item) => {
    const current = Number(item.dataset.step);
    item.classList.toggle("is-active", current === step);
    item.classList.toggle("is-done", current < step);
  });
}

function syncPairingAction() {
  const label = connectButton?.querySelector(".button-label");
  const validCode = pairingCode.length === 10;
  if (label) label.textContent = validCode ? "Aproximar dispositivos" : "Encontrar PC na rede";
  if (connectButton && !connectButton.classList.contains("is-loading")) connectButton.disabled = false;
  connectButton?.setAttribute("aria-label", validCode ? "Aproximar dispositivos" : "Encontrar um PC disponível na mesma rede");
}

function setShellConnection(online, label = online ? "SESSÃO AUTORIZADA" : "RETOMANDO CONEXÃO") {
  shellStatusDot.classList.toggle("live", online);
  shellStatusLabel.textContent = label;
  if (gatewayStateText) gatewayStateText.textContent = online ? "Conexão ativa" : "Retomando conexão";
  if (overviewLastCheck) overviewLastCheck.textContent = online ? "agora" : "aguardando canal";
}

function b64url(bytes) {
  const binary = String.fromCharCode(...new Uint8Array(bytes));
  return btoa(binary).replaceAll("+", "-").replaceAll("/", "_").replaceAll("=", "");
}

function stableStringify(value) {
  if (value && typeof value === "object" && !Array.isArray(value)) {
    return `{${Object.keys(value).sort().map((key) => `${JSON.stringify(key)}:${stableStringify(value[key])}`).join(",")}}`;
  }
  return JSON.stringify(value);
}

function openIdentityDb() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(IDENTITY_DB, IDENTITY_DB_VERSION);
    request.onupgradeneeded = () => {
      if (!request.result.objectStoreNames.contains(IDENTITY_STORE)) request.result.createObjectStore(IDENTITY_STORE);
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

async function readIdentity() {
  const db = await openIdentityDb();
  return new Promise((resolve, reject) => {
    const request = db.transaction(IDENTITY_STORE, "readonly").objectStore(IDENTITY_STORE).get("current");
    request.onsuccess = () => resolve(request.result || null);
    request.onerror = () => reject(request.error);
  });
}

async function writeIdentity(value) {
  const db = await openIdentityDb();
  return new Promise((resolve, reject) => {
    const transaction = db.transaction(IDENTITY_STORE, "readwrite");
    transaction.objectStore(IDENTITY_STORE).put(value, "current");
    transaction.oncomplete = resolve;
    transaction.onerror = () => reject(transaction.error);
  });
}

async function deleteIdentity() {
  const db = await openIdentityDb();
  return new Promise((resolve, reject) => {
    const transaction = db.transaction(IDENTITY_STORE, "readwrite");
    transaction.objectStore(IDENTITY_STORE).delete("current");
    transaction.oncomplete = resolve;
    transaction.onerror = () => reject(transaction.error);
  });
}

async function clearSessionToken() {
  sessionToken = undefined;
  sessionInfo = undefined;
  if (identity) {
    delete identity.sessionToken;
    delete identity.session;
    await writeIdentity(identity);
  }
}

async function ensureIdentity() {
  const stored = await readIdentity();
  if (stored) return stored;
  const keyPair = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]);
  const exported = await crypto.subtle.exportKey("jwk", keyPair.publicKey);
  const publicKey = { kty: exported.kty, crv: exported.crv, x: exported.x, y: exported.y };
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(stableStringify(publicKey)));
  const value = { privateKey: keyPair.privateKey, publicKey, deviceId: `orb_${b64url(digest).slice(0, 24)}` };
  await writeIdentity(value);
  return value;
}

function randomNonce() { return b64url(crypto.getRandomValues(new Uint8Array(24))); }

function pairingPayload(message) {
  return new TextEncoder().encode(stableStringify({
    challenge: message.challenge,
    client_nonce: identity.clientNonce,
    device_id: message.device_id,
    device_name: identity.deviceName,
    platform: identity.platform,
  }));
}

function wsUrl() {
  const endpoint = new URL(`${API_ORIGIN}/ws/mobile`);
  endpoint.protocol = endpoint.protocol === "https:" ? "wss:" : "ws:";
  return endpoint.toString();
}

async function helloMessage(resume = false) {
  identity.clientNonce = randomNonce();
  const message = {
    type: "hello", protocol: "1", device_name: identity.deviceName, platform: identity.platform,
    public_key: identity.publicKey, client_nonce: identity.clientNonce,
  };
  if (!resume && pairingCode) {
    const compact = pairingCode.replaceAll("-", "");
    const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(compact));
    message.pairing_code_hash = Array.from(new Uint8Array(digest)).map((value) => value.toString(16).padStart(2, "0")).join("");
  }
  if (resume && sessionToken) message.session_token = sessionToken;
  return message;
}

function formatExpiry(expiresAt) {
  const remaining = new Date(expiresAt).getTime() - Date.now();
  if (!Number.isFinite(remaining) || remaining <= 0) return "expirada";
  const minutes = Math.ceil(remaining / 60000);
  if (minutes < 60) return `em ${minutes} min`;
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  return `em ${hours}h${rest ? ` ${rest}min` : ""}`;
}

async function renderSession(me, persist = true) {
  if (!me) return;
  sessionInfo = me;
  if (sessionExpiry) sessionExpiry.textContent = formatExpiry(me.expires_at);
  const settingsDeviceName = $("#settingsDeviceName");
  if (settingsDeviceName) settingsDeviceName.textContent = me.device_name || "Este dispositivo";
  if (persist && identity && sessionToken) {
    identity.session = me;
    await writeIdentity(identity);
  }
  clearInterval(expiryTimer);
  expiryTimer = setInterval(() => {
    if (sessionInfo && sessionExpiry) sessionExpiry.textContent = formatExpiry(sessionInfo.expires_at);
  }, 30000);
}

function showPairingView() {
  pairingView.hidden = false;
  authorizedView.hidden = true;
  authorizedShellVisible = false;
  document.body.classList.add("pairing-mode");
  if (skipLink) skipLink.href = "#pairingMain";
  document.body.classList.remove("booting");
}

function showAuthorizedShell(me) {
  const wasVisible = authorizedShellVisible && !authorizedView.hidden;
  if (!wasVisible) {
    pairingView.hidden = true;
    authorizedView.hidden = false;
  }
  authorizedShellVisible = true;
  document.body.classList.remove("pairing-mode");
  if (skipLink) skipLink.href = "#workspace";
  document.body.classList.remove("booting");
  void renderSession(me);
  setShellConnection(true);
  updateChatControls();
}

async function saveAuthorizedSession(token, me) {
  sessionToken = token;
  sessionInfo = me || sessionInfo;
  identity.sessionToken = token;
  if (me) identity.session = me;
  await writeIdentity(identity);
}

async function fetchSessionMe(token = sessionToken) {
  if (!token) return null;
  const response = await apiFetch("/api/session/me", { headers: { Authorization: `Bearer ${token}` }, cache: "no-store" });
  if (response.status === 401) return null;
  if (!response.ok) throw new Error(`gateway respondeu ${response.status}`);
  return response.json();
}

async function restoreStoredSession() {
  if (!identity?.sessionToken) return false;
  sessionToken = identity.sessionToken;
  const cachedSession = identity.session || {
    device_id: identity.deviceId, device_name: identity.deviceName || "Navegador aivyn",
    platform: identity.platform || "mobile-browser", expires_at: new Date(Date.now() + 60000).toISOString(),
  };
  showAuthorizedShell(cachedSession);
  selectView(location.hash.slice(1) || "overview");
  startHeartbeat();
  connect({ resume: true, silent: true });
  try {
    const me = await fetchSessionMe(sessionToken);
    if (!me) { await handleSessionInvalid("A sessão expirou ou foi revogada."); return false; }
    await renderSession(me);
  } catch (error) {
    setShellConnection(false, "RETOMANDO CONEXÃO");
    console.warn("A sessão local foi mantida durante a indisponibilidade do gateway", error);
  }
  if (!initialDataLoaded) {
    initialDataLoaded = true;
    await Promise.allSettled([loadAIStatus(), loadSystemOverview()]);
  }
  startSystemPolling();
  return true;
}

function stopHeartbeat() { clearInterval(heartbeatTimer); heartbeatTimer = undefined; }

function startHeartbeat() {
  stopHeartbeat();
  heartbeatTimer = setInterval(async () => {
    if (!sessionToken) return;
    if (socket?.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify({ type: "heartbeat", session_token: sessionToken }));
      return;
    }
    try {
      const me = await fetchSessionMe();
      if (!me) await handleSessionInvalid("A sessão expirou ou foi revogada.");
      else { await renderSession(me); connect({ resume: true, silent: true }); }
    } catch { setShellConnection(false, "RETOMANDO CONEXÃO"); }
  }, 20000);
}

function stopSystemPolling() {
  clearInterval(systemPollTimer);
  systemPollTimer = undefined;
}

function startSystemPolling() {
  stopSystemPolling();
  systemPollTimer = setInterval(() => {
    if (sessionToken) loadSystemOverview();
  }, 5000);
}

function scheduleReconnect() {
  clearTimeout(reconnectTimer);
  clearTimeout(pairingRetryTimer);
  if (sessionInvalidating || (!sessionToken && !pairingInProgress)) return;
  const resume = Boolean(sessionToken);
  const delay = resume ? 2500 : pairingRetryDelay + Math.round(Math.random() * 500);
  if (!resume) {
    setState("busy", "Retomando conexão", "Estamos tentando encontrar seu PC novamente.", 45, "RETOMANDO");
    pairingRetryDelay = Math.min(Math.round(pairingRetryDelay * 1.7), 15000);
  } else {
    setShellConnection(false, "RETOMANDO CONEXÃO");
  }
  reconnectTimer = setTimeout(() => connect({ resume, silent: true }), delay);
}

async function discoverPairingCode() {
  if (connectButton?.classList.contains("is-loading")) return;
  setState("busy", "Procurando seu PC", "Buscando um AIvyn aberto na mesma rede.", 38, "ENCONTRANDO");
  try {
    const response = await apiFetch("/api/pairing/discover", { cache: "no-store" });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok || !payload.available || typeof payload.pairing_code !== "string") {
      throw new Error(payload.message || "nenhum PC disponível");
    }
    const compact = payload.pairing_code.replace(/[^0-9A-Z]/gi, "").toUpperCase().slice(0, 10);
    pairingCode = compact.length > 5 ? `${compact.slice(0, 5)}-${compact.slice(5)}` : compact;
    pairingCodeInput.value = pairingCode;
    setState("live", "PC encontrado", "O código disponível foi preenchido. Toque novamente para aproximar.", 55, "CÓDIGO PREENCHIDO");
    syncPairingAction();
  } catch (error) {
    setState("error", "PC não encontrado", "Abra o AIvyn no computador e tente novamente.", 18, "PC NÃO ENCONTRADO");
    syncPairingAction();
    console.warn("Descoberta local indisponível", error);
  }
}

function connect({ resume = Boolean(sessionToken), silent = false } = {}) {
  if (socket && [WebSocket.OPEN, WebSocket.CONNECTING].includes(socket.readyState)) return;
  if (!resume && pairingCode.length < 10) {
    setState("error", "Código necessário", "Digite o código que aparece no AIvyn do computador.", 20, "CÓDIGO DO PC");
    pairingCodeInput?.focus();
    return;
  }
  clearTimeout(reconnectTimer);
  sessionInvalidating = false;
  if (!resume && !pairingInProgress) {
    pairingInProgress = true;
    pairingPhase = "connecting";
    pairingRetryDelay = 1500;
  }
    if (!silent && !resume) setState("busy", "Aproximando os dispositivos", "Encontrando o PC pela ponte segura.", 35, "ENCONTRANDO");
  const currentSocket = new WebSocket(wsUrl());
  socket = currentSocket;
  currentSocket.onopen = async () => {
    if (socket !== currentSocket) return;
    pairingRetryDelay = 1500;
    currentSocket.send(JSON.stringify(await helloMessage(resume)));
    if (!resume) setState("busy", "PC encontrado", "Seu pedido chegou ao computador.", 55, "PC ENCONTRADO");
    else setShellConnection(true, "SESSÃO PRESERVADA");
  };
  currentSocket.onmessage = async (event) => {
    if (socket !== currentSocket) return;
    const message = JSON.parse(event.data);
    if (message.type === "pairing_challenge") {
      pairingPhase = "awaiting_signature";
      const signature = await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, identity.privateKey, pairingPayload(message));
      if (socket !== currentSocket || currentSocket.readyState !== WebSocket.OPEN) return;
      currentSocket.send(JSON.stringify({ type: "pairing_response", request_id: message.request_id, signature: b64url(signature) }));
      setState("busy", message.known_device ? "Validando sessão" : "Aguardando aprovação", message.known_device ? "A identidade deste dispositivo já foi aprovada anteriormente." : "O pedido apareceu no computador. Aprove a solicitação para continuar.", message.known_device ? 75 : 78, message.known_device ? "DISPOSITIVO RECONHECIDO" : "PENDENTE NO COMPUTADOR");
    } else if (message.type === "pairing_pending") {
      pairingPhase = "pending_approval";
      setState("busy", "Aguardando aprovação", "Confirme o pedido no computador para continuar.", 82, "APROVAÇÃO NO PC");
    } else if (message.type === "session_authorized") {
      pairingInProgress = false;
      pairingPhase = "idle";
      pairingRetryDelay = 1500;
      sessionToken = message.session_token;
      try {
        const me = await fetchSessionMe(sessionToken);
        if (!me) { await handleSessionInvalid("O gateway autorizou a conexão, mas a sessão não pôde ser validada."); return; }
        await saveAuthorizedSession(sessionToken, me);
        const firstAuthorization = !authorizedShellVisible;
        showAuthorizedShell(me);
        startHeartbeat();
        if (firstAuthorization && !initialDataLoaded) {
          initialDataLoaded = true;
          await Promise.allSettled([loadAIStatus(), loadSystemOverview()]);
        }
        startSystemPolling();
      } catch (error) { await handleSessionInvalid(`A sessão foi autorizada, mas o gateway não respondeu: ${error.message}`); }
    } else if (message.type === "heartbeat_ack") {
      setShellConnection(true, "SESSÃO AUTORIZADA");
      if (message.expires_at) await renderSession({ ...sessionInfo, expires_at: message.expires_at });
    } else if (message.type === "pairing_denied") {
      pairingInProgress = false;
      pairingPhase = "idle";
      setState("error", "Conexão recusada", "O computador negou este pedido. Você pode tentar novamente.", 20, "ACESSO NEGADO");
      connectButton.disabled = false;
    } else if (message.type === "session_revoked" || message.code === "session_invalid") {
      await handleSessionInvalid("A sessão deixou de ser válida. Faça um novo pareamento para continuar.");
    } else if (message.type === "error") {
      if (message.code === "session_invalid") { await handleSessionInvalid("A sessão deixou de ser válida. Faça um novo pareamento para continuar."); return; }
      pairingInProgress = false;
      pairingPhase = "idle";
      setState("error", "Não foi possível continuar", "Tente novamente em instantes.", 20, "TENTE NOVAMENTE");
      connectButton.disabled = false;
    }
  };
  currentSocket.onclose = () => {
    if (socket !== currentSocket) return;
    if (sessionToken && !sessionInvalidating) scheduleReconnect();
    else if (!sessionToken && pairingInProgress && !sessionInvalidating) scheduleReconnect();
    else if (!sessionToken && !sessionInvalidating) { setState("error", "PC indisponível", "Abra o AIvyn no computador e tente novamente.", 15, "CONEXÃO INDISPONÍVEL"); connectButton.disabled = false; }
  };
  currentSocket.onerror = () => {
    if (socket !== currentSocket) return;
    rotateApiOrigin();
    if (sessionToken) setShellConnection(false, "RETOMANDO CONEXÃO");
    else if (pairingInProgress) setState("busy", "Retomando conexão", "Estamos tentando encontrar seu PC novamente.", 45, "RETOMANDO");
    else setState("error", "PC indisponível", "Não encontramos seu PC agora. Tente novamente em instantes.", 15, "TENTE NOVAMENTE");
  };
}

async function handleSessionInvalid(message) {
  if (sessionInvalidating) return;
  sessionInvalidating = true;
  clearTimeout(reconnectTimer);
  clearTimeout(pairingRetryTimer);
  stopHeartbeat();
  stopSystemPolling();
  pairingInProgress = false;
  pairingPhase = "idle";
  await clearSessionToken();
  if (socket && socket.readyState < WebSocket.CLOSING) socket.close(1000, "session invalid");
  initialDataLoaded = false;
  overviewHasData = false;
  overviewErrorShown = false;
  showPairingView();
  setState("error", "Sessão encerrada", message, 20, "CONECTE NOVAMENTE");
  connectButton.disabled = false;
}

function setMetric(valueId, meterId, value) {
  const valueElement = $(valueId); const meterElement = $(meterId);
  if (!valueElement || !meterElement) return;
  if (value === null || value === undefined || Number.isNaN(Number(value))) { valueElement.textContent = "—"; meterElement.style.width = "0%"; return; }
  const numericValue = Math.max(0, Math.min(100, Number(value)));
  valueElement.textContent = `${numericValue}%`; meterElement.style.width = `${numericValue}%`;
}

function appIconSlug(slug) { return slug === "windows-terminal" ? "windows" : slug; }

function appsHistoryKey() {
  return `orbit-opened-apps:${identity?.deviceId || "local"}`;
}

function chatHistoryKey() {
  return `orbit-chat-history:${identity?.deviceId || "local"}:v${CHAT_HISTORY_VERSION}`;
}

function readOpenedApps() {
  try {
    const value = JSON.parse(localStorage.getItem(appsHistoryKey()) || "[]");
    return Array.isArray(value) ? value.filter((app) => app && app.process) : [];
  } catch { return []; }
}

function rememberApp(app) {
  if (!app?.process) return;
  const opened = [app, ...readOpenedApps().filter((item) => item.process !== app.process)].slice(0, 24);
  try { localStorage.setItem(appsHistoryKey(), JSON.stringify(opened)); } catch { /* armazenamento local pode estar bloqueado */ }
}

function mergeAppCatalog(catalog, activeApps) {
  const activeByProcess = new Map(activeApps.map((app) => [app.process, app]));
  const catalogByProcess = new Map((Array.isArray(catalog) ? catalog : []).filter((app) => app?.process).map((app) => [app.process, app]));
  readOpenedApps().forEach((app) => {
    if (!catalogByProcess.has(app.process)) catalogByProcess.set(app.process, app);
  });
  activeApps.forEach((app) => catalogByProcess.set(app.process, { ...catalogByProcess.get(app.process), ...app }));
  return [...catalogByProcess.values()].map((app) => ({
    ...app,
    active: Boolean(activeByProcess.get(app.process) || app.active),
  }));
}

function renderApps(target, apps, emptyText = "Nenhum app disponível.") {
  if (!target) return;
  target.replaceChildren();
  if (!apps.length) { const empty = document.createElement("div"); empty.className = "data-placeholder"; empty.textContent = emptyText; target.append(empty); return; }
  apps.forEach((app) => {
    const active = Boolean(app.active);
    const card = document.createElement("article"); card.className = `app-card${active ? " is-active" : " is-inactive"}`; card.dataset.process = app.process || "";
    const focus = document.createElement("button"); focus.type = "button"; focus.className = "app-focus"; focus.title = active ? `Colocar ${app.name} em foco` : `Abrir ${app.name}`; focus.setAttribute("aria-label", active ? `Colocar ${app.name} em foco` : `Abrir ${app.name}`);
    const img = document.createElement("img"); img.src = app.icon_data_uri || `/assets/icons/${appIconSlug(app.icon)}.svg`; img.alt = ""; img.loading = "lazy";
    img.onerror = () => { const fallback = document.createElement("span"); fallback.className = "app-fallback"; fallback.textContent = app.name.slice(0, 1).toUpperCase(); img.replaceWith(fallback); };
    const name = document.createElement("strong"); name.textContent = app.name;
    const process = document.createElement("small"); process.textContent = active ? "ATIVO" : "ABRIR";
    focus.append(img, name, process);
    focus.addEventListener("click", async () => { rememberApp(app); if (await runDesktopAction(active ? "focus_app" : "open_app", app.process, focus)) await loadSystemOverview(); });
    const controls = document.createElement("div"); controls.className = "app-window-controls"; controls.setAttribute("aria-label", `Controles de ${app.name}`);
    const minimize = document.createElement("button"); minimize.type = "button"; minimize.className = "app-window-control app-minimize"; minimize.textContent = "−"; minimize.title = active ? `Minimizar ${app.name}` : `${app.name} não está com uma janela aberta`; minimize.setAttribute("aria-label", minimize.title); minimize.disabled = !active;
    const close = document.createElement("button"); close.type = "button"; close.className = "app-window-control app-close"; close.textContent = "×"; close.title = active ? `Fechar ${app.name}` : `${app.name} não está com uma janela aberta`; close.setAttribute("aria-label", close.title); close.disabled = !active;
    minimize.addEventListener("click", async (event) => { event.stopPropagation(); if (await runDesktopAction("minimize_app", app.process, minimize)) await loadSystemOverview(); });
    close.addEventListener("click", async (event) => { event.stopPropagation(); if (await runDesktopAction("close_app", app.process, close)) await loadSystemOverview(); });
    controls.append(minimize, close); card.append(focus, controls); target.append(card);
  });
}

function renderSpotify(data) {
  const spotify = data && typeof data === "object" ? data : {};
  const hasTrackPlaying = Boolean(spotify.is_playing && typeof spotify.track === "string" && spotify.track.trim());
  if (spotifyCard) spotifyCard.hidden = !hasTrackPlaying;
  if (!hasTrackPlaying) return;
  const hasCover = typeof spotify.cover_data_uri === "string" && spotify.cover_data_uri.startsWith("data:image/");
  if (spotifyCover) {
    spotifyCover.src = hasCover ? spotify.cover_data_uri : "/assets/icons/spotify.svg";
    spotifyCover.alt = hasCover ? `Capa de ${spotify.track || "faixa atual"}` : "";
  }
  if (spotifyTrack) spotifyTrack.textContent = spotify.track;
  if (spotifyArtist) spotifyArtist.textContent = spotify.artist || "Artista não identificado";
  const position = Number(spotify.position_ms); const duration = Number(spotify.duration_ms);
  if (spotifyProgressBar) spotifyProgressBar.style.width = duration > 0 ? `${Math.max(0, Math.min(100, position / duration * 100))}%` : "0%";
  if (spotifyPlayButton) spotifyPlayButton.setAttribute("aria-label", spotify.is_playing ? "Pausar" : "Reproduzir");
}

async function loadSystemOverview({ force = false } = {}) {
  if (!sessionToken) return;
  if (systemOverviewInFlight) return systemOverviewInFlight;
  systemOverviewInFlight = (async () => {
  try {
    const response = await apiFetch("/api/system/overview", { headers: { Authorization: `Bearer ${sessionToken}` }, cache: "no-store" });
    if (response.status === 401) { await handleSessionInvalid("A sessão deixou de ser válida. Faça um novo pareamento para continuar."); return; }
    if (!response.ok) throw new Error("o agente não retornou a leitura do sistema");
    const data = await response.json();
    dashboardPcName.textContent = data.host || "Windows PC";
    $("#systemHostName").textContent = data.host || "—"; $("#systemOsName").textContent = data.os || "Windows";
    $("#systemCpuName").textContent = data.cpu?.name || "CPU"; $("#systemRamName").textContent = data.memory?.total_gb ? `${data.memory.total_gb} GB total` : "Memória física";
    $("#systemGpuName").textContent = data.gpu?.name || "Não detectada"; $("#systemGpuDetail").textContent = data.gpu?.name || "Não detectada";
    $("#systemGpuDetailStatus").textContent = data.gpu?.used_percent == null ? "Uso não exposto pelo agente" : "Uso atual";
    $("#systemDiskValue").textContent = data.disk?.free_gb ? `${data.disk.free_gb} GB livres` : "—"; $("#systemDiskName").textContent = data.disk?.drive ? `${data.disk.drive} / ${data.disk.total_gb} GB` : "—";
    setMetric("#systemCpuValue", "#systemCpuMeter", data.cpu?.used_percent); setMetric("#systemRamValue", "#systemRamMeter", data.memory?.used_percent); setMetric("#systemGpuValue", "#systemGpuMeter", data.gpu?.used_percent);
    if (overviewLastCheck) overviewLastCheck.textContent = "agora";
    const apps = Array.isArray(data.apps) ? data.apps : [];
    apps.forEach((app) => rememberApp(app));
    const appCatalog = mergeAppCatalog(data.app_catalog, apps);
    if (activeAppsSection) activeAppsSection.hidden = apps.length === 0;
    renderApps(appsGrid, apps.slice(0, 8)); renderApps(appsGridAll, appCatalog, "Nenhum app disponível neste computador."); renderSpotify(data.spotify);
    overviewHasData = true;
    overviewErrorShown = false;
  } catch (error) {
    if (!overviewHasData) { if (activeAppsSection) activeAppsSection.hidden = true; renderApps(appsGridAll, mergeAppCatalog([], []), "Nenhum app disponível neste computador."); }
    if (!overviewErrorShown) { showToast(overviewHasData ? "Leituras temporariamente indisponíveis; mantendo a última leitura." : "Não foi possível carregar as leituras agora."); overviewErrorShown = true; }
    console.warn("Leitura do sistema indisponível", error);
  }
  })();
  try { return await systemOverviewInFlight; } finally { systemOverviewInFlight = undefined; }
}

function showToast(message) {
  if (!toast) return; toast.textContent = message; toast.classList.add("visible"); clearTimeout(showToast.timer); showToast.timer = setTimeout(() => toast.classList.remove("visible"), 3400);
}

function updateChatControls() {
  if (!chatInput || !chatSubmit) return;
  chatInput.disabled = !sessionToken;
  chatSubmit.disabled = !sessionToken || !chatInput.value.trim();
}

async function loadAIStatus() {
  if (!sessionToken) return;
  aiStatusText.textContent = "VERIFICANDO"; if (chatAiStatusText) chatAiStatusText.textContent = "Verificando conexão";
  try {
    const response = await apiFetch("/api/ai/status", { headers: { Authorization: `Bearer ${sessionToken}` }, cache: "no-store" });
    if (response.status === 401) { await handleSessionInvalid("A sessão deixou de ser válida. Faça um novo pareamento para continuar."); return; }
    if (!response.ok) throw new Error("status indisponível");
    const status = await response.json(); aiAvailable = Boolean(status.available || status.selected);
    const selectedProvider = status.selected; const selectedLabel = selectedProvider ? "Pronta" : "Aguardando";
    activeProviderLabel = "AIvyn";
    const memoryEntries = Number(status.memory?.entries || 0); aiStatusDot.classList.toggle("live", aiAvailable); aiSummaryValue.textContent = selectedLabel;
    aiSummaryNote.textContent = aiAvailable ? "Pronta para ajudar quando você chamar." : "Ela volta quando o PC estiver disponível.";
    aiStatusText.textContent = aiAvailable ? "PRONTA" : "AGUARDANDO"; if (chatAiStatusText) chatAiStatusText.textContent = aiAvailable ? "AIvyn pronta" : "AIvyn aguardando";
    aiModelName.textContent = activeProviderLabel.toUpperCase(); updateChatControls();
  } catch (error) {
    aiAvailable = false; activeProviderLabel = "AIvyn"; aiStatusDot.classList.remove("live"); aiSummaryValue.textContent = "Aguardando"; aiSummaryNote.textContent = "Ela volta quando o PC estiver disponível."; aiStatusText.textContent = "AGUARDANDO";
    if (chatAiStatusText) chatAiStatusText.textContent = "AIvyn aguardando"; aiModelName.textContent = "AIVYN"; updateChatControls(); console.warn("Status da IA indisponível", error);
  }
}

function persistChatHistory() {
  try {
    localStorage.setItem(chatHistoryKey(), JSON.stringify(chatHistory.slice(-CHAT_HISTORY_MAX)));
  } catch { /* armazenamento local pode estar bloqueado */ }
}

function restoreChatHistory() {
  chatHistory.splice(0, chatHistory.length);
  try {
    const stored = JSON.parse(localStorage.getItem(chatHistoryKey()) || "[]");
    if (Array.isArray(stored)) {
      stored.filter((message) => message && ["user", "assistant"].includes(message.role) && typeof message.content === "string" && message.content.trim()).slice(-CHAT_HISTORY_MAX).forEach((message) => chatHistory.push({ role: message.role, content: message.content }));
    }
  } catch { /* histórico corrompido não impede a sessão */ }
  renderChatHistory();
}

function renderChatHistory() {
  if (!chatMessages) return;
  chatMessages.replaceChildren();
  if (!chatHistory.length) {
    chatEmpty = document.createElement("div");
    chatEmpty.className = "chat-empty";
    chatEmpty.id = "chatEmpty";
    chatEmpty.innerHTML = "O que você quer fazer?<br /><span>Fale com o AIvyn como falaria com alguém ao seu lado.</span>";
    chatMessages.append(chatEmpty);
    return;
  }
  chatEmpty = null;
  chatHistory.forEach((message) => appendChatMessage(message.role, message.content, { scroll: false }));
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function appendInlineMarkdown(parent, text) {
  const pattern = /(\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)|`([^`]+)`|\*\*([^*]+)\*\*|__([^_]+)__|\*([^*]+)\*|_([^_]+)_)/g;
  let cursor = 0; let match;
  while ((match = pattern.exec(text))) {
    if (match.index > cursor) parent.append(document.createTextNode(text.slice(cursor, match.index)));
    if (match[1] && match[3]) { const link = document.createElement("a"); link.href = match[3]; link.target = "_blank"; link.rel = "noreferrer noopener"; link.textContent = match[2]; parent.append(link); }
    else if (match[4]) { const code = document.createElement("code"); code.textContent = match[4]; parent.append(code); }
    else { const emphasis = document.createElement(match[5] || match[6] ? "strong" : "em"); emphasis.textContent = match[5] || match[6] || match[7] || match[8]; parent.append(emphasis); }
    cursor = pattern.lastIndex;
  }
  if (cursor < text.length) parent.append(document.createTextNode(text.slice(cursor)));
}

function renderMarkdown(parent, source) {
  const lines = String(source || "").replaceAll("\r\n", "\n").split("\n"); let list = null; let codeBlock = null;
  const closeList = () => { if (list) { parent.append(list); list = null; } };
  lines.forEach((line) => {
    if (line.trim().startsWith("```")) { closeList(); if (!codeBlock) { codeBlock = document.createElement("pre"); const code = document.createElement("code"); codeBlock.append(code); parent.append(codeBlock); } else codeBlock = null; return; }
    if (codeBlock) { codeBlock.querySelector("code").append(document.createTextNode(`${line}\n`)); return; }
    if (!line.trim()) { closeList(); return; }
    const heading = line.match(/^(#{1,3})\s+(.+)$/); if (heading) { closeList(); const element = document.createElement(`h${heading[1].length + 1}`); appendInlineMarkdown(element, heading[2]); parent.append(element); return; }
    const quote = line.match(/^>\s?(.*)$/); if (quote) { closeList(); const element = document.createElement("blockquote"); appendInlineMarkdown(element, quote[1]); parent.append(element); return; }
    const bullet = line.match(/^\s*[-*]\s+(.+)$/); const numbered = line.match(/^\s*\d+\.\s+(.+)$/);
    if (bullet || numbered) { if (!list || list.tagName.toLowerCase() !== (bullet ? "ul" : "ol")) { closeList(); list = document.createElement(bullet ? "ul" : "ol"); } const item = document.createElement("li"); appendInlineMarkdown(item, (bullet || numbered)[1]); list.append(item); return; }
    closeList(); const paragraph = document.createElement("p"); appendInlineMarkdown(paragraph, line); parent.append(paragraph);
  });
  closeList();
}

function appendChatMessage(role, content, { scroll = true } = {}) {
  if (chatEmpty) { chatEmpty.remove(); chatEmpty = null; }
  const element = document.createElement("article"); element.className = `chat-message ${role}`;
  const body = document.createElement("div"); body.className = "chat-message-body";
  if (role === "assistant") renderMarkdown(body, content); else body.textContent = content;
  if (role === "assistant") {
    const label = document.createElement("div"); label.className = "chat-message-label"; label.textContent = activeProviderLabel;
    element.append(label);
  }
  element.append(body); chatMessages.append(element); if (scroll) chatMessages.scrollTop = chatMessages.scrollHeight;
}

async function runDesktopAction(action, process = null, sourceButton = null) {
  if (!sessionToken) return false;
  const button = sourceButton || document.querySelector(`[data-action="${action}"]`) || document.querySelector(`[data-action="${action.replaceAll("_", "-")}"]`); if (button) button.disabled = true;
  try {
    button?.classList.add("is-loading");
    const response = await apiFetch("/api/desktop/action", { method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${sessionToken}` }, body: JSON.stringify({ type: "desktop_action", request_id: crypto.randomUUID(), action, process }) });
    const payload = await response.json().catch(() => ({}));
    if (response.status === 401) { await handleSessionInvalid("A sessão deixou de ser válida. Faça um novo pareamento para continuar."); return false; }
    if (!response.ok) throw new Error(responseMessage(payload, "o agente não confirmou a ação"));
    showToast(payload.message || "Ação executada no Windows.");
    return true;
  } catch (error) { showToast(`Ação não executada: ${error.message}`); return false; }
  finally { if (button) { button.disabled = false; button.classList.remove("is-loading"); } }
}

async function sendChatMessage(event) {
  event.preventDefault(); const content = chatInput.value.trim(); if (!content || !sessionToken) return;
  chatInput.value = ""; chatInput.style.height = ""; updateChatControls(); chatInput.disabled = true; chatSubmit.disabled = true; chatHistory.push({ role: "user", content }); persistChatHistory(); appendChatMessage("user", content);
  try {
    const response = await apiFetch("/api/ai/chat", { method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${sessionToken}` }, body: JSON.stringify({ messages: chatHistory.slice(-20), max_tokens: 512 }) });
    const payload = await response.json().catch(() => ({})); if (response.status === 401) { await handleSessionInvalid("A sessão deixou de ser válida. Faça um novo pareamento para continuar."); return; }
  if (!response.ok) throw new Error(responseMessage(payload, "o runtime recusou a mensagem"));
    const answer = payload.content || "O runtime não retornou texto."; chatHistory.push({ role: "assistant", content: answer }); persistChatHistory();
    activeProviderLabel = "AIvyn"; appendChatMessage("assistant", answer);
  } catch (error) { appendChatMessage("assistant", `Não foi possível consultar ${activeProviderLabel}: ${error.message}`); }
  finally { updateChatControls(); chatInput.focus(); }
}

async function forgetDevice() {
  sessionInvalidating = true; clearTimeout(reconnectTimer); stopHeartbeat(); stopSystemPolling();
  if (sessionToken) { try { await apiFetch("/api/session/revoke", { method: "POST", headers: { Authorization: `Bearer ${sessionToken}` } }); } catch (error) { console.warn("Não foi possível revogar a sessão antes do reset local", error); } }
  if (socket && socket.readyState < WebSocket.CLOSING) socket.close(1000, "device forgotten");
  await deleteIdentity();
  identity = await ensureIdentity();
  identity.deviceName = `${navigator.platform || "Navegador"} / aivyn`;
  identity.platform = "mobile-browser";
  await writeIdentity(identity);
  sessionToken = undefined; sessionInfo = undefined; sessionInvalidating = false; initialDataLoaded = false; overviewHasData = false; overviewErrorShown = false;
  showPairingView();
  setState("live", "Pronto para conectar", "Digite o código mostrado no computador ou encontre-o pela mesma rede.", 25, "PRONTO");
  pairingCode = "";
  if (pairingCodeInput) pairingCodeInput.value = "";
  syncPairingAction();
}

function selectView(viewName) {
  const validView = ["overview", "ai", "apps", "system", "settings"].includes(viewName) ? viewName : "overview";
  document.body.classList.toggle("immersive-view", validView === "ai" || validView === "apps");
  $$(".workspace-view").forEach((view) => view.classList.toggle("active", view.dataset.view === validView)); $$(`[data-view-target]`).forEach((item) => item.classList.toggle("active", item.dataset.viewTarget === validView));
  if (location.hash !== `#${validView}`) history.replaceState(null, "", `#${validView}`); $("#workspace")?.focus({ preventScroll: true });
}

function bindNavigation() { $$(`[data-view-target]`).forEach((item) => item.addEventListener("click", () => selectView(item.dataset.viewTarget))); window.addEventListener("hashchange", () => selectView(location.hash.slice(1) || "overview")); }

resetButton?.addEventListener("click", forgetDevice); $("#settingsResetButton")?.addEventListener("click", forgetDevice); connectButton.addEventListener("click", () => pairingCode.length === 10 ? connect({ resume: false }) : discoverPairingCode()); chatForm.addEventListener("submit", sendChatMessage);
pairingCodeInput?.addEventListener("input", () => {
  const compact = pairingCodeInput.value.toUpperCase().replace(/[^0-9A-Z]/g, "");
  pairingCode = compact.length > 5 ? `${compact.slice(0, 5)}-${compact.slice(5, 10)}` : compact;
  pairingCodeInput.value = pairingCode;
  syncPairingAction();
});
$$(`[data-action]`).forEach((button) => {
  if (button.dataset.action === "refresh") button.addEventListener("click", async () => { await loadSystemOverview(); showToast("Leituras do Windows atualizadas."); });
  const actionMap = { "suspend-display": "suspend_display", "lock-pc": "lock_pc", "restart-pc": "restart_pc", "shutdown-pc": "shutdown_pc", "media-previous": "media_previous", "media-play-pause": "media_play_pause", "media-next": "media_next", "open-spotify": "open_spotify", "open-spotify-library": "open_spotify_library" };
  if (actionMap[button.dataset.action]) button.addEventListener("click", () => {
    const action = actionMap[button.dataset.action];
    if (action === "restart_pc" && !window.confirm("Reiniciar o PC agora?")) return;
    if (action === "shutdown_pc" && !window.confirm("Desligar o PC agora?")) return;
    runDesktopAction(action, null, button);
  });
});
$$(`[data-action="memory"]`).forEach((button) => button.addEventListener("click", async () => {
  if (!sessionToken) return; const response = await apiFetch("/api/memory/status", { headers: { Authorization: `Bearer ${sessionToken}` }, cache: "no-store" }); if (response.status === 401) return handleSessionInvalid("A sessão deixou de ser válida. Faça um novo pareamento para continuar."); const status = await response.json(); showToast(`${status.entries} registros locais / ${status.vector_dimensions} dimensões`);
}));
chatInput.addEventListener("input", () => { chatInput.style.height = "auto"; chatInput.style.height = `${Math.min(chatInput.scrollHeight, 140)}px`; updateChatControls(); });

(async () => {
  try {
    identity = await ensureIdentity(); let identityChanged = false;
    if (!identity.deviceName) { identity.deviceName = `${navigator.platform || "Navegador"} / aivyn`; identityChanged = true; }
    if (!identity.platform) { identity.platform = "mobile-browser"; identityChanged = true; }
    if (identityChanged) await writeIdentity(identity); bindNavigation(); restoreChatHistory();
    if (await restoreStoredSession()) { if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {}); return; }
    showPairingView(); setState("live", "Digite o código do PC", "Ele aparece no AIvyn aberto no computador — ou encontre-o pela mesma rede.", 25, "PRONTO PARA APROXIMAR"); syncPairingAction();
    if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
  } catch (error) { document.body.classList.remove("booting"); showPairingView(); setState("error", "Não foi possível abrir", "Atualize a página e tente novamente.", 0, "TENTE NOVAMENTE"); console.error(error); }
})();
