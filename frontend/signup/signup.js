const $ = (selector) => document.querySelector(selector);
const config = window.AIVYN_CONFIG || {};
const apiOrigins = Array.isArray(config.apiOrigins) ? config.apiOrigins : [config.apiOrigin || window.location.origin];
const apiBase = String(apiOrigins[0] || window.location.origin).replace(/\/$/, "");
const siteKey = String(config.turnstileSiteKey || "").trim();
const localDevelopment = config.localDevelopment === true && ["localhost", "127.0.0.1"].includes(window.location.hostname);
const form = $("#signup-form");
const submit = $("#signup-submit");
const status = $("#signup-status");
const turnstileStatus = $("#signup-turnstile-status");
let captchaToken = "";
let widgetId = null;

function setStatus(message) {
  status.textContent = message;
  status.hidden = !message;
}

function showProductionHandoff() {
  document.title = "Continuar com itsaivyn · AIvyn";
  $("#signup-title").textContent = "Continue com itsaivyn.";
  $(".signup-lead").textContent = "A identidade, o cadastro e a recuperação de acesso ficam no serviço itsaivyn.";
  form.hidden = true;
  submit.disabled = true;
  const entry = document.querySelector(".signup-back");
  if (entry) {
    entry.textContent = "Continuar com itsaivyn";
    entry.href = config.surfaceOrigins?.account || "/account/";
  }
  setStatus("A criação de conta acontece no serviço itsaivyn.");
}

function enableSubmit() {
  const termsAccepted = $("#signup-terms").checked;
  submit.disabled = !termsAccepted || !captchaToken;
}

function initializeTurnstile() {
  if (localDevelopment) {
    captchaToken = "local-development-only";
    turnstileStatus.textContent = "Verificação desativada neste ambiente local.";
    enableSubmit();
    return;
  }
  if (!siteKey) {
    turnstileStatus.textContent = "A verificação não está disponível agora. Tente novamente mais tarde.";
    return;
  }
  const script = document.createElement("script");
  script.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
  script.async = true;
  script.defer = true;
  script.onload = () => {
    if (!window.turnstile?.render || widgetId !== null) return;
    $("#signup-turnstile").hidden = false;
    widgetId = window.turnstile.render("#signup-turnstile", {
      sitekey: siteKey,
      size: "compact",
      callback: (token) => {
        captchaToken = token;
        turnstileStatus.textContent = "Verificação concluída.";
        enableSubmit();
      },
      "expired-callback": () => {
        captchaToken = "";
        turnstileStatus.textContent = "A verificação expirou. Conclua novamente.";
        enableSubmit();
      },
      "error-callback": () => {
        captchaToken = "";
        turnstileStatus.textContent = "Não foi possível concluir a verificação.";
        enableSubmit();
      },
    });
    turnstileStatus.textContent = "Conclua a verificação para continuar.";
  };
  script.onerror = () => { turnstileStatus.textContent = "Não foi possível carregar a verificação."; };
  document.head.append(script);
}

if (!localDevelopment) {
  showProductionHandoff();
} else {
$("#signup-terms").addEventListener("change", enableSubmit);
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  setStatus("");
  if (!form.reportValidity()) return;
  if (!captchaToken) {
    setStatus("Conclua a verificação antes de criar sua conta.");
    return;
  }
  submit.disabled = true;
  submit.textContent = "Criando sua conta…";
  const displayName = $("#signup-name").value.trim();
  const names = displayName.split(/\s+/);
  try {
    const response = await fetch(`${apiBase}/api/auth/signup`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      cache: "no-store",
      body: JSON.stringify({
        email: $("#signup-email").value.trim().toLowerCase(),
        password: $("#signup-password").value,
        display_name: displayName,
        first_name: names[0],
        last_name: names.slice(1).join(" "),
        locale: "pt-BR",
        memory_preference: "ask",
        terms_accepted: $("#signup-terms").checked,
        captcha_token: captchaToken,
      }),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok || !payload.account) {
      const detail = payload?.error?.message || payload?.detail || "Não foi possível criar sua conta agora.";
      throw new Error(detail);
    }
    window.location.assign("/app/");
  } catch (error) {
    setStatus(error?.message || "Não foi possível criar sua conta. Tente novamente.");
    captchaToken = "";
    if (widgetId !== null && window.turnstile?.reset) window.turnstile.reset(widgetId);
    if (!localDevelopment) turnstileStatus.textContent = "Conclua a verificação para tentar novamente.";
    enableSubmit();
  } finally {
    submit.textContent = "Criar conta AIvyn";
  }
});

initializeTurnstile();
}
