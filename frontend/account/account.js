const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];
const configuredOrigins = Array.isArray(window.AIVYN_CONFIG?.apiOrigins) ? window.AIVYN_CONFIG.apiOrigins : [window.AIVYN_CONFIG?.apiOrigin || window.location.origin];
const localOrigins = /^(localhost|127\.0\.0\.1)$/.test(window.location.hostname) ? ["http://127.0.0.1:8765"] : [];
const apiOrigins = [...new Set([...localOrigins, ...configuredOrigins].map((origin) => String(origin || "").replace(/\/$/, "")).filter(Boolean))];
const apiUrl = (origin, path) => `${origin}${path}`;
const form = $("#account-form");
const status = $("#form-status");
const reservedUsernames = new Set(["admin", "administrator", "aivyn", "account", "accounts", "api", "app", "abuse", "billing", "contact", "download", "help", "helper", "hello", "login", "mail", "noreply", "no-reply", "platform", "platforms", "postmaster", "recovery", "root", "security", "status", "support", "team", "www"]);
let currentStep = 1;
let usernameTimer = 0;
let usernameRequestId = 0;

function setStatus(message, error = false) { status.textContent = message; status.classList.toggle("is-error", error); }
function showStep(step) {
  currentStep = Math.min(4, Math.max(1, step));
  $$(".form-step").forEach((item) => item.classList.toggle("is-active", Number(item.dataset.step) === currentStep));
  $("#step-count").textContent = `${currentStep} / 4`;
  $("#step-meter-fill").style.width = `${currentStep * 25}%`;
  setStatus("");
  document.querySelector(".form-step.is-active input, .form-step.is-active select")?.focus();
}
function errorFor(id, message) { const target = document.querySelector(`[data-error-for="${id}"]`); if (target) target.textContent = message || ""; }
function normalizeLocal(value) { return String(value || "").trim().toLowerCase(); }
function usernameMessage(value) { if (!value) return ""; if (reservedUsernames.has(value)) return "Esse nome está reservado para a AIvyn."; if (!/^[a-z0-9](?:[a-z0-9._-]{1,62}[a-z0-9])?$/.test(value)) return "Use letras, números, ponto, hífen ou sublinhado."; return ""; }
function responseMessage(payload, fallback, status) {
  const message = payload?.error?.message || payload?.detail || payload?.message;
  if (!message || status === 404 || message === "Not Found") return fallback;
  return message;
}

async function fetchApi(path, options = {}) {
  let lastError = null;
  for (let index = 0; index < apiOrigins.length; index += 1) {
    const origin = apiOrigins[index];
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 3000);
    try {
      const response = await fetch(apiUrl(origin, path), { ...options, signal: controller.signal });
      if ((response.status === 404 || response.status === 405 || response.status >= 500) && index < apiOrigins.length - 1) continue;
      return response;
    } catch (error) {
      lastError = error;
    } finally {
      window.clearTimeout(timeout);
    }
  }
  throw lastError || new TypeError("API unavailable");
}

async function checkUsername(value) {
  const requestId = ++usernameRequestId;
  const local = normalizeLocal(value); const localMessage = usernameMessage(local); const indicator = $("#username-status");
  if (!local) { indicator.textContent = ""; indicator.className = "username-status"; return null; }
  if (localMessage) { indicator.textContent = localMessage; indicator.className = "username-status is-taken"; return false; }
  indicator.textContent = "Conferindo disponibilidade…"; indicator.className = "username-status";
  try {
    const response = await fetchApi(`/api/auth/username-availability?username=${encodeURIComponent(local)}`, { cache: "no-store" });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error("availability check failed");
    if (requestId !== usernameRequestId || normalizeLocal($("#email-local").value) !== local) return null;
    indicator.textContent = payload.available ? "Disponível" : "Esse nome já está em uso.";
    indicator.className = `username-status ${payload.available ? "is-available" : "is-taken"}`;
    return Boolean(payload.available);
  } catch {
    if (requestId !== usernameRequestId || normalizeLocal($("#email-local").value) !== local) return null;
    indicator.textContent = "Será conferido ao criar a conta."; indicator.className = "username-status"; return null;
  }
}

