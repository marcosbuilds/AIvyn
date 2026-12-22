(() => {
  "use strict";

  const icons = {
    chat: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.5a8.4 8.4 0 1 0-4.5-1.3L4 20l.8-3.3A8.4 8.4 0 0 0 12 20.5Z"/><path d="M8.5 12h7M12 8.5v7"/></svg>',
    share: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15V3.5M7.5 8 12 3.5 16.5 8"/><path d="M5 13v6.5h14V13"/></svg>',
    summary: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4.5h10a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2v-11a2 2 0 0 1 2-2Z"/><path d="M8.5 9h7M8.5 12.5h7M8.5 16h4"/></svg>',
    browser: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="4" width="17" height="16" rx="3"/><path d="M3.8 8.5h16.4M8.2 4.3v4M15.8 4.3v4"/><path d="M8 13h8M8 16h5"/></svg>',
    plus: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>',
    flash: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m13.2 2.5-8 10.3h6l-.4 8.7 8-10.3h-6l.4-8.7Z"/></svg>',
    reset: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 11a8 8 0 1 0 1.2 4.2"/><path d="M20 4v7h-7"/></svg>',
    chevron: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 5 7 7-7 7"/></svg>',
    attach: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m8 12.5 6.9-6.9a3.2 3.2 0 0 1 4.5 4.5l-8.8 8.8a5 5 0 0 1-7.1-7.1l8.1-8.1"/></svg>',
    target: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4.5"/><path d="M12 12 19 5"/></svg>',
    approval: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 4.5 4.5L19 7"/><path d="M12 3.5a8.5 8.5 0 1 0 8.5 8.5"/></svg>',
    history: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7.5h16M4 12h16M4 16.5h11"/><path d="M2.5 7.5h.01M2.5 12h.01M2.5 16.5h.01"/></svg>'
  };
  const preferenceKey = "aivyn.windows.workspace-preferences.v1";
  const reasoningLabels = ["Leve", "Médio", "Alto", "Extra alto", "Max", "Persistente"];
  const modelOptions = [
    { value: "default", title: "Padrão", description: "Seleção automática pelo serviço." },
    { value: "vyncore", title: "VynCore" }
  ];
  const defaultPreferences = { approval: "request", model: "default", reasoning: 3, fastMode: false };
  let preferences = loadPreferences();

  function loadPreferences() {
    try {
      const saved = JSON.parse(localStorage.getItem(preferenceKey) || "{}");
      return {
        approval: ["request", "approve", "full"].includes(saved.approval) ? saved.approval : defaultPreferences.approval,
        model: modelOptions.some(model => model.value === saved.model) ? saved.model : defaultPreferences.model,
        reasoning: Number.isInteger(saved.reasoning) ? Math.min(reasoningLabels.length - 1, Math.max(0, saved.reasoning)) : defaultPreferences.reasoning,
        fastMode: saved.fastMode === true
      };
    } catch {
      return { ...defaultPreferences };
    }
  }

  function savePreferences() {
    try {
      localStorage.setItem(preferenceKey, JSON.stringify(preferences));
    } catch {
      showToast("A preferência fica ativa enquanto este app estiver aberto.");
    }
  }

  function makeIconButton(label, icon, className = "") {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `windows-icon-button ${className}`.trim();
    button.setAttribute("aria-label", label);
    button.title = label;
    button.innerHTML = icons[icon];
    return button;
  }

  function makeOption(title, description, icon, { disabled = false, selected = false } = {}) {
    const button = document.createElement("button");
    button.type = "button";
    button.disabled = disabled;
    button.setAttribute("role", "option");
    button.setAttribute("aria-selected", String(selected));
    const copyNode = document.createElement("span");
    copyNode.className = "windows-option-copy";
    const strong = document.createElement("strong");
    strong.textContent = title;
    copyNode.append(strong);
    if (description) {
      const small = document.createElement("small");
      small.textContent = description;
      copyNode.append(small);
    }
    if (icons[icon]) button.insertAdjacentHTML("afterbegin", icons[icon]);
    button.append(copyNode);
    return button;
  }

  function showToast(message) {
    const toast = document.querySelector(".windows-toast");
    if (!toast) return;
    toast.textContent = message;
    toast.classList.add("is-visible");
    window.clearTimeout(showToast.timer);
    showToast.timer = window.setTimeout(() => toast.classList.remove("is-visible"), 3600);
  }

  function install() {
    if (!document.body) return;
    document.body.classList.add("aivyn-windows");
    const workspace = document.querySelector(".workspace-screen");
    if (!workspace) return;
    if (workspace.hidden) {
      if (!window.__aivynWindowsWorkspaceWaiter) {
        window.__aivynWindowsWorkspaceWaiter = new MutationObserver(() => {
          if (!workspace.hidden) {
            window.__aivynWindowsWorkspaceWaiter.disconnect();
            window.__aivynWindowsWorkspaceWaiter = null;
            install();
          }
        });
        window.__aivynWindowsWorkspaceWaiter.observe(workspace, { attributes: true, attributeFilter: ["hidden"] });
      }
      return;
    }

    installChatHeading();
    installComposer();
    installToast();
    installTitleObserver();
    installModelStatusObserver();
    closePopoversOnOutsideClick();
  }

  function installToast() {
    if (document.querySelector(".windows-toast")) return;
    const toast = document.createElement("div");
    toast.className = "windows-toast";
    toast.setAttribute("role", "status");
    toast.setAttribute("aria-live", "polite");
    document.querySelector(".chat-card")?.append(toast);
  }

  function installChatHeading() {
    const heading = document.querySelector(".chat-heading");
    const title = document.getElementById("chat-title");
    const newChatAction = document.getElementById("new-conversation");
    const aiState = document.getElementById("ai-state");
    if (!heading || !title || !newChatAction || heading.dataset.windowsReady === "true") return;

    newChatAction.hidden = true;
    if (aiState) {
      aiState.hidden = true;
      aiState.setAttribute("aria-hidden", "true");
    }
    const left = document.createElement("div");
    left.className = "windows-chat-heading-main";
    const newChat = makeIconButton("Novo chat", "chat");
    newChat.addEventListener("click", () => newChatAction.click());
    title.textContent = "Nova conversa";
    left.append(newChat, title);

    const right = document.createElement("div");
    right.className = "windows-chat-heading-actions";
    const share = makeIconButton("Compartilhar conversa", "share");
    share.addEventListener("click", shareConversation);
    const summary = makeIconButton("Resumo indisponível no serviço atual", "summary");
    summary.disabled = true;
    summary.title = "Resumo ainda não está disponível para conversas.";
    const browser = makeIconButton("Mostrar navegador", "browser");
    browser.setAttribute("aria-expanded", "false");
    browser.setAttribute("aria-controls", "aivyn-browser-pane");
    browser.addEventListener("click", () => {
      closeAllPopovers(false);
      setBrowserPanelOpen(browser.getAttribute("aria-expanded") !== "true", { notifyHost: true });
    });
    right.append(share, summary, browser);
    heading.replaceChildren(left, right);
    heading.dataset.browserToggle = "true";
    heading.dataset.windowsReady = "true";
  }

  function createPopover(className, label) {
    const popover = document.createElement("div");
    popover.className = `windows-popover ${className}`;
    popover.setAttribute("role", "dialog");
    popover.setAttribute("aria-label", label);
    popover.tabIndex = -1;
    return popover;
  }

  function createAttachmentPopover() {
    const popover = createPopover("windows-attachment-popover", "Mais opções de mensagem");
    const heading = document.createElement("h2");
    heading.textContent = "Mais opções";
    const attach = makeOption("Anexar arquivo", "Ainda não disponível.", "attach", { disabled: true });
    const goal = makeOption("Definir meta", "Ainda não disponível.", "target", { disabled: true });
    popover.append(heading, attach, goal);
    return popover;
  }

  function createApprovalPopover() {
    const popover = createPopover("windows-approval-popover", "Preferência de aprovação");
    const heading = document.createElement("div");
    heading.className = "windows-approval-heading";
    heading.textContent = "Como as ações da Vyn devem ser aprovadas?";
    const modes = [
      { value: "request", title: "Solicitar aprovação", description: "Confirmar cada ação." },
      { value: "approve", title: "Aprovar por mim", description: "Permitir que Vyn confirme as ações." },
      { value: "full", title: "Acesso completo", description: "Permitir ações sem confirmação." }
    ];
    const note = document.createElement("p");
    note.className = "windows-preference-note";
    note.textContent = "Preferência local; o serviço ainda não recebe esta escolha.";
    const options = modes.map(mode => {
      const option = makeOption(mode.title, mode.description, "approval", {
        selected: preferences.approval === mode.value
      });
      option.dataset.approvalMode = mode.value;
      option.addEventListener("click", () => {
        preferences.approval = mode.value;
        savePreferences();
        syncApprovalControls();
      });
      return option;
    });
    popover.append(heading, ...options, note);
    return popover;
  }

  function createModelPopover() {
    const popover = createPopover("windows-model-popover", "Modelo e profundidade");
    const header = document.createElement("div");
    header.className = "windows-model-header";
    const toolbar = document.createElement("div");
    toolbar.className = "windows-model-toolbar";
    const speed = makeIconButton("Ativar velocidade (preferência local)", "flash", "windows-model-speed");
    speed.setAttribute("aria-pressed", String(preferences.fastMode));
    speed.addEventListener("click", () => {
      preferences.fastMode = !preferences.fastMode;
      savePreferences();
      syncModelControls();
    });

    const summary = document.createElement("button");
    summary.type = "button";
    summary.className = "windows-model-summary";
    summary.setAttribute("aria-haspopup", "listbox");
    summary.setAttribute("aria-expanded", "false");
    summary.innerHTML = `<span class="windows-model-summary-copy"><strong class="windows-model-summary-reasoning">${reasoningLabels[preferences.reasoning]}</strong><small class="windows-model-summary-model">Padrão</small></span>${icons.chevron}`;

    const reset = makeIconButton("Restaurar opções padrão", "reset", "windows-model-reset");
    toolbar.append(speed, summary, reset);
    header.append(toolbar);

    const picker = document.createElement("div");
    picker.className = "windows-model-picker";
    picker.setAttribute("role", "listbox");
    picker.setAttribute("aria-label", "Selecionar modelo");
    picker.setAttribute("aria-hidden", "true");
    const options = modelOptions.map(model => {
      const option = makeOption(model.title, model.description, "", {
        selected: preferences.model === model.value
      });
      option.dataset.model = model.value;
      option.addEventListener("click", () => {
        preferences.model = model.value;
        savePreferences();
        syncModelControls();
        setModelPickerOpen(popover, false);
      });
      return option;
    });
    picker.append(...options);

    const effort = document.createElement("div");
    effort.className = "windows-effort";
    const track = document.createElement("div");
    track.className = "windows-effort-track";
    const watercolor = document.createElement("span");
    watercolor.className = "windows-effort-watercolor";
    watercolor.setAttribute("aria-hidden", "true");
    const markers = document.createElement("span");
    markers.className = "windows-effort-markers";
    markers.setAttribute("aria-hidden", "true");
    reasoningLabels.forEach((label, index) => {
      const marker = document.createElement("span");
      marker.className = "windows-effort-marker";
      marker.dataset.level = String(index);
      marker.title = label;
      markers.append(marker);
    });
    const thumb = document.createElement("span");
    thumb.className = "windows-effort-thumb";
    thumb.setAttribute("aria-hidden", "true");
    const range = document.createElement("input");
    range.className = "windows-effort-range";
    range.id = "windows-effort-range";
    range.type = "range";
    range.min = "0";
    range.max = String(reasoningLabels.length - 1);
    range.step = "1";
    range.setAttribute("aria-label", "Profundidade");
    track.append(watercolor, markers, thumb, range);
    effort.append(track);
    range.value = String(preferences.reasoning);
    range.addEventListener("input", () => {
      preferences.reasoning = Number(range.value);
      savePreferences();
      syncReasoningControl(range);
    });
    reset.addEventListener("click", () => {
      preferences.model = defaultPreferences.model;
      preferences.reasoning = defaultPreferences.reasoning;
      preferences.fastMode = defaultPreferences.fastMode;
      range.value = String(preferences.reasoning);
      savePreferences();
      setModelPickerOpen(popover, false, false);
      syncModelControls();
      syncReasoningControl(range);
    });
    summary.addEventListener("click", () => {
      setModelPickerOpen(popover, !popover.classList.contains("is-model-picker-open"));
    });
    popover.append(header, picker, effort);
    return popover;
  }

  function installComposer() {
    const form = document.getElementById("chat-form");
    const input = document.getElementById("chat-input");
    const send = document.getElementById("chat-send");
    if (!form || !input || !send || form.dataset.windowsReady === "true") return;

    form.classList.add("windows-composer-wrap");
    document.getElementById("chat-status")?.classList.add("windows-chat-status");
    const composer = document.createElement("div");
    composer.className = "windows-composer";
    composer.append(input);
    const footer = document.createElement("div");
    footer.className = "windows-composer-footer";
    const leading = document.createElement("div");
    leading.className = "windows-composer-leading";
    const plusGroup = document.createElement("div");
    plusGroup.className = "windows-control-group";
    const plus = makeIconButton("Mais opções", "plus", "windows-plus-button");
    plus.setAttribute("aria-haspopup", "dialog");
    plus.setAttribute("aria-expanded", "false");
    const attachmentPopover = createAttachmentPopover();
    plus.addEventListener("click", () => togglePopover(plus, attachmentPopover));
    plusGroup.append(plus, attachmentPopover);
    leading.append(plusGroup);

    const trailing = document.createElement("div");
    trailing.className = "windows-composer-trailing";
    const approvalGroup = document.createElement("div");
    approvalGroup.className = "windows-control-group";
    const approval = document.createElement("button");
    approval.type = "button";
    approval.className = "windows-control windows-approval-control";
    approval.setAttribute("aria-haspopup", "dialog");
    approval.setAttribute("aria-expanded", "false");
    approval.innerHTML = `${icons.approval}<span>Solicitar aprovação</span>`;
    const approvalPopover = createApprovalPopover();
    approval.addEventListener("click", () => togglePopover(approval, approvalPopover));
    approvalGroup.append(approval, approvalPopover);

    const modelGroup = document.createElement("div");
    modelGroup.className = "windows-control-group";
    const model = document.createElement("button");
    model.type = "button";
    model.className = "windows-model-control";
    model.setAttribute("aria-haspopup", "dialog");
    model.setAttribute("aria-expanded", "false");
    model.innerHTML = `<strong class="windows-model-current">Padrão</strong><small class="windows-model-reasoning-current">${reasoningLabels[preferences.reasoning]}</small>`;
    const modelPopover = createModelPopover();
    model.addEventListener("click", () => togglePopover(model, modelPopover));
    modelGroup.append(model, modelPopover);
    leading.append(approvalGroup);
    send.classList.add("windows-icon-button", "windows-send-button");
    send.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12h15M13 5l7 7-7 7"/></svg>';
    send.setAttribute("aria-label", "Enviar mensagem");
    trailing.append(modelGroup, send);
    footer.append(leading, trailing);
    composer.append(footer);
    form.replaceChildren(composer);
    form.dataset.windowsReady = "true";
    form.addEventListener("submit", event => {
      if (preferences.model !== "vyncore") return;
      event.preventDefault();
      event.stopImmediatePropagation();
      showToast("VynCore ainda não gera respostas de conversa.");
      input.focus();
    }, true);
    form.addEventListener("keydown", event => {
      if (event.key === "Escape") closeAllPopovers(true);
    });
    syncApprovalControls();
    syncModelControls();
    const range = form.querySelector(".windows-effort-range");
    if (range) syncReasoningControl(range);
  }

  function syncApprovalControls() {
    const selected = document.querySelector(`[data-approval-mode="${preferences.approval}"]`);
    document.querySelectorAll("[data-approval-mode]").forEach(option => {
      const isSelected = option === selected;
      option.setAttribute("aria-selected", String(isSelected));
      if (isSelected) option.classList.add("is-selected");
      else option.classList.remove("is-selected");
    });
    const title = selected?.querySelector("strong")?.textContent || "Solicitar aprovação";
    const label = document.querySelector(".windows-approval-control span");
    if (label) label.textContent = title;
    const control = document.querySelector(".windows-approval-control");
    if (control) {
      control.dataset.approvalMode = preferences.approval;
      control.setAttribute("aria-label", title);
      control.title = title;
    }
  }

  function syncModelControls() {
    const selected = document.querySelector(`[data-model="${preferences.model}"]`);
    document.querySelectorAll("[data-model]").forEach(option => {
      const isSelected = option === selected;
      option.setAttribute("aria-selected", String(isSelected));
      if (isSelected) option.classList.add("is-selected");
      else option.classList.remove("is-selected");
    });
    const title = modelOptions.find(model => model.value === preferences.model)?.title || "Padrão";
    const control = document.querySelector(".windows-model-current");
    const summaryModel = document.querySelector(".windows-model-summary-model");
    const summaryReasoning = document.querySelector(".windows-model-summary-reasoning");
    if (control) control.textContent = title;
    if (summaryModel) summaryModel.textContent = title;
    if (summaryReasoning) summaryReasoning.textContent = reasoningLabels[preferences.reasoning];
    const speed = document.querySelector(".windows-model-speed");
    if (speed) {
      speed.setAttribute("aria-pressed", String(preferences.fastMode));
      speed.setAttribute("aria-label", `${preferences.fastMode ? "Desativar" : "Ativar"} velocidade (preferência local)`);
      speed.title = `${preferences.fastMode ? "Desativar" : "Ativar"} velocidade (preferência local)`;
      speed.classList.toggle("is-active", preferences.fastMode);
    }
    const modelButton = document.querySelector(".windows-model-control");
    if (modelButton) modelButton.title = `${title} · ${reasoningLabels[preferences.reasoning]}`;
  }

  function syncReasoningControl(range) {
    const value = Number(range.value);
    const progress = value / (reasoningLabels.length - 1);
    const track = range.closest(".windows-effort-track");
    const thumbInset = 14;
    const trackWidth = track?.clientWidth || 0;
    const position = thumbInset + progress * Math.max(0, trackWidth - thumbInset * 2);
    track?.style.setProperty("--effort-position", `${position}px`);
    track?.style.setProperty("--effort-fill-width", `${Math.max(0, position - thumbInset)}px`);
    track?.style.setProperty("--effort-duration", `${8 - value * 1.15}s`);
    track?.style.setProperty("--effort-saturation", `${0.8 + value * 0.16}`);
    track?.style.setProperty("--effort-glow", `${5 + value * 2}px`);
    track?.style.setProperty("--effort-opacity", `${0.74 + value * 0.04}`);
    track?.querySelectorAll(".windows-effort-marker").forEach(marker => {
      marker.classList.toggle("is-active", Number(marker.dataset.level) === value);
    });
    range.setAttribute("aria-valuetext", reasoningLabels[value]);
    const summaryReasoning = document.querySelector(".windows-model-summary-reasoning");
    const currentReasoning = document.querySelector(".windows-model-reasoning-current");
    if (summaryReasoning) summaryReasoning.textContent = reasoningLabels[value];
    if (currentReasoning) currentReasoning.textContent = reasoningLabels[value];
    const modelButton = document.querySelector(".windows-model-control");
    const modelTitle = modelOptions.find(model => model.value === preferences.model)?.title || "Padrão";
    if (modelButton) modelButton.title = `${modelTitle} · ${reasoningLabels[value]}`;
  }

  function setModelPickerOpen(popover, open, restoreFocus = true) {
    const summary = popover?.querySelector(".windows-model-summary");
    const picker = popover?.querySelector(".windows-model-picker");
    if (!summary || !picker) return;
    popover.classList.toggle("is-model-picker-open", open);
    summary.setAttribute("aria-expanded", String(open));
    picker.setAttribute("aria-hidden", String(!open));
    if (open) {
      (picker.querySelector('[aria-selected="true"]') || picker.querySelector("button:not(:disabled)"))?.focus();
    } else if (restoreFocus) {
      summary.focus();
    }
  }

  function togglePopover(trigger, popover) {
    const open = !popover.classList.contains("is-open");
    closeAllPopovers(false);
    if (!open) return;
    popover.classList.add("is-open");
    trigger.setAttribute("aria-expanded", "true");
    popover._trigger = trigger;
    syncPopoverBackdrop();
    const range = popover.querySelector(".windows-effort-range");
    if (range) syncReasoningControl(range);
    const first = popover.querySelector("button:not(:disabled)");
    (first || popover).focus();
  }

  function closePopover(popover, restoreFocus = true) {
    if (!popover) return;
    popover.classList.remove("is-open");
    setModelPickerOpen(popover, false, false);
    const trigger = popover._trigger;
    if (trigger) {
      trigger.setAttribute("aria-expanded", "false");
      if (restoreFocus) trigger.focus();
    }
  }

  function closeAllPopovers(restoreFocus = false) {
    const open = [...document.querySelectorAll(".windows-popover.is-open")];
    const activeTrigger = open.at(-1)?._trigger;
    open.forEach(popover => closePopover(popover, false));
    syncPopoverBackdrop();
    if (restoreFocus) activeTrigger?.focus();
  }

  function syncPopoverBackdrop() {
    const isOpen = Boolean(document.querySelector(".windows-popover.is-open"));
    document.body.classList.toggle("windows-popovers-open", isOpen);
    let backdrop = document.querySelector(".windows-popover-dismiss-layer");
    if (isOpen && !backdrop) {
      backdrop = document.createElement("div");
      backdrop.className = "windows-popover-dismiss-layer";
      backdrop.setAttribute("aria-hidden", "true");
      backdrop.addEventListener("pointerdown", event => {
        event.preventDefault();
        closeAllPopovers();
      });
      backdrop.addEventListener("click", event => {
        event.preventDefault();
        closeAllPopovers();
      });
      document.body.append(backdrop);
    }
    backdrop?.classList.toggle("is-active", isOpen);
  }

  function closePopoversOnOutsideClick() {
    if (document.body.dataset.windowsOutsideClose === "true") return;
    document.body.dataset.windowsOutsideClose = "true";
    const dismissOutside = event => {
      const path = event.composedPath?.() || [event.target];
      const insidePopoverOrTrigger = path.some(target =>
        target instanceof Element && target.matches(".windows-popover, [aria-haspopup='dialog']")
      );
      if (insidePopoverOrTrigger) return;
      closeAllPopovers();
    };
    window.addEventListener("pointerdown", dismissOutside, true);
    window.addEventListener("mousedown", dismissOutside, true);
    window.addEventListener("click", dismissOutside, true);
    window.addEventListener("focusin", dismissOutside, true);
    document.addEventListener("keydown", event => {
      if (event.key === "Escape") closeAllPopovers(true);
    });
  }

  function setBrowserPanelOpen(open, { notifyHost = false, restoreFocus = false } = {}) {
    const trigger = document.querySelector(".windows-chat-heading-actions [aria-controls='aivyn-browser-pane']");
    const next = Boolean(open);
    const previous = trigger?.getAttribute("aria-expanded") === "true";
    if (notifyHost && previous === next) return next;
    trigger?.setAttribute("aria-expanded", String(next));
    if (notifyHost) {
      if (!window.chrome?.webview) {
        showToast("O navegador não está disponível agora.");
        trigger?.setAttribute("aria-expanded", "false");
        return false;
      }
      window.chrome.webview.postMessage({ type: next ? "browser.open" : "browser.close" });
    }
    if (!next && restoreFocus) trigger?.focus();
    return next;
  }

  async function shareConversation() {
    const messages = [...document.querySelectorAll("#chat-messages .chat-message")]
      .map(item => {
        const content = item.querySelector(".message-content")?.textContent?.trim();
        if (!content) return "";
        return `${item.classList.contains("user") ? "Você" : "Vyn"}: ${content}`;
      })
      .filter(Boolean);
    if (!messages.length) {
      showToast("Ainda não há mensagens para compartilhar.");
      return;
    }
    const payload = `${document.getElementById("chat-title")?.textContent?.trim() || "Conversa com Vyn"}\n\n${messages.join("\n\n")}`;
    try {
      if (navigator.share) {
        await navigator.share({ title: "Conversa com Vyn", text: payload });
      } else if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(payload);
        showToast("Conversa copiada para compartilhar.");
      } else {
        throw new Error("sharing unavailable");
      }
    } catch (error) {
      if (error?.name === "AbortError") return;
      showToast("Não foi possível compartilhar a conversa agora.");
    }
  }

  function installTitleObserver() {
    const messages = document.getElementById("chat-messages");
    const title = document.getElementById("chat-title");
    const currentTab = document.querySelector(".windows-current-tab-title");
    if (!messages || !title || messages.dataset.windowsTitleObserver === "true") return;
    const update = () => {
      const firstUser = messages.querySelector(".chat-message.user .message-content")?.textContent?.trim();
      const nextTitle = firstUser ? firstUser.replace(/\s+/g, " ").slice(0, 56) : "Nova conversa";
      title.textContent = nextTitle;
      if (currentTab) currentTab.textContent = nextTitle;
      const share = document.querySelector('[aria-label="Compartilhar conversa"]');
      if (share) share.disabled = !messages.querySelector(".chat-message");
    };
    new MutationObserver(update).observe(messages, { childList: true, subtree: true, characterData: true });
    messages.dataset.windowsTitleObserver = "true";
    update();
  }

  window.aivynWindows = {
    setSidebarCollapsed(collapsed) {
      document.body.classList.toggle("windows-sidebar-collapsed", Boolean(collapsed));
      return Boolean(collapsed);
    },
    newChat() {
      document.getElementById("new-conversation")?.click();
    },
    setBrowserPanelOpen,
    showToast
  };

  const start = () => {
    try {
      install();
    } catch (error) {
      console.error("[aivyn-windows] workspace setup failed", error);
    }
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start, { once: true });
  else start();
})();
