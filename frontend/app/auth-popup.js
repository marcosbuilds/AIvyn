(() => {
  const params = new URLSearchParams(window.location.search);
  const flowState = params.get("state") || "";
  const result = params.get("result") || "";
  const reason = params.get("reason") || "";
  const validState = /^[A-Za-z0-9_-]{32,96}$/.test(flowState);
  const validResult = result === "complete" || result === "error";
  const validReason = ["account_conflict", "account_unavailable", "unavailable", "sign_in_failed"].includes(reason);
  const payload = {
    type: "aivyn:itsaivyn:complete",
    state: flowState,
    result: result === "complete" ? "complete" : "error",
    reason: validReason ? reason : "sign_in_failed",
  };
  const link = document.querySelector("#popup-return-link");
  if (window.opener && validState && validResult) {
    window.opener.postMessage(payload, window.location.origin);
    window.setTimeout(() => window.close(), 120);
    return;
  }
  document.querySelector("#popup-complete p").textContent = "A janela principal não está mais disponível.";
  link.hidden = false;
})();