function validateStep(step) {
  if (step === 1) {
    const firstName = $("#first-name").value.trim();
    if (firstName.length < 2) { errorFor("profile-name", "Informe seu nome para continuar."); $("#first-name").focus(); return false; }
    errorFor("profile-name", ""); return true;
  }
  if (step === 2) {
    const birthDate = $("#birth-date").value;
    const gender = $("#gender").value;
    if (!birthDate) { errorFor("profile-details", "A data de nascimento é obrigatória."); $("#birth-date").focus(); return false; }
    if (new Date(`${birthDate}T00:00:00`) > new Date()) { errorFor("profile-details", "A data de nascimento não pode estar no futuro."); $("#birth-date").focus(); return false; }
    if (!gender) { errorFor("profile-details", "Escolha uma opção de gênero."); $("#gender").focus(); return false; }
    errorFor("profile-details", ""); return true;
  }
  if (step === 3) {
    const local = normalizeLocal($("#email-local").value); const message = usernameMessage(local);
    if (message || !local) { errorFor("email-local", message || "Escolha um nome de usuário."); $("#email-local").focus(); return false; }
    errorFor("email-local", ""); return true;
  }
  if (step === 4) {
    const password = $("#password").value; const confirmation = $("#password-confirm").value;
    if (password.length < 12 || /\s/.test(password)) { errorFor("password", "Use pelo menos 12 caracteres, sem espaços."); $("#password").focus(); return false; }
    if (password !== confirmation) { errorFor("password", "As senhas ainda não coincidem."); $("#password-confirm").focus(); return false; }
    errorFor("password", ""); return true;
  }
  return false;
}

function updateStrength() { const value = $("#password").value; const score = [value.length >= 12, /[a-z]/.test(value), /[A-Z]/.test(value), /\d/.test(value), /[^A-Za-z0-9]/.test(value)].filter(Boolean).length; $("#password-strength").textContent = !value ? "Digite uma senha" : score >= 4 ? "Senha forte" : score >= 3 ? "Senha boa" : "Senha fraca"; $("#password-strength-bar").style.width = `${Math.min(score * 20, 100)}%`; }

async function nextStep(button) {
  if (button.disabled) return;
  const step = currentStep; if (!validateStep(step)) return;
  button.disabled = true; button.classList.add("is-loading");
  if (step === 3) { const available = await checkUsername($("#email-local").value); if (available === false) { errorFor("email-local", "Escolha outro nome de usuário."); button.disabled = false; button.classList.remove("is-loading"); return; } }
  button.disabled = false; button.classList.remove("is-loading");
  showStep(Number(button.dataset.next));
}

async function submitAccount(event) {
  event.preventDefault(); if (!validateStep(4)) return;
  const button = $("#submit-button"); button.disabled = true; button.classList.add("is-loading"); button.setAttribute("aria-busy", "true"); button.dataset.label = button.textContent; button.textContent = "Criando"; setStatus("Preparando sua conta…");
  const firstName = $("#first-name").value.trim(); const lastName = $("#last-name").value.trim(); const local = normalizeLocal($("#email-local").value); const displayName = [firstName, lastName].filter(Boolean).join(" ");
  const payload = { email: `${local}@itsaivyn.com`, password: $("#password").value, display_name: displayName, first_name: firstName, last_name: lastName || null, birth_date: $("#birth-date").value, gender: $("#gender").value, locale: "pt-BR", memory_preference: "ask" };
  try {
    const response = await fetchApi("/api/auth/signup", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    const data = await response.json().catch(() => ({})); if (!response.ok) throw new Error(responseMessage(data, "O cadastro está temporariamente indisponível. Tente novamente em instantes.", response.status));
    localStorage.setItem("aivyn.accountSession", data.session_token); let saved = []; try { saved = JSON.parse(localStorage.getItem("aivyn.savedAccounts") || "[]"); } catch { saved = []; }
    saved = saved.filter((item) => item.email !== data.account.email); saved.unshift({ email: data.account.email, display_name: data.account.display_name, profile: data.account.profile }); localStorage.setItem("aivyn.savedAccounts", JSON.stringify(saved.slice(0, 6)));
    setStatus("Conta criada. Abrindo o app…"); const nextUrl = typeof window.aivynSurfaceUrl === "function" ? window.aivynSurfaceUrl("app", "/app/?created=1") : "/app/?created=1"; window.location.assign(nextUrl);
  } catch (error) { setStatus(error instanceof TypeError || error?.name === "AbortError" ? "Não foi possível conectar agora. Tente novamente em instantes." : error.message, true); button.disabled = false; button.classList.remove("is-loading"); button.removeAttribute("aria-busy"); button.textContent = button.dataset.label || "Criar conta"; }
}

$$(`[data-next]`).forEach((button) => button.addEventListener("click", () => { nextStep(button); }));
$$(`[data-back]`).forEach((button) => button.addEventListener("click", () => showStep(Number(button.dataset.back))));
$("#password")?.addEventListener("input", updateStrength);
$("#email-local")?.addEventListener("input", () => { window.clearTimeout(usernameTimer); usernameTimer = window.setTimeout(() => checkUsername($("#email-local").value), 320); });
form?.addEventListener("submit", submitAccount);
showStep(1);
