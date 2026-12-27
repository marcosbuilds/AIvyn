(() => {
  const menu = document.getElementById("workspace-menu-toggle");
  const panel = document.getElementById("workspace-sidebar-panel");
  const scrim = document.getElementById("workspace-sidebar-scrim");
  const recentToggle = document.getElementById("sidebar-recent-toggle");
  const recentContent = document.getElementById("sidebar-recent-content");
  const searchToggle = document.getElementById("sidebar-search-toggle");
  const search = document.getElementById("sidebar-search");
  const searchInput = document.getElementById("sidebar-search-input");
  const conversations = document.getElementById("conversation-list");
  const newChat = document.getElementById("sidebar-new-chat");

  if (!menu || !panel || !scrim) return;

  const isCompact = () => window.matchMedia("(max-width: 760px)").matches;
  const closeMenu = ({ returnFocus = false } = {}) => {
    document.body.classList.remove("workspace-menu-open");
    menu.setAttribute("aria-expanded", "false");
    menu.setAttribute("aria-label", "Abrir menu");
    scrim.hidden = true;
    if (returnFocus && isCompact()) menu.focus();
  };
  const openMenu = () => {
    document.body.classList.add("workspace-menu-open");
    menu.setAttribute("aria-expanded", "true");
    menu.setAttribute("aria-label", "Fechar menu");
    scrim.hidden = false;
  };

  menu.addEventListener("click", () => menu.getAttribute("aria-expanded") === "true" ? closeMenu({ returnFocus: true }) : openMenu());
  scrim.addEventListener("click", () => closeMenu({ returnFocus: true }));
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && document.body.classList.contains("workspace-menu-open")) closeMenu({ returnFocus: true });
  });
  panel.addEventListener("click", event => {
    if (event.target.closest("[data-route], .conversation-open")) closeMenu();
  });
  window.addEventListener("resize", () => { if (!isCompact()) closeMenu(); });

  newChat?.addEventListener("click", () => {
    document.getElementById("new-conversation")?.click();
    closeMenu();
  });

  recentToggle?.addEventListener("click", () => {
    const expanded = recentToggle.getAttribute("aria-expanded") !== "true";
    recentToggle.setAttribute("aria-expanded", String(expanded));
    recentContent.hidden = !expanded;
  });

  searchToggle?.addEventListener("click", () => {
    if (isCompact() && !document.body.classList.contains("workspace-menu-open")) openMenu();
    const show = search.hidden;
    search.hidden = !show;
    searchToggle.setAttribute("aria-expanded", String(show));
    if (show) searchInput.focus();
    else {
      searchInput.value = "";
      searchInput.dispatchEvent(new Event("input", { bubbles: true }));
    }
  });
  searchInput?.addEventListener("input", () => {
    const query = searchInput.value.trim().toLocaleLowerCase("pt-BR");
    conversations?.querySelectorAll(".conversation-row").forEach(row => {
      row.hidden = !row.querySelector(".conversation-open")?.innerText.toLocaleLowerCase("pt-BR").includes(query);
    });
  });

  const messages = document.getElementById("chat-messages");
  const chatPrompt = () => {
    const now = new Date();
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
  };
  const syncChatPrompt = () => {
    const empty = messages?.querySelector(".chat-empty");
    if (empty) empty.textContent = chatPrompt();
  };
  syncChatPrompt();
  if (messages) new MutationObserver(syncChatPrompt).observe(messages, { childList: true, subtree: true });
})();
