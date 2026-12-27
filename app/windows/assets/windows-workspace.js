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
    history: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7.5h16M4 12h16M4 16.5h11"/><path d="M2.5 7.5h.01M2.5 12h.01M2.5 16.5h.01"/></svg>',
    search: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 4.5 4.5"/></svg>',
    folder: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3.5 7.5h6l2 2h9v8.7a1.8 1.8 0 0 1-1.8 1.8H5.3a1.8 1.8 0 0 1-1.8-1.8Z"/><path d="M3.5 9.5V5.8A1.8 1.8 0 0 1 5.3 4h4l2.2 2.2h7.2a1.8 1.8 0 0 1 1.8 1.8v1.5"/></svg>',
    plugin: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 4.5a2.5 2.5 0 1 1 5 0v2h3.5v4h2a2.5 2.5 0 1 1 0 5h-2v4H12v-2a2.5 2.5 0 1 0-5 0v2H3.5v-5h2a2.5 2.5 0 1 0 0-5h-2v-4H8Z"/></svg>',
    agent: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3.5 14 9l5.5 2-5.5 2-2 5.5L10 13l-5.5-2L10 9Z"/><path d="m18.2 15.2.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8Z"/></svg>',
    person: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="8" r="3.3"/><path d="M5.5 20a6.5 6.5 0 0 1 13 0"/></svg>',
    close: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg>',
    open: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M13.5 4.5h6v6M19 5l-9 9"/><path d="M18 13v5a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h5"/></svg>',
    pin: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m8 4 8 8M6 10l8-8M8 4l-4 4 6 2 4 6 4-4-6-6-2-6Z"/><path d="m10 14-6 6"/></svg>',
    rename: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 17.5V20h2.5L18.8 7.7a1.8 1.8 0 0 0-2.5-2.5Z"/><path d="m14.5 6.5 3 3"/></svg>',
    eye: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2.5 12s3.3-6 9.5-6 9.5 6 9.5 6-3.3 6-9.5 6-9.5-6-9.5-6Z"/><circle cx="12" cy="12" r="2.5"/></svg>',
    section: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16"/><path d="M7 6h.01M7 12h.01M7 18h.01"/></svg>',
    branch: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4v10a4 4 0 0 0 4 4h6"/><path d="m14 14 4 4-4 4M7 4h.01"/></svg>',
    window: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="4" width="17" height="16" rx="2"/><path d="M3.5 8h17M7 6h.01M10 6h.01"/></svg>',
    archive: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="4" width="16" height="4" rx="1"/><path d="M5.5 8v10.5A1.5 1.5 0 0 0 7 20h10a1.5 1.5 0 0 0 1.5-1.5V8M9 12h6"/></svg>',
    trash: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M9 7V4.5h6V7M7 7l1 13h8l1-13M10 10.5v6M14 10.5v6"/></svg>',
    computer: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="4" width="17" height="12" rx="2.2"/><path d="M8 20h8M12 16v4"/></svg>',
    check: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 4.5 4.5L19 7"/></svg>',
    addFolder: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3.5 7.5h6l2 2h9v8.7a1.8 1.8 0 0 1-1.8 1.8H5.3a1.8 1.8 0 0 1-1.8-1.8Z"/><path d="M12 12v5M9.5 14.5h5"/></svg>',
    file: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3.5h7l4.5 4.5v11A1.5 1.5 0 0 1 17 20.5H7A1.5 1.5 0 0 1 5.5 19V5A1.5 1.5 0 0 1 7 3.5Z"/><path d="M14 3.8V8h4.2M8.5 12h7M8.5 15.5h7"/></svg>'
  };
  const preferenceKey = "aivyn.windows.workspace-preferences.v1";
  const conversationMetadataKey = "aivyn.windows.conversation-menu.v1";
  const localAttachmentMetadataKey = "aivyn.windows.local-attachments.v1";
  const reasoningLabels = ["Leve", "Médio", "Alto", "Extra alto", "Max", "Persistente"];
  const modelOptions = [
    { value: "default", title: "Padrão", description: "Seleção automática pelo serviço." }
  ];
  const defaultPreferences = { approval: "request", model: "default", reasoning: 3, fastMode: false };
  const cornerRadiusByPosition = {
    first: "0 var(--aivyn-connected-radius) var(--aivyn-connected-radius) var(--aivyn-connected-radius)",
    middle: "0",
    last: "var(--aivyn-connected-radius) var(--aivyn-connected-radius) 0 var(--aivyn-connected-radius)",
    single: "var(--aivyn-corner-radius)"
  };

  function applyCornerPosition(element, position) {
    element.dataset.aivynCornerPosition = position;
    element.style.setProperty("border-radius", cornerRadiusByPosition[position], "important");
  }

  function markCornerGroup(group, axis, items = [...group.children]) {
    group.dataset.aivynCornerGroup = axis;
    const visibleItems = items.filter(item => !item.hidden);
    items.forEach(item => {
      item.dataset.aivynCornerItem = "";
      delete item.dataset.aivynCornerPosition;
      const surface = item.matches("button, a, label, input")
        ? item
        : item.querySelector(":scope > button, :scope > a, :scope > label, :scope > input");
      if (surface && surface !== item) {
        surface.dataset.aivynCornerSurface = "";
        delete surface.dataset.aivynCornerPosition;
      }
    });
    visibleItems.forEach((item, index) => {
      const position = visibleItems.length === 1
        ? "single"
        : index === 0
          ? "first"
          : index === visibleItems.length - 1
            ? "last"
            : "middle";
      applyCornerPosition(item, position);
      const surface = item.matches("button, a, label, input")
        ? item
        : item.querySelector(":scope > button, :scope > a, :scope > label, :scope > input");
      if (surface && surface !== item) applyCornerPosition(surface, position);
    });
  }
  const sharedCornerGroups = [
    { selector: ".library-toolbar", axis: "row", items: ".library-menu-anchor, .library-toolbar-button, .library-search" },
    { selector: ".library-tabs", axis: "row", items: "button" },
    { selector: ".agent-tabs", axis: "row", items: "[role='tab']" },
    { selector: ".agent-empty-actions, .library-empty-actions, .library-card-action-buttons, .memory-actions, .message-actions, .agent-draft-actions, .agent-dialog-actions, .pair-actions", axis: "row", items: "button, a" },
    { selector: ".account-menu-actions, .library-popover, .windows-popover, .windows-conversation-menu, .windows-conversation-submenu, .windows-work-place-popover, .windows-work-project-popover", axis: "column", items: "button, a" }
  ];
  let preferences = loadPreferences();
  let searchDialog = null;
  let searchTrigger = null;
  let sidebarConversationList = null;
  let sidebarProjectToggle = null;
  let sidebarProjectContent = null;
  let sidebarRecentToggle = null;
  let sidebarRecentContent = null;
  let recentConversationMenu = null;
  let recentConversationInvoker = null;
  let projectListElement = null;
  let workContextElement = null;
  let workPlaceButton = null;
  let workProjectButton = null;
  let workPlacePopover = null;
  let workProjectPopover = null;
  let createProjectDialog = null;
  let pendingProjectFolder = null;
  let projectRecords = [];
  let activeWorkProjectId = null;
  let activeConversationId = null;
  let pendingAttachments = [];
  let fileDropDepth = 0;
  let pendingHostRequests = new Map();
  let conversationMetadata = loadConversationMetadata();

  function loadPreferences() {
    try {
      const saved = JSON.parse(localStorage.getItem(preferenceKey) || "{}");
      return {
        approval: saved.approval === "approve" ? "approve" : defaultPreferences.approval,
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
      const persisted = { ...preferences, approval: preferences.approval === "full" ? "request" : preferences.approval };
      localStorage.setItem(preferenceKey, JSON.stringify(persisted));
    } catch {
      showToast("A preferência fica ativa enquanto este app estiver aberto.");
    }
  }

  function loadConversationMetadata() {
    try {
      const saved = JSON.parse(localStorage.getItem(conversationMetadataKey) || "{}");
      return {
        pinned: Array.isArray(saved.pinned) ? saved.pinned.filter(value => typeof value === "string") : [],
        unread: Array.isArray(saved.unread) ? saved.unread.filter(value => typeof value === "string") : [],
        archived: Array.isArray(saved.archived) ? saved.archived.filter(value => typeof value === "string") : [],
        sections: saved.sections && typeof saved.sections === "object" && !Array.isArray(saved.sections) ? saved.sections : {},
        projects: saved.projects && typeof saved.projects === "object" && !Array.isArray(saved.projects) ? saved.projects : {},
        titles: saved.titles && typeof saved.titles === "object" && !Array.isArray(saved.titles) ? saved.titles : {},
        currentProjectId: typeof saved.currentProjectId === "string" ? saved.currentProjectId : null,
        expandedSections: saved.expandedSections && typeof saved.expandedSections === "object" && !Array.isArray(saved.expandedSections) ? saved.expandedSections : {}
      };
    } catch {
      return { pinned: [], unread: [], archived: [], sections: {}, projects: {}, titles: {}, currentProjectId: null, expandedSections: {} };
    }
  }

  function saveConversationMetadata() {
    try {
      localStorage.setItem(conversationMetadataKey, JSON.stringify(conversationMetadata));
    } catch {
      showToast("As preferências dos chats ficam ativas enquanto este app estiver aberto.");
    }
  }

  function conversationTitle(id, fallback = "Conversa") {
    const saved = conversationMetadata.titles[id];
    return typeof saved === "string" && saved.trim() ? saved : fallback;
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

  function makeActionButton(label, icon, className = "") {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `windows-sidebar-action ${className}`.trim();
    button.setAttribute("aria-label", label);
    button.title = label;
    button.insertAdjacentHTML("afterbegin", icons[icon]);
    const text = document.createElement("span");
    text.textContent = label;
    button.append(text);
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
    document.body.style.setProperty("--aivyn-corner-radius", "0 10px 0 10px");
    document.body.style.setProperty("--aivyn-connected-radius", "10px");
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

    installSidebar();
    installChatHeading();
    installComposer();
    installSharedCornerGroups();
    restoreApprovalMode();
    installToast();
    installTitleObserver();
    installModelStatusObserver();
    closePopoversOnOutsideClick();
  }

  function installSharedCornerGroups() {
    const agentEmpty = document.querySelector(".agent-empty");
    const createAgent = agentEmpty?.querySelector("#create-agent-empty");
    const exploreExamples = agentEmpty?.querySelector("#explore-agent-examples");
    if (createAgent && exploreExamples && (
      createAgent.parentElement !== exploreExamples.parentElement ||
      !createAgent.parentElement?.classList.contains("agent-empty-actions")
    )) {
      const actions = document.createElement("div");
      actions.className = "agent-empty-actions";
      createAgent.before(actions);
      actions.append(createAgent, exploreExamples);
    }

    const markGroups = () => {
      sharedCornerGroups.forEach(({ selector, axis, items: itemSelector }) => {
        document.querySelectorAll(selector).forEach(group => {
          const items = [...group.children].filter(item => item.matches(itemSelector));
          if (items.length) markCornerGroup(group, axis, items);
        });
      });
    };
    markGroups();
    if (document.body.dataset.windowsCornerObserver === "true") return;
    document.body.dataset.windowsCornerObserver = "true";
    new MutationObserver(markGroups).observe(document.body, {
      childList: true,
      subtree: true,
      attributes: true,
      attributeFilter: ["hidden"]
    });
  }

  function installSidebar() {
    const sidebar = document.querySelector(".app-sidebar");
    const brand = sidebar?.querySelector(".workspace-brand");
    const oldNav = sidebar?.querySelector(".app-nav");
    const account = sidebar?.querySelector(".workspace-account");
    const newChatAction = document.getElementById("new-conversation");
    const conversations = document.getElementById("conversation-list");
    const loadMore = document.getElementById("load-more-conversations");
    if (!sidebar || !brand || !oldNav || !account || !newChatAction || !conversations || sidebar.dataset.windowsSidebarReady === "true") return;

    sidebar.dataset.windowsSidebarReady = "true";
    sidebarConversationList = conversations;

    const header = document.createElement("div");
    header.className = "windows-sidebar-header";
    searchTrigger = makeIconButton("Pesquisar no AIvyn (Ctrl+K)", "search", "windows-sidebar-search");
    searchTrigger.addEventListener("click", () => openSearch());
    header.append(brand, searchTrigger);

    const actions = document.createElement("nav");
    actions.className = "windows-sidebar-actions";
    actions.setAttribute("aria-label", "Ações principais");
    const newChat = makeActionButton("Novo chat", "chat", "windows-sidebar-new-chat");
    newChat.addEventListener("click", () => newChatAction.click());
    const plugins = makeActionButton("Plugins", "plugin", "windows-sidebar-plugins");
    plugins.title = "Plugins ainda não estão disponíveis";
    plugins.setAttribute("aria-description", "Plugins ainda não estão disponíveis no app");
    plugins.addEventListener("click", () => showToast("Plugins ainda não estão disponíveis no app."));
    const pluginBadge = document.createElement("span");
    pluginBadge.className = "windows-sidebar-unavailable-badge";
    pluginBadge.textContent = "Indisponível";
    plugins.append(pluginBadge);
    const agentsLink = oldNav.querySelector('[data-route="agents"]');
    if (agentsLink) {
      agentsLink.className = "windows-sidebar-action windows-sidebar-agents";
      agentsLink.setAttribute("aria-label", "Agentes");
      agentsLink.title = "Agentes";
    }
    const libraryLink = oldNav.querySelector('[data-route="library"]');
    if (libraryLink) {
      libraryLink.className = "windows-sidebar-action windows-sidebar-library";
      libraryLink.setAttribute("aria-label", "Biblioteca");
      libraryLink.title = "Biblioteca";
    }
    actions.append(newChat, plugins);
    if (agentsLink) actions.append(agentsLink);
    if (libraryLink) actions.append(libraryLink);
    markCornerGroup(actions, "column");
    oldNav.remove();

    const scroll = document.createElement("div");
    scroll.className = "windows-sidebar-scroll";
    scroll.tabIndex = 0;
    scroll.setAttribute("aria-label", "Projetos e conversas recentes");

    const projects = document.createElement("section");
    projects.className = "windows-sidebar-projects";
    const projectHeading = makeSidebarSectionToggle("Projetos", "projects", { defaultExpanded: false });
    const projectContent = document.createElement("div");
    projectContent.className = "windows-sidebar-section-content";
    projectContent.id = "windows-projects-content";
    projectHeading.setAttribute("aria-controls", projectContent.id);
    projectListElement = document.createElement("div");
    projectListElement.className = "windows-sidebar-project-list";
    projectContent.append(projectListElement);
    projectContent.hidden = projectHeading.getAttribute("aria-expanded") !== "true";
    projects.append(projectHeading, projectContent);
    sidebarProjectToggle = projectHeading;
    sidebarProjectContent = projectContent;
    projectHeading.addEventListener("click", () => {
      toggleSidebarSection("projects", projectHeading, projectContent);
      if (projectHeading.getAttribute("aria-expanded") === "true") refreshProjectList();
    });

    const recent = document.createElement("section");
    recent.className = "windows-sidebar-recent";
    const recentHeading = makeSidebarSectionToggle("Recentes", "recents", {
      defaultExpanded: Boolean(conversations.querySelector(".conversation-row"))
    });
    const recentContent = document.createElement("div");
    recentContent.className = "windows-sidebar-section-content";
    recentContent.id = "windows-recents-content";
    recentHeading.setAttribute("aria-controls", recentContent.id);
    conversations.setAttribute("aria-label", "Chats recentes");
    recentContent.append(conversations);
    if (loadMore) recentContent.append(loadMore);
    recentContent.hidden = recentHeading.getAttribute("aria-expanded") !== "true";
    recent.append(recentHeading, recentContent);
    sidebarRecentToggle = recentHeading;
    sidebarRecentContent = recentContent;
    recentHeading.addEventListener("click", () => toggleSidebarSection("recents", recentHeading, recentContent));
    const historyView = document.querySelector('[data-view="conversations"]');
    if (historyView && historyView.dataset.windowsSidebarNote !== "true") {
      const note = document.createElement("p");
      note.className = "windows-history-note";
      note.textContent = "Os chats recentes ficam organizados no menu lateral.";
      historyView.append(note);
      historyView.dataset.windowsSidebarNote = "true";
    }
    scroll.append(projects, recent);

    const hiddenActions = document.createElement("div");
    hiddenActions.className = "windows-hidden-actions";
    hiddenActions.hidden = true;
    newChatAction.hidden = true;
    hiddenActions.append(newChatAction);

    sidebar.replaceChildren(header, actions, scroll, account, hiddenActions);
    installSearchDialog();
    installSidebarActivityObserver();
    installRecentConversationMenu();
    installProjectMessages();
    activeWorkProjectId = conversationMetadata.currentProjectId;
    refreshProjectList();
    decorateRecentConversations();
  }

  function makeSidebarSectionToggle(label, key, { defaultExpanded = false } = {}) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "windows-sidebar-section-toggle";
    const hasSavedPreference = Object.prototype.hasOwnProperty.call(conversationMetadata.expandedSections, key);
    const expanded = hasSavedPreference ? conversationMetadata.expandedSections[key] !== false : defaultExpanded;
    button.setAttribute("aria-expanded", String(expanded));
    const chevron = document.createElement("span");
    chevron.className = "windows-sidebar-section-chevron";
    chevron.innerHTML = icons.chevron;
    const title = document.createElement("span");
    title.textContent = label;
    button.append(title, chevron);
    return button;
  }

  function toggleSidebarSection(key, button, content) {
    const expanded = button.getAttribute("aria-expanded") !== "true";
    button.setAttribute("aria-expanded", String(expanded));
    content.hidden = !expanded;
    conversationMetadata.expandedSections[key] = expanded;
    saveConversationMetadata();
  }

  function setDefaultSidebarSectionExpanded(key, button, content, expanded) {
    if (!button || !content || Object.prototype.hasOwnProperty.call(conversationMetadata.expandedSections, key)) return;
    button.setAttribute("aria-expanded", String(expanded));
    content.hidden = !expanded;
  }

  function installProjectMessages() {
    const webview = window.chrome?.webview;
    if (!webview || document.body.dataset.windowsProjectMessagesReady === "true") return;
    document.body.dataset.windowsProjectMessagesReady = "true";
    webview.addEventListener("message", event => {
      const message = event.data;
      const pending = pendingHostRequests.get(message?.requestId);
      if (!pending) return;
      pendingHostRequests.delete(message.requestId);
      window.clearTimeout(pending.timeout);
      if (message.ok === false) {
        pending.reject(new Error(message.error || "A ação local não foi concluída."));
        return;
      }
      pending.resolve(message);
    });
  }

  function requestProjectHost(type, payload = {}) {
    const webview = window.chrome?.webview;
    if (!webview) return Promise.reject(new Error("Os projetos ficam disponíveis no app para Windows."));
    const requestId = crypto.randomUUID();
    return new Promise((resolve, reject) => {
      const timeout = window.setTimeout(() => {
        pendingHostRequests.delete(requestId);
        reject(new Error("O Windows não respondeu a tempo. Tente novamente."));
      }, type === "projects.pick-folder" || type === "files.pick" ? 120000 : 45000);
      pendingHostRequests.set(requestId, { resolve, reject, timeout });
      webview.postMessage({ type, requestId, ...payload });
    });
  }

  async function refreshProjectList({ quiet = true } = {}) {
    try {
      const response = await requestProjectHost("projects.list");
      projectRecords = Array.isArray(response.projects) ? response.projects.filter(project => project?.id && project?.name) : [];
      setDefaultSidebarSectionExpanded("projects", sidebarProjectToggle, sidebarProjectContent, projectRecords.length > 0);
      if (activeWorkProjectId && !projectRecords.some(project => project.id === activeWorkProjectId)) {
        activeWorkProjectId = null;
        conversationMetadata.currentProjectId = null;
      }
      renderProjectList();
      updateWorkContext();
      decorateRecentConversations();
      return projectRecords;
    } catch (error) {
      if (!quiet) showToast(error.message || "Não foi possível carregar os projetos.");
      return projectRecords;
    }
  }

  function renderProjectList() {
    if (!projectListElement) return;
    projectListElement.replaceChildren();
    if (!projectRecords.length) {
      const empty = document.createElement("p");
      empty.className = "windows-sidebar-project-empty";
      empty.textContent = "Nenhum projeto ainda.";
      projectListElement.append(empty);
      return;
    }
    projectRecords.forEach(project => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "windows-sidebar-project";
      button.setAttribute("aria-pressed", String(activeWorkProjectId === project.id));
      button.title = project.name;
      button.insertAdjacentHTML("afterbegin", icons.folder);
      const name = document.createElement("span");
      name.textContent = project.name;
      button.append(name);
      button.addEventListener("click", () => {
        setActiveWorkProject(project.id);
        showToast(`Trabalhando em ${project.name}.`);
      });
      projectListElement.append(button);
    });
  }

  function setActiveWorkProject(projectId) {
    activeWorkProjectId = projectId && projectRecords.some(project => project.id === projectId) ? projectId : null;
    conversationMetadata.currentProjectId = activeWorkProjectId;
    const currentId = currentConversationId();
    if (currentId) {
      if (activeWorkProjectId) conversationMetadata.projects[currentId] = activeWorkProjectId;
      else delete conversationMetadata.projects[currentId];
    }
    saveConversationMetadata();
    updateWorkContext();
    renderProjectList();
    if (currentConversationId()) ensureConversationWorkspace(currentConversationId());
  }

  function setCurrentConversation(conversationId) {
    activeConversationId = conversationId || null;
    const storedProjectId = conversationId ? conversationMetadata.projects[conversationId] : conversationMetadata.currentProjectId;
    activeWorkProjectId = storedProjectId && projectRecords.some(project => project.id === storedProjectId) ? storedProjectId : null;
    conversationMetadata.currentProjectId = activeWorkProjectId;
    updateWorkContext();
    renderProjectList();
    if (conversationId) ensureConversationWorkspace(conversationId);
  }

  function associateConversationProject(conversationId, projectId) {
    if (!conversationId || !projectId || !projectRecords.some(project => project.id === projectId)) return false;
    conversationMetadata.projects[conversationId] = projectId;
    conversationMetadata.currentProjectId = projectId;
    activeWorkProjectId = projectId;
    saveConversationMetadata();
    updateWorkContext();
    renderProjectList();
    decorateRecentConversations();
    ensureConversationWorkspace(conversationId);
    return true;
  }

  function currentConversationId() {
    return activeConversationId || document.querySelector(".conversation-open[aria-current='true']")?.dataset.conversationId || null;
  }

  function ensureConversationWorkspace(conversationId = currentConversationId()) {
    if (!conversationId || !window.chrome?.webview) return;
    requestProjectHost("workspace.ensure", {
      conversationId,
      projectId: activeWorkProjectId || ""
    }).catch(error => showToast(error.message || "Não foi possível preparar o workspace local."));
  }

  function createWorkContext(container) {
    const panel = document.createElement("section");
    panel.className = "windows-work-context";
    panel.setAttribute("aria-label", "Trabalhar em");
    const controls = document.createElement("div");
    controls.className = "windows-work-context-controls";
    controls.dataset.aivynCornerGroup = "row";
    workPlaceButton = document.createElement("button");
    workPlaceButton.type = "button";
    workPlaceButton.className = "windows-work-context-button windows-work-place-button";
    workPlaceButton.setAttribute("aria-haspopup", "dialog");
    workPlaceButton.setAttribute("aria-expanded", "false");
    workPlacePopover = createPopover("windows-work-place-popover", "Trabalhar neste computador");
    buildWorkPlacePopover(workPlacePopover);
    workPlaceButton.addEventListener("click", async () => {
      await refreshProjectList();
      renderWorkPlaceChoices();
      togglePopover(workPlaceButton, workPlacePopover);
      workPlacePopover.querySelector("input")?.focus();
    });
    const placeItem = document.createElement("div");
    placeItem.className = "windows-work-context-item";
    placeItem.append(workPlaceButton, workPlacePopover);
    controls.append(placeItem);

    workProjectButton = document.createElement("button");
    workProjectButton.type = "button";
    workProjectButton.className = "windows-work-context-button windows-work-project-button";
    workProjectButton.setAttribute("aria-haspopup", "dialog");
    workProjectButton.setAttribute("aria-expanded", "false");
    workProjectPopover = createPopover("windows-work-project-popover", "Escolher projeto");
    buildWorkProjectPopover(workProjectPopover);
    workProjectButton.addEventListener("click", async () => {
      await refreshProjectList();
      renderWorkProjectChoices();
      togglePopover(workProjectButton, workProjectPopover);
      workProjectPopover.querySelector("input")?.focus();
    });
    const projectItem = document.createElement("div");
    projectItem.className = "windows-work-context-item";
    projectItem.append(workProjectButton, workProjectPopover);
    controls.append(projectItem);
    markCornerGroup(controls, "row", [placeItem, projectItem]);
    panel.append(controls);
    container.append(panel);
    workContextElement = panel;

    const messages = document.getElementById("chat-messages");
    if (messages) new MutationObserver(updateWorkContext).observe(messages, { childList: true });
    updateWorkContext();
    return panel;
  }

  function buildWorkPlacePopover(popover) {
    const heading = document.createElement("h2");
    heading.textContent = "Trabalhar em";
    const search = document.createElement("input");
    search.type = "search";
    search.placeholder = "Pesquisar locais";
    search.setAttribute("aria-label", "Pesquisar locais de trabalho");
    search.className = "windows-work-popover-search";
    const choices = document.createElement("div");
    choices.className = "windows-work-place-choices";
    search.addEventListener("input", () => renderWorkPlaceChoices(search.value));
    popover.append(heading, search, choices);
    renderWorkPlaceChoices();
  }

  function renderWorkPlaceChoices(query = "") {
    const choices = workPlacePopover?.querySelector(".windows-work-place-choices");
    if (!choices) return;
    choices.replaceChildren();
    const normalized = query.trim().toLocaleLowerCase("pt-BR");
    if (!normalized || "este computador".includes(normalized)) {
      const computer = document.createElement("button");
      computer.type = "button";
      computer.className = "windows-work-popover-choice";
      computer.setAttribute("aria-checked", String(!activeWorkProjectId));
      computer.innerHTML = `${icons.computer}<span>Este computador</span><span class="windows-work-choice-check">${icons.check}</span>`;
      computer.addEventListener("click", () => {
        setActiveWorkProject(null);
        closePopover(workPlacePopover, true);
      });
      choices.append(computer);
    }
    projectRecords
      .filter(project => !normalized || project.name.toLocaleLowerCase("pt-BR").includes(normalized))
      .forEach(project => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "windows-work-popover-choice";
        button.setAttribute("aria-checked", String(activeWorkProjectId === project.id));
        button.innerHTML = `${icons.folder}<span></span><span class="windows-work-choice-check">${icons.check}</span>`;
        button.querySelector("span").textContent = project.name;
        button.addEventListener("click", () => {
          setActiveWorkProject(project.id);
          closePopover(workPlacePopover, true);
        });
        choices.append(button);
      });
    if (!choices.childElementCount) {
      const empty = document.createElement("p");
      empty.className = "windows-work-project-empty";
      empty.textContent = "Nenhum local encontrado.";
      choices.append(empty);
    }
  }

  function buildWorkProjectPopover(popover) {
    const heading = document.createElement("h2");
    heading.textContent = "Escolher projeto";
    const search = document.createElement("input");
    search.type = "search";
    search.placeholder = "Pesquisar projetos";
    search.setAttribute("aria-label", "Pesquisar projetos");
    search.className = "windows-work-popover-search";
    const list = document.createElement("div");
    list.className = "windows-work-project-choices";
    const add = document.createElement("button");
    add.type = "button";
    add.className = "windows-work-popover-choice windows-work-add-project";
    add.innerHTML = `${icons.plus}<span>Novo projeto</span>`;
    add.addEventListener("click", () => {
      closePopover(popover, false);
      openCreateProjectDialog();
    });
    const clear = document.createElement("button");
    clear.type = "button";
    clear.className = "windows-work-popover-choice";
    clear.innerHTML = `${icons.close}<span>Trabalhar sem projeto</span><span class="windows-work-choice-check">${icons.check}</span>`;
    clear.addEventListener("click", () => {
      setActiveWorkProject(null);
      closePopover(popover, true);
    });
    search.addEventListener("input", () => renderWorkProjectChoices(search.value));
    popover.append(heading, search, list, add, clear);
  }

  function renderWorkProjectChoices(query = "") {
    const list = workProjectPopover?.querySelector(".windows-work-project-choices");
    if (!list) return;
    list.replaceChildren();
    const normalized = query.trim().toLocaleLowerCase("pt-BR");
    const projects = projectRecords.filter(project => !normalized || project.name.toLocaleLowerCase("pt-BR").includes(normalized));
    projects.forEach(project => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "windows-work-popover-choice";
      button.innerHTML = `${icons.folder}<span></span><span class="windows-work-choice-check">${icons.check}</span>`;
      button.querySelector("span") .textContent = project.name;
      button.setAttribute("aria-checked", String(activeWorkProjectId === project.id));
      button.addEventListener("click", () => {
        setActiveWorkProject(project.id);
        closePopover(workProjectPopover, true);
      });
      list.append(button);
    });
    if (!projects.length) {
      const empty = document.createElement("div");
      empty.className = "windows-work-project-empty";
      empty.insertAdjacentHTML("afterbegin", icons.folder);
      const copy = document.createElement("div");
      copy.className = "windows-work-project-empty-copy";
      const title = document.createElement("strong");
      const detail = document.createElement("span");
      title.textContent = normalized ? "Nenhum projeto encontrado" : "Ainda não há projetos";
      detail.textContent = normalized
        ? "Tente outro nome ou limpe a busca."
        : "Crie um projeto para manter os arquivos organizados.";
      copy.append(title, detail);
      empty.append(copy);
      list.append(empty);
    }
  }

  function updateWorkContext() {
    if (!workContextElement) return;
    const hasMessages = Boolean(document.querySelector("#chat-messages .chat-message"));
    workContextElement.hidden = hasMessages;
    const project = projectRecords.find(item => item.id === activeWorkProjectId);
    if (workPlaceButton) {
      workPlaceButton.innerHTML = `${project ? icons.folder : icons.computer}<span>${project ? escapeHtml(project.name) : "Este computador"}</span>`;
      workPlaceButton.title = project ? `Trabalhando em ${project.name}` : "Trabalhando neste computador";
      workPlaceButton.setAttribute("aria-label", project ? `Trabalhando em ${project.name}` : "Trabalhando neste computador");
    }
    if (workProjectButton) workProjectButton.innerHTML = `${icons.folder}<span>Escolher projeto</span>`;
  }

  function escapeHtml(value) {
    const node = document.createElement("span");
    node.textContent = value;
    return node.innerHTML;
  }

  function openCreateProjectDialog() {
    if (!createProjectDialog) createProjectDialog = buildCreateProjectDialog();
    pendingProjectFolder = null;
    const input = createProjectDialog.querySelector("input[name='project-name']");
    const folderLabel = createProjectDialog.querySelector(".windows-create-project-folder-name");
    const create = createProjectDialog.querySelector("button[type='submit']");
    if (input) input.value = "";
    if (folderLabel) folderLabel.textContent = "Nenhuma pasta adicionada";
    if (create) create.disabled = true;
    createProjectDialog.showModal();
    input?.focus();
  }

  function buildCreateProjectDialog() {
    const dialog = document.createElement("dialog");
    dialog.className = "windows-create-project-dialog";
    dialog.setAttribute("aria-labelledby", "windows-create-project-title");
    const header = document.createElement("header");
    const title = document.createElement("h2");
    title.id = "windows-create-project-title";
    title.textContent = "Criar projeto";
    const close = makeIconButton("Fechar", "close", "windows-create-project-close");
    close.addEventListener("click", () => dialog.close());
    header.append(title, close);
    const nameLabel = document.createElement("label");
    nameLabel.className = "windows-create-project-name-field";
    nameLabel.insertAdjacentHTML("afterbegin", icons.folder);
    const name = document.createElement("input");
    name.type = "text";
    name.name = "project-name";
    name.maxLength = 80;
    name.required = true;
    name.placeholder = "Nome do projeto";
    name.setAttribute("aria-label", "Nome do projeto");
    nameLabel.append(name);
    const sourceTitle = document.createElement("h3");
    sourceTitle.textContent = "Pastas de origem";
    const source = document.createElement("div");
    source.className = "windows-create-project-source";
    const folderName = document.createElement("p");
    folderName.className = "windows-create-project-folder-name";
    folderName.textContent = "Nenhuma pasta adicionada";
    const addFolder = document.createElement("button");
    addFolder.type = "button";
    addFolder.className = "windows-create-project-add-folder";
    addFolder.innerHTML = `${icons.addFolder}<span>Adicionar pasta</span>`;
    addFolder.addEventListener("click", async () => {
      try {
        const result = await requestProjectHost("projects.pick-folder");
        if (!result.folderPath) return;
        pendingProjectFolder = { path: result.folderPath, name: result.folderName || "Pasta selecionada" };
        folderName.textContent = pendingProjectFolder.name;
        dialog.querySelector("button[type='submit']").disabled = !name.value.trim();
      } catch (error) {
        showToast(error.message || "Não foi possível escolher essa pasta.");
      }
    });
    source.append(folderName, addFolder);
    const actions = document.createElement("div");
    actions.className = "windows-create-project-actions";
    const cancel = document.createElement("button");
    cancel.type = "button";
    cancel.textContent = "Cancelar";
    cancel.addEventListener("click", () => dialog.close());
    const create = document.createElement("button");
    create.type = "submit";
    create.textContent = "Criar projeto";
    create.disabled = true;
    name.addEventListener("input", () => { create.disabled = !pendingProjectFolder || !name.value.trim(); });
    actions.append(cancel, create);
    markCornerGroup(actions, "row");
    const form = document.createElement("form");
    form.addEventListener("submit", async event => {
      event.preventDefault();
      if (!pendingProjectFolder || !name.value.trim()) return;
      create.disabled = true;
      try {
        const result = await requestProjectHost("projects.create", { name: name.value.trim(), folderPath: pendingProjectFolder.path });
        projectRecords = Array.isArray(result.projects) ? result.projects : [...projectRecords, result.project];
        activeWorkProjectId = result.project?.id || null;
        conversationMetadata.currentProjectId = activeWorkProjectId;
        saveConversationMetadata();
        renderProjectList();
        updateWorkContext();
        dialog.close();
        showToast(`Projeto ${result.project?.name || "criado"}.`);
      } catch (error) {
        create.disabled = false;
        showToast(error.message || "Não foi possível criar o projeto.");
      }
    });
    form.append(nameLabel, sourceTitle, source, actions);
    dialog.append(header, form);
    document.body.append(dialog);
    dialog.addEventListener("click", event => { if (event.target === dialog) dialog.close(); });
    dialog.addEventListener("close", () => { pendingProjectFolder = null; });
    return dialog;
  }

  function installRecentConversationMenu() {
    const list = sidebarConversationList;
    if (!list || list.dataset.windowsConversationMenuReady === "true") return;
    list.dataset.windowsConversationMenuReady = "true";
    list.addEventListener("click", event => {
      const button = event.target.closest(".conversation-open[data-conversation-id]");
      if (!button) return;
      if (event.detail === 0) markConversationRead(button.dataset.conversationId);
    }, true);
    list.addEventListener("contextmenu", event => {
      const button = event.target.closest(".conversation-open[data-conversation-id]");
      if (!button) return;
      button.setAttribute("aria-haspopup", "menu");
      event.preventDefault();
      openRecentConversationMenu(button, event.clientX, event.clientY);
    });
  }

  function conversationMenuItem({ action, label, icon, shortcut = "", disabled = false, title = "" }) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "windows-conversation-menu-item";
    button.dataset.action = action;
    button.setAttribute("role", "menuitem");
    button.disabled = disabled;
    if (shortcut) button.dataset.shortcut = shortcut.toLowerCase();
    if (title) button.title = title;
    const symbol = document.createElement("span");
    symbol.className = "windows-conversation-menu-icon";
    symbol.innerHTML = icons[icon];
    const text = document.createElement("span");
    text.className = "windows-conversation-menu-label";
    text.textContent = label;
    button.append(symbol, text);
    if (shortcut) {
      const key = document.createElement("span");
      key.className = "windows-conversation-menu-shortcut";
      key.textContent = shortcut.toUpperCase();
      button.append(key);
    } else if (["project", "section", "branch"].includes(action)) {
      const chevron = document.createElement("span");
      chevron.className = "windows-conversation-menu-chevron";
      chevron.textContent = "›";
      button.append(chevron);
    }
    return button;
  }

  function conversationMenuSeparator() {
    const separator = document.createElement("div");
    separator.className = "windows-conversation-menu-separator";
    separator.setAttribute("role", "separator");
    return separator;
  }

  function openRecentConversationMenu(button, x, y) {
    closeRecentConversationMenu(false);
    const id = button.dataset.conversationId;
    if (!id) return;
    recentConversationInvoker = button;
    const menu = document.createElement("div");
    menu.className = "windows-conversation-menu";
    menu.id = "windows-conversation-menu";
    menu.setAttribute("role", "menu");
    menu.setAttribute("aria-label", `Ações para ${conversationTitle(id, button.title || "esta conversa")}`);
    menu.tabIndex = -1;
    const isPinned = conversationMetadata.pinned.includes(id);
    const isUnread = conversationMetadata.unread.includes(id);
    const definitions = [
      [conversationMenuItem({ action: "open", label: "Abrir conversa", icon: "open" })],
      [conversationMenuItem({ action: "pin", label: isPinned ? "Desafixar" : "Fixar", icon: "pin", shortcut: "P" }),
        conversationMenuItem({ action: "rename", label: "Renomear", icon: "rename", shortcut: "R" }),
        conversationMenuItem({ action: "share", label: "Compartilhar", icon: "share" })],
      [conversationMenuItem({ action: "unread", label: isUnread ? "Marcar como lida" : "Marcar como não lida", icon: "eye", shortcut: "U" }),
        conversationMenuItem({ action: "project", label: "Mover para projeto", icon: "folder", disabled: projectRecords.length === 0, title: projectRecords.length ? "Escolher um projeto" : "Crie um projeto para organizar esta conversa." }),
        conversationMenuItem({ action: "section", label: "Mover para seção", icon: "section" })],
      [conversationMenuItem({ action: "branch", label: "Criar ramificação", icon: "branch" })],
      [conversationMenuItem({ action: "new-window", label: "Abrir em nova janela", icon: "window", shortcut: "W" }),
        conversationMenuItem({ action: "archive", label: conversationMetadata.archived.includes(id) ? "Desarquivar" : "Arquivar", icon: "archive", shortcut: "A" }),
        conversationMenuItem({ action: "delete", label: "Excluir", icon: "trash" })]
    ];
    definitions.forEach((group, index) => {
      if (index) menu.append(conversationMenuSeparator());
      menu.append(...group);
    });
    menu.addEventListener("click", event => {
      const item = event.target.closest("[role='menuitem'], [role='menuitemradio']");
      if (!item || item.disabled) return;
      event.preventDefault();
      if (item.dataset.action === "project" || item.dataset.action === "section") {
        openConversationSubmenu(menu, item, id, item.dataset.action);
        return;
      }
      if (item.dataset.submenuChoice) {
        applyConversationSubmenuChoice(id, item.dataset.submenuChoice, item.dataset.value || "");
        closeRecentConversationMenu(true);
        return;
      }
      runConversationMenuAction(item.dataset.action, id, button);
    });
    menu.addEventListener("keydown", event => {
      const items = [...menu.querySelectorAll("[role='menuitem']:not(:disabled), [role='menuitemradio']:not(:disabled)")];
      const current = items.indexOf(document.activeElement);
      if (event.key === "Escape") {
        event.preventDefault();
        closeRecentConversationMenu(true);
      } else if (event.key === "ArrowDown" || event.key === "ArrowUp" || event.key === "Home" || event.key === "End") {
        event.preventDefault();
        const next = event.key === "Home" ? 0 : event.key === "End" ? items.length - 1
          : (current + (event.key === "ArrowDown" ? 1 : -1) + items.length) % items.length;
        items[next]?.focus();
      } else if (event.key.length === 1) {
        const matched = items.find(item => item.dataset.shortcut === event.key.toLowerCase());
        if (matched) {
          event.preventDefault();
          matched.click();
        }
      }
    });
    document.body.append(menu);
    recentConversationMenu = menu;
    button.setAttribute("aria-controls", menu.id);
    button.setAttribute("aria-expanded", "true");
    menu.querySelectorAll("[role='menuitem'], [role='menuitemradio']").forEach(item => { item.tabIndex = -1; });
    menu.querySelector("[role='menuitem']:not(:disabled)")?.setAttribute("tabindex", "0");
    menu.querySelector("[role='menuitem']:not(:disabled)")?.focus();
    const bounds = menu.getBoundingClientRect();
    const margin = 8;
    const left = Math.round(Math.max(margin, Math.min(x || button.getBoundingClientRect().left, window.innerWidth - bounds.width - margin)));
    const top = Math.round(Math.max(margin, Math.min(y || button.getBoundingClientRect().top, window.innerHeight - bounds.height - margin)));
    menu.style.left = `${left}px`;
    menu.style.top = `${top}px`;
    document.addEventListener("pointerdown", dismissRecentConversationMenu, true);
    window.addEventListener("resize", onRecentConversationMenuResize, { once: true });
  }

  function openConversationSubmenu(menu, anchor, conversationId, kind) {
    menu.querySelector(".windows-conversation-submenu")?.remove();
    const submenu = document.createElement("div");
    submenu.className = "windows-conversation-submenu";
    submenu.setAttribute("role", "menu");
    submenu.setAttribute("aria-label", kind === "project" ? "Mover para projeto" : "Mover para seção");
    const choices = kind === "project"
      ? [{ value: "", label: "Sem projeto", icon: "close" }, ...projectRecords.map(project => ({ value: project.id, label: project.name, icon: "folder" }))]
      : [{ value: "recent", label: "Recentes", icon: "history" }, { value: "ongoing", label: "Em andamento", icon: "flash" }, { value: "favorites", label: "Favoritos", icon: "pin" }];
    choices.forEach(choice => {
      const item = conversationMenuItem({ action: "submenu-choice", label: choice.label, icon: choice.icon });
      item.dataset.submenuChoice = kind;
      item.dataset.value = choice.value;
      item.setAttribute("role", "menuitemradio");
      const selected = kind === "project"
        ? (conversationMetadata.projects[conversationId] || "") === choice.value
        : (conversationMetadata.sections[conversationId] || "recent") === choice.value;
      item.setAttribute("aria-checked", String(selected));
      if (selected) {
        const check = document.createElement("span");
        check.className = "windows-conversation-menu-check";
        check.innerHTML = icons.check;
        item.append(check);
      }
      submenu.append(item);
    });
    menu.append(submenu);
    const firstChoice = submenu.querySelector("[role='menuitemradio']");
    submenu.querySelectorAll("[role='menuitemradio']").forEach(item => { item.tabIndex = -1; });
    if (firstChoice) {
      firstChoice.tabIndex = 0;
      firstChoice.focus();
    }
    const anchorBounds = anchor.getBoundingClientRect();
    const menuBounds = menu.getBoundingClientRect();
    const submenuBounds = submenu.getBoundingClientRect();
    const margin = 8;
    const preferRight = menuBounds.right + submenuBounds.width + margin < window.innerWidth;
    const left = preferRight ? menuBounds.right - 7 : Math.max(margin, menuBounds.left - submenuBounds.width + 7);
    const top = Math.max(margin, Math.min(anchorBounds.top, window.innerHeight - submenuBounds.height - margin));
    submenu.style.left = `${Math.round(left)}px`;
    submenu.style.top = `${Math.round(top)}px`;
  }

  function applyConversationSubmenuChoice(conversationId, kind, value) {
    if (kind === "project") {
      if (value && !projectRecords.some(project => project.id === value)) {
        showToast("A pasta deste projeto não está disponível.");
        return;
      }
      if (value) conversationMetadata.projects[conversationId] = value;
      else delete conversationMetadata.projects[conversationId];
      if (conversationId === currentConversationId()) setActiveWorkProject(value || null);
      showToast(value ? `Conversa movida para ${projectRecords.find(project => project.id === value)?.name || "o projeto"}.` : "Conversa sem projeto.");
    } else if (kind === "section") {
      conversationMetadata.sections[conversationId] = value;
      showToast(`Conversa movida para ${sectionLabel(value)}.`);
    }
    saveConversationMetadata();
    decorateRecentConversations();
  }

  function sectionLabel(value) {
    return value === "ongoing" ? "Em andamento" : value === "favorites" ? "Favoritos" : "Recentes";
  }

  function dismissRecentConversationMenu(event) {
    if (recentConversationMenu && !recentConversationMenu.contains(event.target)) closeRecentConversationMenu(false);
  }

  function onRecentConversationMenuResize() {
    closeRecentConversationMenu(false);
  }

  function closeRecentConversationMenu(restoreFocus = false) {
    if (!recentConversationMenu) return;
    document.removeEventListener("pointerdown", dismissRecentConversationMenu, true);
    recentConversationMenu.remove();
    recentConversationMenu = null;
    if (recentConversationInvoker?.isConnected) {
      recentConversationInvoker.setAttribute("aria-expanded", "false");
      recentConversationInvoker.removeAttribute("aria-controls");
    }
    if (restoreFocus && recentConversationInvoker?.isConnected) recentConversationInvoker.focus();
    recentConversationInvoker = null;
  }

  async function runConversationMenuAction(action, id, button) {
    const currentTitle = conversationTitle(id, button.title || "Conversa");
    const actions = window.aivynConversationActions;
    if (action === "rename") {
      closeRecentConversationMenu(false);
      openRenameConversationDialog(id, currentTitle, button);
      return;
    }
    closeRecentConversationMenu(action !== "delete");
    try {
      if (action === "open") {
        if (!actions?.open) throw new Error("Não foi possível abrir esta conversa agora.");
        await actions.open(id);
      } else if (action === "pin") {
        conversationMetadata.pinned = conversationMetadata.pinned.includes(id)
          ? conversationMetadata.pinned.filter(value => value !== id)
          : [...conversationMetadata.pinned, id];
        saveConversationMetadata();
        decorateRecentConversations();
      } else if (action === "unread") {
        conversationMetadata.unread = conversationMetadata.unread.includes(id)
          ? conversationMetadata.unread.filter(value => value !== id)
          : [...conversationMetadata.unread, id];
        saveConversationMetadata();
        decorateRecentConversations();
        if (conversationMetadata.unread.includes(id)) showToast("Conversa marcada como não lida neste app.");
      } else if (action === "share") {
        if (!actions?.open) throw new Error("Não foi possível abrir esta conversa agora.");
        await actions.open(id);
        await shareConversation();
      } else if (action === "branch") {
        if (!actions?.branch) throw new Error("Não foi possível criar uma ramificação agora.");
        await actions.branch(id);
        showToast("Nova ramificação criada.");
      } else if (action === "new-window") {
        if (!actions?.openInNewWindow) throw new Error("Não foi possível abrir outra janela agora.");
        actions.openInNewWindow(id);
      } else if (action === "archive") {
        conversationMetadata.archived = conversationMetadata.archived.includes(id)
          ? conversationMetadata.archived.filter(value => value !== id)
          : [...conversationMetadata.archived, id];
        saveConversationMetadata();
        decorateRecentConversations();
        showToast(conversationMetadata.archived.includes(id) ? "Conversa arquivada." : "Conversa desarquivada.");
      } else if (action === "delete") {
        if (!actions?.delete) throw new Error("Não foi possível excluir esta conversa agora.");
        await actions.delete(id);
      }
    } catch (error) {
      showToast(error?.message || "Não foi possível concluir essa ação.");
    }
  }

  function openRenameConversationDialog(id, title, button) {
    const dialog = document.createElement("dialog");
    dialog.className = "windows-rename-dialog";
    dialog.setAttribute("aria-label", "Renomear conversa");
    const heading = document.createElement("h2");
    heading.textContent = "Renomear conversa";
    const note = document.createElement("p");
    note.textContent = "O nome fica salvo neste app.";
    const form = document.createElement("form");
    form.method = "dialog";
    const input = document.createElement("input");
    input.type = "text";
    input.maxLength = 80;
    input.value = title;
    input.setAttribute("aria-label", "Nome da conversa");
    const actions = document.createElement("div");
    actions.className = "windows-rename-actions";
    const cancel = document.createElement("button");
    cancel.type = "button";
    cancel.textContent = "Cancelar";
    cancel.addEventListener("click", () => dialog.close());
    const save = document.createElement("button");
    save.type = "submit";
    save.textContent = "Salvar";
    actions.append(cancel, save);
    markCornerGroup(actions, "row");
    form.append(input, actions);
    dialog.append(heading, note, form);
    document.body.append(dialog);
    dialog.addEventListener("click", event => { if (event.target === dialog) dialog.close(); });
    dialog.addEventListener("close", () => {
      dialog.remove();
      if (button.isConnected) button.focus();
    }, { once: true });
    form.addEventListener("submit", event => {
      event.preventDefault();
      const nextTitle = input.value.trim().replace(/\s+/g, " ").slice(0, 80);
      if (!nextTitle) {
        input.setCustomValidity("Digite um nome para a conversa.");
        input.reportValidity();
        return;
      }
      input.setCustomValidity("");
      conversationMetadata.titles[id] = nextTitle;
      saveConversationMetadata();
      decorateRecentConversations();
      if (button.getAttribute("aria-current") === "true") {
        const headingTitle = document.getElementById("chat-title");
        if (headingTitle) headingTitle.textContent = nextTitle;
      }
      dialog.close();
    });
    dialog.showModal();
    input.focus();
    input.select();
  }

  function markConversationRead(id) {
    if (!id || !conversationMetadata.unread.includes(id)) return;
    conversationMetadata.unread = conversationMetadata.unread.filter(value => value !== id);
    saveConversationMetadata();
    decorateRecentConversations();
  }

  function decorateRecentConversations() {
    const list = sidebarConversationList;
    if (!list) return;
    const rows = [...list.querySelectorAll(".conversation-row")];
    setDefaultSidebarSectionExpanded("recents", sidebarRecentToggle, sidebarRecentContent, rows.length > 0);
    rows.forEach(row => {
      const button = row.querySelector(".conversation-open[data-conversation-id]");
      const title = button?.querySelector("strong");
      if (!button || !title) return;
      const id = button.dataset.conversationId;
      const fallback = title.dataset.defaultTitle || title.textContent || "Conversa";
      title.dataset.defaultTitle = fallback;
      const nextTitle = conversationTitle(id, fallback);
      if (title.textContent !== nextTitle) title.textContent = nextTitle;
      button.title = nextTitle;
      const pinned = conversationMetadata.pinned.includes(id);
      const unread = conversationMetadata.unread.includes(id);
      const archived = conversationMetadata.archived.includes(id);
      const projectId = conversationMetadata.projects[id];
      row.classList.toggle("is-pinned", pinned);
      row.classList.toggle("is-unread", unread);
      row.classList.toggle("is-archived", archived);
      row.dataset.sectionKey = archived ? "archived" : normalizeSection(conversationMetadata.sections[id]);
      row.dataset.projectId = projectId && projectRecords.some(project => project.id === projectId) ? projectId : "";
      if (unread) button.setAttribute("aria-description", "Não lida neste app");
      else button.removeAttribute("aria-description");
    });
    if (!rows.length) return;
    const pending = [...list.querySelectorAll(".windows-pending-chat-row")];
    const orderedKeys = ["recent", "ongoing", "favorites", "archived"];
    const groups = new Map();
    const pinnedRows = rows.filter(row => row.classList.contains("is-pinned") && !row.classList.contains("is-archived"));
    if (pinnedRows.length) {
      pinnedRows.sort((a, b) => a.querySelector("strong")?.textContent.localeCompare(b.querySelector("strong")?.textContent || "", "pt-BR") || 0);
      groups.set("pinned", createRecentSectionGroup("pinned", pinnedRows));
    }
    orderedKeys.forEach(key => {
      const groupRows = rows.filter(row => row.dataset.sectionKey === key && !(row.classList.contains("is-pinned") && !row.classList.contains("is-archived")));
      if (!groupRows.length && key !== "recent") return;
      const group = createRecentSectionGroup(key, groupRows);
      groups.set(key, group);
    });
    const recent = groups.get("recent");
    pending.forEach(row => recent?.querySelector(".windows-recent-section-items")?.append(row));
    list.replaceChildren(...groups.values());
  }

  function normalizeSection(value) {
    return ["ongoing", "favorites"].includes(value) ? value : "recent";
  }

  function createRecentSectionGroup(key, rows) {
    const group = document.createElement("section");
    group.className = "windows-recent-section";
    group.dataset.section = key;
    const items = document.createElement("div");
    items.className = "windows-recent-section-items";
    const rowLimitKey = `history-limit-${key}`;
    const savedLimit = Number(conversationMetadata.expandedSections[rowLimitKey]);
    const visibleCount = Number.isInteger(savedLimit) && savedLimit >= 8 ? savedLimit : 8;
    rows.forEach((row, index) => {
      const button = row.querySelector(".conversation-open");
      if (button && !button.querySelector(".windows-chat-row-icon")) {
        const icon = document.createElement("span");
        icon.className = "windows-chat-row-icon";
        icon.innerHTML = icons.chat;
        button.prepend(icon);
      }
      row.hidden = index >= visibleCount;
      items.append(row);
    });
    if (rows.length > visibleCount) {
      const more = document.createElement("button");
      more.type = "button";
      more.className = "windows-history-show-more";
      more.textContent = `Mostrar mais (${rows.length - visibleCount})`;
      more.addEventListener("click", () => {
        conversationMetadata.expandedSections[rowLimitKey] = visibleCount + 8;
        saveConversationMetadata();
        decorateRecentConversations();
      });
      items.append(more);
    }
    if (key === "recent") {
      group.append(items);
      return group;
    }
    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.className = "windows-recent-section-toggle";
    const expanded = !["archived"].includes(key) && conversationMetadata.expandedSections[`history-${key}`] !== false;
    toggle.setAttribute("aria-expanded", String(expanded));
    items.hidden = !expanded;
    const chevron = document.createElement("span");
    chevron.className = "windows-sidebar-section-chevron";
    chevron.innerHTML = icons.chevron;
    const label = document.createElement("span");
    label.textContent = key === "archived" ? "Arquivadas" : key === "pinned" ? "Fixados" : sectionLabel(key);
    toggle.append(label, chevron);
    toggle.addEventListener("click", () => toggleSidebarSection(`history-${key}`, toggle, items));
    group.append(toggle, items);
    return group;
  }

  function installSidebarActivityObserver() {
    const send = document.getElementById("chat-send");
    const conversations = sidebarConversationList;
    if (send && send.dataset.windowsSidebarObserver !== "true") {
      new MutationObserver(updateSidebarChatProgress).observe(send, {
        attributes: true,
        attributeFilter: ["class", "disabled"]
      });
      send.dataset.windowsSidebarObserver = "true";
    }
    if (conversations && conversations.dataset.windowsSidebarObserver !== "true") {
      new MutationObserver(() => {
        updateSidebarChatProgress();
        if (searchDialog?.open) renderSearchResults();
      }).observe(conversations, {
        attributes: true,
        childList: true,
        subtree: true,
        attributeFilter: ["aria-current"]
      });
      conversations.dataset.windowsSidebarObserver = "true";
    }
    updateSidebarChatProgress();
  }

  function installSearchDialog() {
    if (searchDialog) return;
    const dialog = document.createElement("dialog");
    dialog.className = "windows-search-dialog";
    dialog.setAttribute("aria-label", "Pesquisar no AIvyn");

    const top = document.createElement("div");
    top.className = "windows-search-top";
    const field = document.createElement("div");
    field.className = "windows-search-input-wrap";
    const searchIcon = document.createElement("span");
    searchIcon.className = "windows-search-leading-icon";
    searchIcon.innerHTML = icons.search;
    const input = document.createElement("input");
    input.id = "windows-search-input";
    input.name = "workspace-search";
    input.type = "search";
    input.autocomplete = "off";
    input.placeholder = "Pesquisar no AIvyn";
    input.setAttribute("aria-label", "Pesquisar conversas e ações");
    field.append(searchIcon, input);
    const close = makeIconButton("Fechar pesquisa", "close", "windows-search-close");
    close.addEventListener("click", () => closeSearchDialog(true));
    top.append(field, close);

    const results = document.createElement("div");
    results.className = "windows-search-results";
    results.id = "windows-search-results";
    results.setAttribute("role", "region");
    results.setAttribute("aria-label", "Resultados da pesquisa");
    results.setAttribute("aria-live", "polite");

    const footer = document.createElement("div");
    footer.className = "windows-search-footer";
    const tabs = document.createElement("div");
    tabs.className = "windows-search-tabs";
    tabs.setAttribute("role", "tablist");
    tabs.setAttribute("aria-label", "Tipos de pesquisa");
    const categories = [
      ["all", "Tudo"],
      ["chats", "Chats"],
      ["actions", "Ações"],
      ["files", "Arquivos"],
      ["text", "Texto"],
      ["people", "Pessoas"]
    ];
    const tabButtons = categories.map(([value, label], index) => {
      const tab = document.createElement("button");
      tab.type = "button";
      tab.className = "windows-search-tab";
      tab.dataset.searchTab = value;
      tab.setAttribute("role", "tab");
      tab.setAttribute("aria-selected", String(index === 0));
      tab.setAttribute("aria-controls", results.id);
      tab.textContent = label;
      tab.addEventListener("click", () => setSearchTab(value));
      tab.addEventListener("keydown", event => {
        if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
        event.preventDefault();
        const current = tabButtons.indexOf(tab);
        const next = event.key === "Home"
          ? 0
          : event.key === "End"
            ? tabButtons.length - 1
            : (current + (event.key === "ArrowRight" ? 1 : tabButtons.length - 1)) % tabButtons.length;
        tabButtons[next].focus();
        tabButtons[next].click();
      });
      return tab;
    });
    tabs.append(...tabButtons);
    markCornerGroup(tabs, "row");
    footer.append(tabs);
    dialog.append(top, results, footer);
    document.body.append(dialog);
    searchDialog = dialog;
    dialog.dataset.activeTab = "all";

    input.addEventListener("input", renderSearchResults);
    dialog.addEventListener("click", event => {
      if (event.target === dialog) closeSearchDialog(true);
    });
    dialog.addEventListener("close", () => {
      const restoreFocus = dialog.dataset.restoreFocus !== "false";
      dialog.dataset.restoreFocus = "true";
      if (restoreFocus) searchTrigger?.focus();
    });
    document.addEventListener("keydown", event => {
      if (!(event.ctrlKey || event.metaKey) || event.altKey || event.key.toLocaleLowerCase() !== "k") return;
      event.preventDefault();
      openSearch();
    });
  }

  function openSearch() {
    if (!searchDialog) return;
    if (!searchDialog.open) closeAllPopovers(false);
    searchDialog.dataset.restoreFocus = "true";
    searchDialog.querySelector("#windows-search-input").value = "";
    setSearchTab("all");
    if (!searchDialog.open) searchDialog.showModal();
    renderSearchResults();
    searchDialog.querySelector("#windows-search-input").focus();
  }

  function closeSearchDialog(restoreFocus = false) {
    if (!searchDialog?.open) return;
    searchDialog.dataset.restoreFocus = String(restoreFocus);
    searchDialog.close();
  }

  function setSearchTab(value) {
    if (!searchDialog) return;
    searchDialog.dataset.activeTab = value;
    searchDialog.querySelectorAll("[data-search-tab]").forEach(tab => {
      tab.setAttribute("aria-selected", String(tab.dataset.searchTab === value));
    });
    renderSearchResults();
  }

  function getSearchActions() {
    return [
      {
        title: "Novo chat",
        detail: "Começar uma conversa",
        icon: "chat",
        keywords: "novo chat conversa mensagem",
        run: () => window.aivynWindows?.newChat?.()
      },
      {
        title: "Agentes",
        detail: "Abrir seus agentes e rascunhos",
        icon: "agent",
        keywords: "agente agents",
        run: () => { location.hash = "agents"; }
      },
      {
        title: "Plugins",
        detail: "Ainda não disponíveis no app",
        icon: "plugin",
        keywords: "plugin plugins integração",
        run: () => showToast("Plugins ainda não estão disponíveis no app.")
      },
      {
        title: "Memória",
        detail: "Ver lembranças confirmadas",
        icon: "history",
        keywords: "memória lembranças",
        run: () => { location.hash = "memory"; }
      },
      {
        title: "Dispositivos",
        detail: "Ver computadores conectados",
        icon: "target",
        keywords: "pc computador dispositivo conexão",
        run: () => { location.hash = "devices"; }
      },
      {
        title: "Configurações",
        detail: "Abrir conta e configurações",
        icon: "reset",
        keywords: "configurações conta perfil",
        run: () => { location.hash = "settings"; }
      },
      {
        title: "Projetos",
        detail: "Ver a seção de projetos",
        icon: "folder",
        keywords: "projeto projetos pasta diretório",
        run: () => document.querySelector(".windows-sidebar-projects")?.scrollIntoView({ block: "nearest" })
      }
    ];
  }

  function getSearchChats(query) {
    const normalized = query.toLocaleLowerCase("pt-BR");
    return [...(sidebarConversationList?.querySelectorAll(".conversation-open[data-conversation-id]") || [])]
      .map(button => {
        const title = button.querySelector("strong")?.textContent?.trim() || "Conversa";
        const detail = button.querySelector("small")?.textContent?.trim() || "Conversa recente";
        return {
          title,
          detail,
          icon: "chat",
          keywords: `${title} ${detail}`,
          run: () => button.click()
        };
      })
      .filter(item => !normalized || `${item.title} ${item.detail}`.toLocaleLowerCase("pt-BR").includes(normalized));
  }

  function getSearchTextResults(query) {
    if (!query) return [];
    const normalized = query.toLocaleLowerCase("pt-BR");
    return [...document.querySelectorAll("#chat-messages .chat-message")]
      .map((message, index) => {
        const content = message.querySelector(".message-content")?.textContent?.trim() || "";
        const matchAt = content.toLocaleLowerCase("pt-BR").indexOf(normalized);
        if (matchAt < 0) return null;
        const start = Math.max(0, matchAt - 42);
        const end = Math.min(content.length, matchAt + query.length + 68);
        const excerpt = `${start > 0 ? "…" : ""}${content.slice(start, end)}${end < content.length ? "…" : ""}`;
        return {
          title: message.classList.contains("user") ? "Você" : "Vyn",
          detail: excerpt,
          icon: "history",
          keywords: content,
          run: () => {
            location.hash = "home";
            window.requestAnimationFrame(() => message.scrollIntoView({ block: "center", behavior: "smooth" }));
          },
          index
        };
      })
      .filter(Boolean)
      .slice(0, 8);
  }

  function getSearchPeople(query) {
    const name = document.getElementById("account-name")?.textContent?.trim() || "Minha conta";
    const email = document.getElementById("settings-email")?.textContent?.trim() || "";
    const normalized = query.toLocaleLowerCase("pt-BR");
    const detail = email && email !== "—" ? email : "Conta AIvyn";
    if (normalized && !`${name} ${detail}`.toLocaleLowerCase("pt-BR").includes(normalized)) return [];
    return [{ title: name, detail, icon: "person", keywords: `${name} ${detail}`, run: () => { location.hash = "settings"; } }];
  }

  function makeSearchResult(item) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "windows-search-result";
    button.setAttribute("aria-label", `${item.title}. ${item.detail}`);
    const icon = document.createElement("span");
    icon.className = "windows-search-result-icon";
    icon.innerHTML = icons[item.icon] || icons.chat;
    const copy = document.createElement("span");
    copy.className = "windows-search-result-copy";
    const title = document.createElement("strong");
    title.textContent = item.title;
    const detail = document.createElement("small");
    detail.textContent = item.detail;
    copy.append(title, detail);
    button.append(icon, copy);
    button.addEventListener("click", () => {
      closeSearchDialog(false);
      window.requestAnimationFrame(() => item.run?.());
    });
    return button;
  }

  function appendSearchGroup(results, label, items) {
    if (!items.length) return;
    const heading = document.createElement("h2");
    heading.className = "windows-search-group-title";
    heading.textContent = label;
    results.append(heading);
    items.slice(0, 8).forEach(item => results.append(makeSearchResult(item)));
  }

  function showSearchEmpty(results, message) {
    const empty = document.createElement("p");
    empty.className = "windows-search-empty";
    empty.textContent = message;
    results.append(empty);
  }

  function renderSearchResults() {
    if (!searchDialog) return;
    const results = searchDialog.querySelector("#windows-search-results");
    const query = searchDialog.querySelector("#windows-search-input").value.trim();
    const tab = searchDialog.dataset.activeTab || "all";
    const chats = getSearchChats(query);
    const actions = getSearchActions().filter(item => !query || `${item.title} ${item.detail} ${item.keywords}`.toLocaleLowerCase("pt-BR").includes(query.toLocaleLowerCase("pt-BR")));
    const textResults = getSearchTextResults(query);
    const people = getSearchPeople(query);
    results.replaceChildren();

    if (tab === "all") {
      if (!query) {
        appendSearchGroup(results, "Ações rápidas", actions.slice(0, 3));
        appendSearchGroup(results, "Recentes", chats);
        if (!actions.length && !chats.length) showSearchEmpty(results, "Comece um chat ou digite para pesquisar.");
        return;
      }
      appendSearchGroup(results, "Chats", chats);
      appendSearchGroup(results, "Ações", actions);
      appendSearchGroup(results, "Texto nesta conversa", textResults);
      appendSearchGroup(results, "Pessoas", people);
      if (!chats.length && !actions.length && !textResults.length && !people.length) showSearchEmpty(results, "Nenhum resultado para esta pesquisa.");
      return;
    }
    if (tab === "chats") {
      appendSearchGroup(results, "Chats", chats);
      if (!chats.length) showSearchEmpty(results, query ? "Nenhum chat corresponde a esta pesquisa." : "Nenhuma conversa recente.");
      return;
    }
    if (tab === "actions") {
      appendSearchGroup(results, "Ações", actions);
      if (!actions.length) showSearchEmpty(results, "Nenhuma ação corresponde a esta pesquisa.");
      return;
    }
    if (tab === "files") {
      showSearchEmpty(results, "O app ainda não pesquisa arquivos ou pastas locais.");
      return;
    }
    if (tab === "text") {
      appendSearchGroup(results, "Texto nesta conversa", textResults);
      if (!query) showSearchEmpty(results, "Digite uma palavra para procurar na conversa aberta.");
      else if (!textResults.length) showSearchEmpty(results, "Nenhum trecho encontrado nesta conversa.");
      return;
    }
    appendSearchGroup(results, "Pessoas", people);
    if (!people.length) showSearchEmpty(results, "Nenhuma pessoa corresponde a esta pesquisa.");
  }

  function addChatSpinner(button) {
    if (button.querySelector(".windows-chat-spinner")) return;
    const spinner = document.createElement("span");
    spinner.className = "windows-chat-spinner";
    spinner.setAttribute("role", "status");
    spinner.setAttribute("aria-label", "Resposta em andamento");
    button.setAttribute("aria-busy", "true");
    button.append(spinner);
  }

  function updateSidebarChatProgress() {
    const list = sidebarConversationList;
    const send = document.getElementById("chat-send");
    if (!list || !send) return;
    const sending = send.classList.contains("is-loading");
    list.querySelectorAll(".conversation-open").forEach(button => {
      const spinner = button.querySelector(".windows-chat-spinner");
      if (!sending && spinner) spinner.remove();
      if (!sending) button.removeAttribute("aria-busy");
    });
    const pending = list.querySelector("[data-pending-chat]");
    if (!sending) {
      pending?.remove();
      return;
    }

    const active = [...list.querySelectorAll(".conversation-open[data-conversation-id]")]
      .find(button => button.getAttribute("aria-current") === "true");
    if (active) {
      pending?.remove();
      addChatSpinner(active);
      return;
    }

    if (pending) {
      addChatSpinner(pending.querySelector(".conversation-open"));
      return;
    }
    const row = document.createElement("article");
    row.className = "conversation-row windows-pending-chat-row";
    row.dataset.pendingChat = "true";
    const button = document.createElement("button");
    button.type = "button";
    button.className = "conversation-open";
    button.setAttribute("aria-current", "true");
    button.setAttribute("aria-label", "Conversa em andamento");
    const title = document.createElement("strong");
    title.textContent = "Nova conversa";
    button.append(title);
    button.addEventListener("click", () => {
      location.hash = "home";
      document.getElementById("chat-input")?.focus();
    });
    row.append(button);
    list.prepend(row);
    addChatSpinner(button);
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
    title.textContent = "Nova conversa";
    left.append(title);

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
    markCornerGroup(right, "row");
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
    const attach = makeOption("Anexar arquivo", "Até 256 arquivos · ficam neste computador", "attach");
    attach.dataset.attachFile = "true";
    attach.addEventListener("click", () => {
      closeAllPopovers(false);
      selectChatFiles();
    });
    const goal = makeOption("Definir meta", "Ainda não disponível.", "target", { disabled: true });
    popover.append(heading, attach, goal);
    return popover;
  }

  function createApprovalPopover() {
    const popover = createPopover("windows-approval-popover", "Preferência de aprovação");
    popover.id = "windows-approval-popover";
    const heading = document.createElement("div");
    heading.className = "windows-approval-heading";
    heading.textContent = "Como as ações da Vyn devem ser aprovadas?";
    const group = document.createElement("div");
    group.className = "windows-approval-options";
    group.setAttribute("role", "radiogroup");
    group.setAttribute("aria-label", "Nível de aprovação");
    const modes = [
      { value: "request", title: "Solicitar aprovação", description: "Pedir confirmação antes de cada acesso local." },
      { value: "approve", title: "Aprovar por mim", description: "Leituras simples seguem; dados sensíveis e mudanças ainda pedem confirmação." },
      { value: "full", title: "Acesso completo", description: "Executar as ações locais disponíveis sem pedir aprovação a cada etapa." }
    ];
    const options = modes.map(mode => {
      const option = makeOption(mode.title, mode.description, "approval", {
        selected: preferences.approval === mode.value
      });
      option.setAttribute("role", "radio");
      option.setAttribute("aria-checked", String(preferences.approval === mode.value));
      option.removeAttribute("aria-selected");
      option.dataset.approvalMode = mode.value;
      option.addEventListener("click", () => {
        if (mode.value === "full") {
          openFullAccessConfirmation();
          return;
        }
        setApprovalMode(mode.value);
      });
      return option;
    });
    group.append(...options);
    group.addEventListener("keydown", event => {
      const currentIndex = options.indexOf(event.target.closest('[role="radio"]'));
      if (currentIndex < 0) return;
      let nextIndex = currentIndex;
      if (event.key === "ArrowDown" || event.key === "ArrowRight") nextIndex = (currentIndex + 1) % options.length;
      else if (event.key === "ArrowUp" || event.key === "ArrowLeft") nextIndex = (currentIndex - 1 + options.length) % options.length;
      else if (event.key === "Home") nextIndex = 0;
      else if (event.key === "End") nextIndex = options.length - 1;
      else return;
      event.preventDefault();
      options[nextIndex].focus();
      options[nextIndex].click();
    });
    popover.append(heading, group);
    return popover;
  }

  function setApprovalMode(mode) {
    if (mode === "full") {
      openFullAccessConfirmation();
      return;
    }
    requestProjectHost("permissions.set-mode", { mode }).then(() => {
      preferences.approval = mode;
      savePreferences();
      syncApprovalControls();
    }).catch(error => showToast(error.message || "Não foi possível atualizar a aprovação local."));
  }

  function restoreApprovalMode() {
    const savedMode = preferences.approval === "approve" ? "approve" : "request";
    requestProjectHost("permissions.get-mode").then(current => {
      const mode = current.mode === "full" ? "full" : savedMode;
      const update = current.mode === mode || mode === "full"
        ? Promise.resolve()
        : requestProjectHost("permissions.set-mode", { mode });
      return update.then(() => {
        preferences.approval = mode;
        savePreferences();
        syncApprovalControls();
      });
    }).catch(error => {
      preferences.approval = savedMode;
      savePreferences();
      syncApprovalControls();
      showToast(error.message || "Não foi possível restaurar a preferência de aprovação.");
    });
  }

  function openFullAccessConfirmation() {
    closeAllPopovers(false);
    requestProjectHost("permissions.request-full-access", {}).then(result => {
      if (result.approved !== true) return;
      preferences.approval = "full";
      savePreferences();
      syncApprovalControls();
    }).catch(error => showToast(error.message || "O acesso completo não foi ativado."));
  }

  function createModelPopover() {
    const popover = createPopover("windows-model-popover", "Modelo e profundidade");
    popover.id = "windows-model-popover";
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
    markCornerGroup(toolbar, "row");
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
    picker.addEventListener("keydown", event => {
      if (event.key === "Escape") {
        event.preventDefault();
        closePopover(popover, true);
        return;
      }
      const currentIndex = options.indexOf(event.target.closest('[role="option"]'));
      if (currentIndex < 0) return;
      let nextIndex = currentIndex;
      if (event.key === "ArrowDown" || event.key === "ArrowRight") nextIndex = (currentIndex + 1) % options.length;
      else if (event.key === "ArrowUp" || event.key === "ArrowLeft") nextIndex = (currentIndex - 1 + options.length) % options.length;
      else if (event.key === "Home") nextIndex = 0;
      else if (event.key === "End") nextIndex = options.length - 1;
      else return;
      event.preventDefault();
      options[nextIndex].focus();
    });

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

  function getWindowsChatPrompt(now = new Date()) {
    const month = now.getMonth();
    const day = now.getDate();
    if (month === 11 && (day === 24 || day === 25)) return "É Natal. O que ainda falta resolver?";
    if (month === 11 && day === 31) return "O que falta resolver antes da virada?";
    if (month === 0 && day === 1) return "Começo de ano. O que vamos colocar em ordem?";

    const hour = now.getHours();
    const prompts = hour < 5
      ? ["Ainda na ativa? O que falta resolver?", "Virou madrugada. O que vamos adiantar?", "O que precisa ficar pronto antes de encerrar?"]
      : hour < 12
        ? ["O que vamos adiantar hoje?", "Qual é a prioridade de hoje?", "O que precisa sair do caminho hoje?"]
        : hour < 18
          ? ["O que ainda dá pra encaminhar agora?", "Qual é a próxima tarefa da lista?", "Tem algo que você quer deixar pronto hoje?"]
          : ["O que falta fechar hoje?", "Ainda dá tempo de deixar algo pronto. O que é?", "Vamos tirar mais uma tarefa da frente?"];
    const localDay = Math.floor(Date.UTC(now.getFullYear(), month, day) / 86_400_000);
    return prompts[localDay % prompts.length];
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
    createWorkContext(composer);
    const attachmentList = document.createElement("div");
    attachmentList.className = "windows-chat-attachment-list";
    attachmentList.setAttribute("aria-live", "polite");
    attachmentList.hidden = true;
    composer.append(attachmentList);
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
    approval.setAttribute("aria-controls", "windows-approval-popover");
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
    model.setAttribute("aria-controls", "windows-model-popover");
    model.innerHTML = `<strong class="windows-model-current">Padrão</strong><small class="windows-model-reasoning-current">${reasoningLabels[preferences.reasoning]}</small>`;
    const modelPopover = createModelPopover();
    model.addEventListener("click", () => togglePopover(model, modelPopover));
    modelGroup.append(model, modelPopover);
    leading.append(approvalGroup);
    markCornerGroup(leading, "row");
    send.classList.add("windows-icon-button", "windows-send-button");
    send.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12h15M13 5l7 7-7 7"/></svg>';
    send.setAttribute("aria-label", "Enviar mensagem");
    trailing.append(modelGroup, send);
    markCornerGroup(trailing, "row");
    footer.append(leading, trailing);
    composer.append(footer);
    form.replaceChildren(composer);
    input.placeholder = "Me passa o que precisa ser feito…";
    form.dataset.windowsReady = "true";

    const messages = document.getElementById("chat-messages");
    const syncEmptyPrompt = () => {
      const empty = messages?.querySelector(".chat-empty");
      if (empty) {
        const prompt = getWindowsChatPrompt();
        if (empty.textContent !== prompt) empty.textContent = prompt;
      }
    };
    syncEmptyPrompt();
    if (messages && messages.dataset.windowsPromptObserver !== "true") {
      messages.dataset.windowsPromptObserver = "true";
      new MutationObserver(syncEmptyPrompt).observe(messages, { childList: true, subtree: true });
    }
    syncApprovalControls();
    syncModelControls();
    const range = form.querySelector(".windows-effort-range");
    if (range) syncReasoningControl(range);
    installChatFileDrop(document.querySelector(".chat-card"), attachmentList);
  }

  function installChatFileDrop(card, list) {
    if (!card || card.dataset.windowsFileDropReady === "true") return;
    card.dataset.windowsFileDropReady = "true";
    const input = document.createElement("input");
    input.type = "file";
    input.multiple = true;
    input.className = "windows-file-input";
    input.hidden = true;
    input.setAttribute("aria-label", "Selecionar arquivos para anexar");
    input.addEventListener("change", async () => {
      await addPendingFiles(input.files, list);
      input.value = "";
    });
    card.append(input);
    card.addEventListener("dragenter", event => {
      if (!hasFiles(event.dataTransfer)) return;
      event.preventDefault();
      fileDropDepth += 1;
      card.classList.add("is-file-drop-active");
    });
    card.addEventListener("dragover", event => {
      if (!hasFiles(event.dataTransfer)) return;
      event.preventDefault();
      if (event.dataTransfer) event.dataTransfer.dropEffect = "copy";
    });
    card.addEventListener("dragleave", event => {
      if (!hasFiles(event.dataTransfer)) return;
      event.preventDefault();
      fileDropDepth = Math.max(0, fileDropDepth - 1);
      if (fileDropDepth === 0) card.classList.remove("is-file-drop-active");
    });
    card.addEventListener("drop", async event => {
      if (!hasFiles(event.dataTransfer)) return;
      event.preventDefault();
      fileDropDepth = 0;
      card.classList.remove("is-file-drop-active");
      await addPendingFiles(event.dataTransfer.files, list);
    });
  }

  function hasFiles(dataTransfer) {
    return Boolean(dataTransfer && [...(dataTransfer.types || [])].includes("Files"));
  }

  async function addPendingFiles(fileList, list) {
    const files = [...(fileList || [])];
    const maxFiles = 256;
    const remaining = maxFiles - pendingAttachments.length;
    if (remaining <= 0) {
      showToast("O limite local é 256 arquivos por mensagem.");
      return;
    }
    const accepted = files.slice(0, remaining);
    for (const file of accepted) {
      const attachment = {
        name: file.name.replace(/[\\/]/g, "_").slice(0, 180),
        media_type: file.type || "application/octet-stream",
        size_bytes: file.size,
        local_file: file,
        is_text: isReadableTextFile(file),
        is_archive: file.name.toLowerCase().endsWith(".zip")
      };
      pendingAttachments.push(attachment);
    }
    renderPendingAttachments(list);
    if (files.length > remaining) showToast("Alguns arquivos ficaram de fora: o limite é 8 por mensagem.");
  }

  function isReadableTextFile(file) {
    if (!file?.name) return false;
    const extension = file.name.split(".").at(-1)?.toLowerCase() || "";
    const allowed = new Set(["txt", "md", "markdown", "csv", "json", "xml", "html", "css", "js", "mjs", "ts", "tsx", "jsx", "py", "cs", "java", "go", "rs", "yaml", "yml", "toml", "sql", "log", "sh", "ps1", "ini"]);
    return file.type.startsWith("text/") || allowed.has(extension);
  }

  function renderPendingAttachments(list) {
    if (!list) return;
    list.replaceChildren();
    list.hidden = pendingAttachments.length === 0;
    pendingAttachments.forEach((attachment, index) => {
      const chip = createAttachmentChip(attachment);
      const remove = makeIconButton(`Remover ${attachment.name}`, "close", "windows-chat-attachment-remove");
      remove.addEventListener("click", () => {
        pendingAttachments.splice(index, 1);
        renderPendingAttachments(list);
      });
      chip.append(remove);
      if (attachment.is_archive) chip.append(createExtractArchiveButton(attachment));
      list.append(chip);
    });
  }

  function createAttachmentChip(attachment) {
    const chip = document.createElement("span");
    chip.className = "windows-chat-attachment";
    chip.title = `${attachment.name} · ${formatFileSize(attachment.size_bytes)}`;
    chip.insertAdjacentHTML("afterbegin", icons.file);
    const name = document.createElement("span");
    name.className = "windows-chat-attachment-name";
    name.textContent = attachment.name;
    chip.append(name);
    return chip;
  }

  function formatFileSize(value) {
    const size = Number(value) || 0;
    if (size < 1024) return `${size} B`;
    if (size < 1024 * 1024) return `${(size / 1024).toLocaleString("pt-BR", { maximumFractionDigits: 1 })} KB`;
    return `${(size / (1024 * 1024)).toLocaleString("pt-BR", { maximumFractionDigits: 1 })} MB`;
  }

  function consumePendingAttachments() {
    const attachments = pendingAttachments;
    pendingAttachments = [];
    renderPendingAttachments(document.querySelector(".windows-chat-attachment-list"));
    return attachments;
  }

  function peekPendingAttachments() {
    return [...pendingAttachments];
  }

  async function selectChatFiles() {
    if (!window.chrome?.webview) {
      document.querySelector(".windows-file-input")?.click();
      return;
    }
    try {
      const response = await requestProjectHost("files.pick");
      const remaining = Math.max(0, 8 - pendingAttachments.length);
      const files = Array.isArray(response.files) ? response.files.slice(0, remaining) : [];
      files.forEach(file => pendingAttachments.push({
        name: String(file.name || "Arquivo local").slice(0, 180),
        media_type: file.mediaType || "application/octet-stream",
        size_bytes: Number(file.sizeBytes) || 0,
        local_handle: String(file.id || ""),
        is_text: file.isText === true,
        is_archive: file.isArchive === true
      }));
      renderPendingAttachments(document.querySelector(".windows-chat-attachment-list"));
      if (Array.isArray(response.files) && response.files.length > remaining) showToast("Você pode usar até 8 arquivos por mensagem neste app.");
    } catch (error) {
      showToast(error.message || "Não foi possível selecionar os arquivos.");
    }
  }

  function createExtractArchiveButton(attachment) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "windows-attachment-local-action";
    button.textContent = "Extrair localmente";
    button.setAttribute("aria-label", `Extrair ${attachment.name} no projeto`);
    button.addEventListener("click", async event => {
      event.stopPropagation();
      if (!attachment.local_handle) {
        showToast("Para extrair um ZIP, use Anexar arquivo e selecione o pacote no Windows.");
        return;
      }
      const projectId = activeWorkProjectId;
      const conversationId = currentConversationId();
      if (!projectId && !conversationId) {
        showToast("Envie a primeira mensagem para criar o workspace local desta conversa.");
        return;
      }
      try {
        const result = await requestProjectHost("archives.extract", {
          fileId: attachment.local_handle,
          projectId: projectId || "",
          conversationId: conversationId || ""
        });
        showToast(`Extração local concluída: ${result.fileCount} arquivos em ${result.workspaceLabel || "workspace local"}.`);
      } catch (error) {
        showToast(error.message || "Não foi possível extrair o ZIP.");
      }
    });
    return button;
  }

  async function prepareLocalAttachmentContext(message, attachments) {
    const readable = attachments.filter(attachment => attachment.is_text || isReadableTextFile(attachment.local_file));
    if (!readable.length) return { message, attachments, localContextApproved: false };

    if (readable.some(attachment => !attachment.local_handle)) {
      const choice = await showLocalReadConfirmation(readable);
      if (choice === "cancel") return null;
      if (choice === "skip") return { message, attachments, localContextApproved: false };
    }

    const sections = [];
    let remaining = 24_000;
    for (const attachment of readable) {
      if (remaining <= 0) break;
      try {
        let source = "";
        let truncated = false;
        if (attachment.local_handle) {
          const result = await requestProjectHost("files.read-text", { fileId: attachment.local_handle });
          source = String(result.content || "");
          truncated = result.truncated === true;
        } else if (attachment.local_file instanceof File) {
          const file = attachment.local_file;
          if (file.size > 2 * 1024 * 1024) {
            source = await file.slice(0, 256 * 1024).text();
            truncated = true;
          } else {
            source = await file.text();
          }
        }
        const clipped = source.slice(0, remaining);
        if (clipped.trim()) {
          const marker = truncated || clipped.length < source.length ? "\n[trecho local parcial]" : "";
          const section = `Trecho local ${sections.length + 1}:\n${clipped}${marker}`;
          sections.push(section);
          remaining = Math.max(0, remaining - section.length - 2);
        }
      } catch (error) {
        showToast(`${attachment.name}: ${error.message || "não foi possível ler localmente."}`);
      }
    }
    if (!sections.length) {
      showToast("Os arquivos continuam neste computador. Nenhum conteúdo foi enviado.");
      return { message, attachments, localContextApproved: false };
    }

    const reviewed = await reviewLocalContext(message, sections.join("\n\n"));
    if (reviewed === null) return null;
    return { message: reviewed.message, attachments, localContextApproved: reviewed.approved };
  }

  function showLocalReadConfirmation(attachments) {
    return new Promise(resolve => {
      const dialog = document.createElement("dialog");
      dialog.className = "windows-confirmation-dialog windows-local-read-dialog";
      const title = document.createElement("h2");
      title.textContent = "Ler arquivos neste computador?";
      const copy = document.createElement("p");
      copy.textContent = `Vyn vai ler localmente ${attachments.length} arquivo${attachments.length === 1 ? "" : "s"}. Nada será enviado ao modelo até você revisar o trecho e confirmar.`;
      const names = document.createElement("ul");
      names.className = "windows-local-file-names";
      attachments.forEach(attachment => {
        const item = document.createElement("li");
        item.textContent = `${attachment.name} · ${formatFileSize(attachment.size_bytes)}`;
        names.append(item);
      });
      const actions = document.createElement("div");
      actions.className = "windows-confirmation-actions";
      const cancel = document.createElement("button");
      cancel.type = "button";
      cancel.className = "windows-confirmation-cancel";
      cancel.textContent = "Cancelar";
      cancel.addEventListener("click", () => dialog.close("cancel"));
      const skip = document.createElement("button");
      skip.type = "button";
      skip.className = "windows-confirmation-cancel";
      skip.textContent = "Enviar sem ler";
      skip.addEventListener("click", () => dialog.close("skip"));
      const read = document.createElement("button");
      read.type = "button";
      read.className = "windows-confirmation-confirm";
      read.textContent = "Ler no computador";
      read.addEventListener("click", () => dialog.close("read"));
      actions.append(cancel, skip, read);
      markCornerGroup(actions, "row");
      dialog.append(title, copy, names, actions);
      document.body.append(dialog);
      dialog.addEventListener("close", () => {
        const choice = dialog.returnValue || "cancel";
        dialog.remove();
        resolve(choice);
      }, { once: true });
      dialog.showModal();
    });
  }

  function reviewLocalContext(message, context) {
    return new Promise(resolve => {
      const dialog = document.createElement("dialog");
      dialog.className = "windows-confirmation-dialog windows-context-review-dialog";
      const title = document.createElement("h2");
      title.textContent = "Revisar o trecho que será enviado";
      const copy = document.createElement("p");
      copy.textContent = "O arquivo original fica neste computador. Somente o texto abaixo será enviado para gerar a resposta.";
      const label = document.createElement("label");
      label.className = "windows-context-review-label";
      label.textContent = "Trecho compartilhado";
      const textarea = document.createElement("textarea");
      textarea.className = "windows-context-review-textarea";
      textarea.value = context;
      textarea.maxLength = 24_000;
      label.append(textarea);
      const actions = document.createElement("div");
      actions.className = "windows-confirmation-actions";
      const cancel = document.createElement("button");
      cancel.type = "button";
      cancel.className = "windows-confirmation-cancel";
      cancel.textContent = "Cancelar";
      cancel.addEventListener("click", () => dialog.close("cancel"));
      const without = document.createElement("button");
      without.type = "button";
      without.className = "windows-confirmation-cancel";
      without.textContent = "Enviar sem trecho";
      without.addEventListener("click", () => dialog.close("without"));
      const share = document.createElement("button");
      share.type = "button";
      share.className = "windows-confirmation-confirm";
      share.textContent = "Enviar este trecho";
      share.addEventListener("click", () => dialog.close("share"));
      actions.append(cancel, without, share);
      markCornerGroup(actions, "row");
      dialog.append(title, copy, label, actions);
      document.body.append(dialog);
      dialog.addEventListener("close", () => {
        const choice = dialog.returnValue || "cancel";
        const reviewedText = textarea.value.trim();
        dialog.remove();
        if (choice === "share" && reviewedText) {
          resolve({ message: `${message}\n\n[Contexto local compartilhado após confirmação]\n${reviewedText}`.trim(), approved: true });
        } else if (choice === "without") {
          resolve({ message, approved: false });
        } else {
          resolve(null);
        }
      }, { once: true });
      dialog.showModal();
      textarea.focus();
    });
  }

  function rememberLocalAttachments(messageId, attachments) {
    if (!messageId || !attachments.length) return;
    try {
      const stored = JSON.parse(localStorage.getItem(localAttachmentMetadataKey) || "{}");
      stored[messageId] = attachments.map(attachment => ({
        name: attachment.name,
        media_type: attachment.media_type,
        size_bytes: attachment.size_bytes,
        is_text: attachment.is_text === true,
        is_archive: attachment.is_archive === true
      }));
      localStorage.setItem(localAttachmentMetadataKey, JSON.stringify(stored));
      localAttachmentHandles.set(messageId, attachments.map(attachment => ({ ...attachment, local_file: undefined })));
    } catch {
      showToast("Os nomes dos anexos ficam visíveis até fechar o app.");
    }
  }

  const localAttachmentHandles = new Map();

  function mergeLocalAttachments(messages) {
    if (!Array.isArray(messages)) return messages;
    let stored = {};
    try { stored = JSON.parse(localStorage.getItem(localAttachmentMetadataKey) || "{}"); } catch { stored = {}; }
    return messages.map(message => {
      const local = localAttachmentHandles.get(message.message_id) || stored[message.message_id] || [];
      if (!Array.isArray(local) || !local.length) return message;
      return { ...message, attachments: local };
    });
  }

  function syncApprovalControls() {
    const selected = document.querySelector(`[data-approval-mode="${preferences.approval}"]`);
    document.querySelectorAll("[data-approval-mode]").forEach(option => {
      const isSelected = option === selected;
      option.setAttribute("aria-checked", String(isSelected));
      option.tabIndex = isSelected ? 0 : -1;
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
    trigger.setAttribute("aria-expanded", "true");
    popover._trigger = trigger;
    showPopover(trigger, popover);
    const range = popover.querySelector(".windows-effort-range");
    if (range) syncReasoningControl(range);
    const first = popover.querySelector('[aria-checked="true"], [aria-selected="true"], button:not(:disabled)');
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
    restorePopover(popover);
  }

  function closeAllPopovers(restoreFocus = false) {
    closeSearchDialog(restoreFocus);
    const open = [...document.querySelectorAll(".windows-popover.is-open")];
    const activeTrigger = open.at(-1)?._trigger;
    open.forEach(popover => closePopover(popover, false));
    syncPopoverLayer();
    if (restoreFocus) activeTrigger?.focus();
  }

  function getPopoverLayer() {
    let layer = document.querySelector(".windows-popover-layer");
    if (!layer) {
      layer = document.createElement("div");
      layer.className = "windows-popover-layer";
      const dismissFromLayer = event => {
        if (event.target !== layer) return;
        event.preventDefault();
        closeAllPopovers();
      };
      layer.addEventListener("pointerdown", dismissFromLayer);
      document.body.append(layer);
    }
    return layer;
  }

  function showPopover(trigger, popover) {
    if (!popover._originParent) {
      popover._originParent = popover.parentElement;
      popover._originNextSibling = popover.nextSibling;
    }
    getPopoverLayer().append(popover);
    popover.classList.add("windows-popover-in-layer", "is-open");
    popover.style.visibility = "hidden";

    const anchor = trigger.getBoundingClientRect();
    const bounds = popover.getBoundingClientRect();
    const margin = 12;
    const alignRight = popover.classList.contains("windows-model-popover");
    let left = alignRight ? anchor.right - bounds.width : anchor.left;
    let top = anchor.top - bounds.height - 9;
    left = Math.max(margin, Math.min(left, window.innerWidth - bounds.width - margin));
    if (top < margin && window.innerHeight - anchor.bottom >= bounds.height + margin * 2) {
      top = anchor.bottom + 9;
    }
    top = Math.max(margin, Math.min(top, window.innerHeight - bounds.height - margin));
    popover.style.left = `${Math.round(left)}px`;
    popover.style.top = `${Math.round(top)}px`;
    popover.style.visibility = "";
  }

  function restorePopover(popover) {
    const parent = popover._originParent;
    const nextSibling = popover._originNextSibling;
    if (parent) {
      parent.insertBefore(popover, nextSibling?.parentNode === parent ? nextSibling : null);
    }
    popover.classList.remove("windows-popover-in-layer");
    popover.style.removeProperty("left");
    popover.style.removeProperty("top");
    popover.style.removeProperty("visibility");
    popover._originParent = null;
    popover._originNextSibling = null;
  }

  function syncPopoverLayer() {
    if (document.querySelector(".windows-popover.is-open")) return;
    document.querySelector(".windows-popover-layer")?.remove();
  }

  function repositionOpenPopovers() {
    document.querySelectorAll(".windows-popover.is-open").forEach(popover => {
      if (popover._trigger) showPopover(popover._trigger, popover);
    });
  }

  function closePopoversOnOutsideClick() {
    if (document.body.dataset.windowsOutsideClose === "true") return;
    document.body.dataset.windowsOutsideClose = "true";
    const dismissOnFocusOutside = event => {
      const path = event.composedPath?.() || [event.target];
      const insidePopoverOrTrigger = path.some(target =>
        target instanceof Element && target.matches(".windows-popover, .windows-search-dialog, [aria-haspopup='dialog']")
      );
      if (insidePopoverOrTrigger) return;
      closeAllPopovers();
    };
    window.addEventListener("focusin", dismissOnFocusOutside, true);
    window.addEventListener("resize", repositionOpenPopovers, { passive: true });
    document.addEventListener("scroll", repositionOpenPopovers, true);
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
    trigger?.setAttribute("aria-label", next ? "Minimizar navegador" : "Mostrar navegador");
    if (trigger) trigger.title = next ? "Minimizar navegador" : "Mostrar navegador";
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
    setAppUpdateAvailable(available) {
      const indicator = document.getElementById("app-update-indicator");
      if (!indicator) return false;
      indicator.hidden = !available;
      return Boolean(available);
    },
    newChat() {
      document.getElementById("new-conversation")?.click();
    },
    openSearch() {
      openSearch();
    },
    closeAllPopovers,
    setBrowserPanelOpen,
    showToast,
    shareConversation,
    getConversationTitle: conversationTitle,
    markConversationRead,
    setCurrentConversation,
    associateConversationProject,
    getCurrentWorkProjectId() {
      return activeWorkProjectId && projectRecords.some(project => project.id === activeWorkProjectId) ? activeWorkProjectId : null;
    },
    peekPendingAttachments,
    consumePendingAttachments,
    prepareLocalAttachmentContext,
    rememberLocalAttachments,
    mergeLocalAttachments,
    renderMessageAttachments(container, attachments) {
      if (!container || !Array.isArray(attachments) || !attachments.length) return;
      const group = document.createElement("div");
      group.className = "windows-message-attachments";
      attachments.forEach(attachment => {
        const chip = createAttachmentChip(attachment);
        if (attachment.is_archive) chip.append(createExtractArchiveButton(attachment));
        group.append(chip);
      });
      container.append(group);
    },
    refreshSidebarConversations: decorateRecentConversations,
    openConversationInNewWindow(conversationId) {
      if (!window.chrome?.webview || !conversationId) return false;
      window.chrome.webview.postMessage({ type: "conversation.open-window", conversationId });
      return true;
    }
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
