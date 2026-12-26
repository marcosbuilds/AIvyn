const itemKey = "aivyn.library.items.v1";
const databaseName = "aivyn-local-library";
const typeLabels = { note: "Nota", image: "Imagem", document: "Documento", sheet: "Planilha", presentation: "Apresentação", folder: "Pasta", pdf: "PDF", file: "Arquivo" };
let initialized = false;
let dialog;
let state = { items: [], tab: "suggestions", query: "", type: "", source: "", trash: false, folderId: null, list: false };
let databasePromise;
let objectUrls = new Set();

function loadItems() {
  try {
    const items = JSON.parse(localStorage.getItem(itemKey) || "[]");
    return Array.isArray(items) ? items.filter(item => item && typeof item.id === "string" && typeof item.name === "string") : [];
  } catch { return []; }
}

function saveItems() {
  localStorage.setItem(itemKey, JSON.stringify(state.items));
}

function database() {
  if (databasePromise) return databasePromise;
  databasePromise = new Promise((resolve, reject) => {
    const request = indexedDB.open(databaseName, 1);
    request.onupgradeneeded = () => {
      if (!request.result.objectStoreNames.contains("files")) request.result.createObjectStore("files", { keyPath: "id" });
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error || new Error("O armazenamento local não está disponível."));
  });
  return databasePromise;
}

async function putFile(id, file) {
  const db = await database();
  await new Promise((resolve, reject) => {
    const transaction = db.transaction("files", "readwrite");
    transaction.objectStore("files").put({ id, blob: file, name: file.name, type: file.type || "application/octet-stream" });
    transaction.oncomplete = resolve;
    transaction.onerror = () => reject(transaction.error || new Error("Não foi possível salvar o arquivo neste computador."));
    transaction.onabort = () => reject(transaction.error || new Error("O armazenamento local foi cancelado."));
  });
}

async function getFile(id) {
  const db = await database();
  return new Promise((resolve, reject) => {
    const request = db.transaction("files", "readonly").objectStore("files").get(id);
    request.onsuccess = () => resolve(request.result || null);
    request.onerror = () => reject(request.error || new Error("Não foi possível abrir o arquivo local."));
  });
}

async function deleteFile(id) {
  if (!id) return;
  const db = await database();
  await new Promise((resolve, reject) => {
    const transaction = db.transaction("files", "readwrite");
    transaction.objectStore("files").delete(id);
    transaction.oncomplete = resolve;
    transaction.onerror = () => reject(transaction.error || new Error("Não foi possível remover o arquivo local."));
  });
}

function persist() {
  saveItems();
  render();
}

function createItem(type, name, options = {}) {
  const now = new Date().toISOString();
  const item = {
    id: crypto.randomUUID(),
    name: String(name || typeLabels[type] || "Novo item").trim().slice(0, 120) || "Novo item",
    type,
    content: options.content || "",
    fileId: options.fileId || null,
    size: Number(options.size) || 0,
    mimeType: options.mimeType || "",
    favorite: false,
    source: options.source || "generated",
    parentId: state.folderId,
    createdAt: now,
    updatedAt: now,
    deletedAt: null
  };
  state.items.unshift(item);
  persist();
  return item;
}

function getVisibleItems() {
  let items = state.items.filter(item => state.trash ? Boolean(item.deletedAt) : !item.deletedAt);
  if (!state.trash) {
    if (state.folderId) items = items.filter(item => item.parentId === state.folderId);
    else if (state.tab === "folders") items = items.filter(item => item.type === "folder");
    else if (state.tab === "favorites") items = items.filter(item => item.favorite);
    else if (state.tab === "images") items = items.filter(item => item.type === "image");
    else if (state.tab === "suggestions") items = items.filter(item => item.type !== "folder").slice(0, 12);
    if (state.type) items = items.filter(item => item.type === state.type || (state.type === "document" && item.type === "file"));
    if (state.source) items = items.filter(item => item.source === state.source);
  }
  if (state.query) {
    const query = state.query.toLocaleLowerCase("pt-BR");
    items = items.filter(item => item.name.toLocaleLowerCase("pt-BR").includes(query));
  }
  return items.sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
}

function createCard(item) {
  const card = document.createElement("article");
  card.className = "library-card";
  card.dataset.type = item.type;
  const top = document.createElement("header");
  top.className = "library-card-header";
  const icon = document.createElement("span");
  icon.className = `library-card-icon is-${item.type}`;
  icon.innerHTML = iconMarkup(item.type);
  const title = document.createElement("span");
  title.className = "library-card-title";
  title.textContent = item.name;
  title.title = item.name;
  top.append(icon, title);
  if (item.favorite) {
    const favorite = document.createElement("span");
    favorite.className = "library-favorite-mark";
    favorite.textContent = "★";
    favorite.setAttribute("aria-label", "Favorito");
    top.append(favorite);
  }

  const preview = document.createElement("button");
  preview.type = "button";
  preview.className = "library-card-preview";
  preview.setAttribute("aria-label", `Abrir ${item.name}`);
  preview.innerHTML = iconMarkup(item.type, true);
  preview.addEventListener("click", () => openItem(item));

  const footer = document.createElement("footer");
  footer.className = "library-card-actions";
  const label = document.createElement("small");
  label.textContent = `${typeLabels[item.type] || "Arquivo"} · ${item.source === "sent" ? "Enviado" : "Local"}`;
  const actions = document.createElement("span");
  actions.className = "library-card-action-buttons";
  actions.dataset.aivynCornerGroup = "row";
  const favoriteButton = document.createElement("button");
  favoriteButton.type = "button";
  favoriteButton.setAttribute("aria-label", item.favorite ? "Remover dos favoritos" : "Adicionar aos favoritos");
  favoriteButton.title = favoriteButton.getAttribute("aria-label");
  favoriteButton.textContent = item.favorite ? "★" : "☆";
  favoriteButton.addEventListener("click", () => {
    item.favorite = !item.favorite;
    item.updatedAt = new Date().toISOString();
    persist();
  });
  const openButton = document.createElement("button");
  openButton.type = "button";
  openButton.textContent = "Abrir";
  openButton.addEventListener("click", () => openItem(item));
  const renameButton = document.createElement("button");
  renameButton.type = "button";
  renameButton.textContent = "Renomear";
  renameButton.addEventListener("click", () => openEditor(item));
  const deleteButton = document.createElement("button");
  deleteButton.type = "button";
  deleteButton.setAttribute("aria-label", state.trash ? `Excluir ${item.name} permanentemente` : `Mover ${item.name} para a lixeira`);
  deleteButton.textContent = state.trash ? "Excluir" : "Lixeira";
  deleteButton.addEventListener("click", () => state.trash ? removePermanently(item) : moveToTrash(item));
  actions.append(favoriteButton, openButton, renameButton, deleteButton);
  actions.querySelectorAll("button").forEach(button => { button.dataset.aivynCornerItem = ""; });
  if (state.trash) {
    const restore = document.createElement("button");
    restore.type = "button";
    restore.textContent = "Restaurar";
    restore.addEventListener("click", () => restoreFromTrash(item));
    actions.append(restore);
    restore.dataset.aivynCornerItem = "";
  }
  footer.append(label, actions);
  card.append(top, preview, footer);

  if (item.type === "image" && item.fileId) {
    getFile(item.fileId).then(file => {
      if (!file || !file.blob.type.startsWith("image/")) return;
      const image = document.createElement("img");
      image.className = "library-card-image";
      image.alt = "";
      image.src = trackObjectUrl(URL.createObjectURL(file.blob));
      preview.replaceChildren(image);
    }).catch(() => {});
  }
  return card;
}

function iconMarkup(type, large = false) {
  if (type === "folder") return '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3.5 7h6l2 2h9v9a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2Z"/><path d="M3.5 9V6a2 2 0 0 1 2-2h4l2 2h7a2 2 0 0 1 2 2v1"/></svg>';
  if (["document", "note", "presentation"].includes(type)) return '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3.5h7l4.5 4.5v11a1.5 1.5 0 0 1-1.5 1.5h-10A1.5 1.5 0 0 1 5.5 19V5A1.5 1.5 0 0 1 7 3.5Z"/><path d="M14 3.8V8h4.2M8.5 12h7M8.5 15.5h7"/></svg>';
  if (type === "sheet") return '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="4" width="16" height="16" rx="2"/><path d="M4 9h16M4 14h16M10 9v11M15 9v11"/></svg>';
  if (type === "pdf") return '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3.5h7l4.5 4.5v11a1.5 1.5 0 0 1-1.5 1.5h-10A1.5 1.5 0 0 1 5.5 19V5A1.5 1.5 0 0 1 7 3.5Z"/><path d="M14 3.8V8h4.2M8 13h8M8 16h5"/></svg>';
  if (type === "image") return '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="4" width="17" height="16" rx="2.5"/><circle cx="9" cy="9" r="1.7"/><path d="m4.5 17 5-4.5 3 2.5 3.5-4 4 4"/></svg>';
  return large ? '<svg viewBox="0 0 64 64" aria-hidden="true"><path d="M18 9h20l12 12v31a3 3 0 0 1-3 3H18a3 3 0 0 1-3-3V12a3 3 0 0 1 3-3Z"/><path d="M38 10v12h12M23 31h19M23 38h19M23 45h12"/></svg>' : '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3.5h7l4.5 4.5v11a1.5 1.5 0 0 1-1.5 1.5h-10A1.5 1.5 0 0 1 5.5 19V5A1.5 1.5 0 0 1 7 3.5Z"/><path d="M14 3.8V8h4.2"/></svg>';
}

function render() {
  const grid = document.querySelector("#library-grid");
  if (!grid) return;
  objectUrls.forEach(url => URL.revokeObjectURL(url));
  objectUrls.clear();
  grid.classList.toggle("is-list", state.list);
  grid.replaceChildren();
  const items = getVisibleItems();
  if (!items.length) {
    const empty = document.createElement("div");
    empty.className = "library-empty";
    const visual = document.createElement("span");
    visual.className = "library-empty-visual";
    visual.innerHTML = iconMarkup(state.trash ? "folder" : state.tab === "images" ? "image" : "document", true);
    const title = document.createElement("strong");
    title.textContent = state.trash ? "A lixeira está vazia" : state.query ? "Nenhum resultado encontrado" : state.tab === "favorites" ? "Nenhum favorito ainda" : "Sua biblioteca começa aqui";
    const copy = document.createElement("p");
    copy.textContent = state.trash
      ? "Itens removidos aparecem aqui."
      : state.query
        ? "Tente outro termo ou limpe a busca para ver seus itens."
        : "Crie notas e organize arquivos no seu computador, com espaço para encontrar tudo depois.";
    empty.append(visual, title, copy);
    if (!state.trash && !state.query) {
      const actions = document.createElement("div");
      actions.className = "library-empty-actions";
      actions.dataset.aivynCornerGroup = "row";
      const createNote = document.createElement("button");
      createNote.type = "button";
      createNote.textContent = "Criar uma nota";
      createNote.addEventListener("click", () => openNewItem("note"));
      const addFiles = document.createElement("button");
      addFiles.type = "button";
      addFiles.textContent = "Adicionar arquivos";
      addFiles.addEventListener("click", () => document.querySelector("#library-file-input")?.click());
      actions.append(createNote, addFiles);
      createNote.dataset.aivynCornerItem = "";
      addFiles.dataset.aivynCornerItem = "";
      empty.append(actions);
    }
    grid.append(empty);
  } else {
    items.forEach(item => grid.append(createCard(item)));
  }
  document.querySelectorAll("[data-library-type]").forEach(button => {
    const selected = button.dataset.libraryType === state.type;
    button.classList.toggle("is-selected", selected);
    button.setAttribute("aria-pressed", String(selected));
  });
  document.querySelectorAll("[data-library-source]").forEach(button => {
    const selected = button.dataset.librarySource === state.source;
    button.classList.toggle("is-selected", selected);
    button.setAttribute("aria-pressed", String(selected));
  });
  const title = document.querySelector("#library-title");
  if (title) title.textContent = state.trash ? "Lixeira" : "Biblioteca";
  const breadcrumb = document.querySelector("#library-breadcrumb");
  if (breadcrumb) {
    breadcrumb.hidden = !state.folderId;
    breadcrumb.replaceChildren();
    if (state.folderId) {
      const folder = state.items.find(item => item.id === state.folderId);
      const back = document.createElement("button");
      back.type = "button";
      back.textContent = "Biblioteca";
      back.addEventListener("click", () => { state.folderId = null; render(); });
      const current = document.createElement("span");
      current.textContent = ` / ${folder?.name || "Pasta"}`;
      breadcrumb.append(back, current);
    }
  }
}

function openItem(item) {
  if (item.type === "folder") {
    state.folderId = item.id;
    state.trash = false;
    state.tab = "all";
    render();
    return;
  }
  openEditor(item);
}

async function openEditor(item) {
  const title = dialog.querySelector("[data-library-dialog-title]");
  const name = dialog.querySelector("[data-library-item-name]");
  const content = dialog.querySelector("[data-library-item-content]");
  const visual = dialog.querySelector("[data-library-item-visual]");
  const save = dialog.querySelector("[data-library-save]");
  const download = dialog.querySelector("[data-library-download]");
  dialog.dataset.itemId = item.id;
  title.textContent = item.type === "note" || ["document", "sheet", "presentation"].includes(item.type) ? "Editar item" : "Arquivo local";
  name.value = item.name;
  content.value = item.content || "";
  content.hidden = Boolean(item.fileId) || !(item.type === "note" || ["document", "sheet", "presentation"].includes(item.type));
  visual.replaceChildren();
  save.hidden = false;
  download.hidden = true;
  if (item.fileId) {
    try {
      const file = await getFile(item.fileId);
      if (file) {
        const url = trackObjectUrl(URL.createObjectURL(file.blob));
        download.href = url;
        download.download = file.name;
        download.hidden = false;
        if (file.blob.type.startsWith("image/")) {
          const image = document.createElement("img");
          image.src = url;
          image.alt = item.name;
          visual.append(image);
        } else if (file.blob.type.startsWith("text/") || /\.(md|txt|csv|json|js|ts|py|cs|html|css|xml|ya?ml|toml|sql|log)$/i.test(file.name)) {
          const localText = document.createElement("pre");
          localText.textContent = (await file.blob.slice(0, 80_000).text()) + (file.blob.size > 80_000 ? "\n\n[Prévia local parcial]" : "");
          visual.append(localText);
        } else {
          const info = document.createElement("p");
          info.className = "library-file-info";
          info.textContent = `${file.name} · ${formatSize(file.blob.size)} · armazenado localmente`;
          visual.append(info);
        }
      }
    } catch (error) {
      visual.textContent = error.message || "Não foi possível abrir este arquivo local.";
    }
  }
  dialog.showModal();
  name.focus();
}

function trackObjectUrl(url) {
  objectUrls.add(url);
  return url;
}

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function moveToTrash(item) {
  const now = new Date().toISOString();
  const markFolder = folderId => state.items.filter(child => child.parentId === folderId && !child.deletedAt).forEach(child => {
    child.deletedAt = now;
    if (child.type === "folder") markFolder(child.id);
  });
  item.deletedAt = now;
  if (item.type === "folder") markFolder(item.id);
  persist();
}

function removePermanently(item) {
  const removedIds = new Set([item.id]);
  if (item.type === "folder") {
    let added;
    do {
      added = false;
      state.items.forEach(entry => {
        if (entry.parentId && removedIds.has(entry.parentId) && !removedIds.has(entry.id)) {
          removedIds.add(entry.id);
          added = true;
        }
      });
    } while (added);
  }
  const removed = state.items.filter(entry => removedIds.has(entry.id));
  state.items = state.items.filter(entry => !removedIds.has(entry.id));
  persist();
  removed.forEach(entry => deleteFile(entry.fileId).catch(() => {}));
}

function restoreFromTrash(item) {
  item.deletedAt = null;
  item.updatedAt = new Date().toISOString();
  if (item.type === "folder") restoreDescendants(item.id, item.updatedAt);
  persist();
}

function restoreDescendants(folderId, updatedAt) {
  state.items.filter(entry => entry.deletedAt && entry.parentId === folderId).forEach(entry => {
    entry.deletedAt = null;
    entry.updatedAt = updatedAt;
    if (entry.type === "folder") restoreDescendants(entry.id, updatedAt);
  });
}

function makeTextContent(type) {
  if (type === "sheet") return "Coluna A,Coluna B\n,\n";
  if (type === "presentation") return "# Apresentação\n\n## Novo slide\n\nAdicione suas ideias aqui.\n";
  if (type === "document") return "# Novo documento\n\nEscreva aqui.\n";
  return "";
}

async function createBlankImage() {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="800" viewBox="0 0 1200 800"><rect width="1200" height="800" fill="#efe5d5"/><rect x="28" y="28" width="1144" height="744" rx="24" fill="none" stroke="#9b674b" stroke-opacity=".36" stroke-width="2"/><path d="M0 650c190-90 350 30 540-36s400-166 660-42v228H0Z" fill="#c98768" fill-opacity=".18"/><circle cx="850" cy="250" r="115" fill="#d1b08a" fill-opacity=".3"/></svg>`;
  const fileId = crypto.randomUUID();
  const file = new File([svg], "imagem-aivyn.svg", { type: "image/svg+xml" });
  await putFile(fileId, file);
  const item = createItem("image", "Nova imagem", { fileId, mimeType: file.type, size: file.size });
  openItem(item);
}

function openNewItem(type) {
  if (type === "image") {
    createBlankImage().catch(error => showLibraryNotice(error.message || "Não foi possível criar a imagem local."));
    return;
  }
  if (type === "folder") {
    openCreateDialog("folder");
    return;
  }
  openCreateDialog(type);
}

function openCreateDialog(type) {
  const title = dialog.querySelector("[data-library-dialog-title]");
  const name = dialog.querySelector("[data-library-item-name]");
  const content = dialog.querySelector("[data-library-item-content]");
  const visual = dialog.querySelector("[data-library-item-visual]");
  const save = dialog.querySelector("[data-library-save]");
  dialog.dataset.itemId = "";
  dialog.dataset.createType = type;
  title.textContent = type === "folder" ? "Criar pasta" : `Criar ${typeLabels[type]?.toLocaleLowerCase("pt-BR") || "item"}`;
  name.value = type === "folder" ? "Nova pasta" : type === "note" ? "Nova nota" : `Novo ${typeLabels[type]?.toLocaleLowerCase("pt-BR") || "item"}`;
  content.value = makeTextContent(type);
  content.hidden = type === "folder";
  visual.replaceChildren();
  save.hidden = false;
  dialog.querySelector("[data-library-download]").hidden = true;
  dialog.showModal();
  name.select();
}

function setupMenus() {
  const filterButton = document.querySelector("#library-filter-button");
  const newButton = document.querySelector("#library-new-button");
  const settingsButton = document.querySelector("#library-settings-button");
  const menus = ["#library-filter-menu", "#library-new-menu", "#library-settings-menu"].map(selector => document.querySelector(selector));
  const buttons = [filterButton, newButton, settingsButton];
  let activeButton = null;
  const closeMenus = (restoreFocus = false) => {
    menus.forEach(menu => { if (menu) menu.hidden = true; });
    buttons.forEach(button => button?.setAttribute("aria-expanded", "false"));
    const previousButton = activeButton;
    activeButton = null;
    if (restoreFocus && previousButton?.isConnected) previousButton.focus();
  };
  const toggle = (button, menu) => {
    const open = menu.hidden;
    closeMenus();
    if (!open) return;
    activeButton = button;
    menu.hidden = false;
    button.setAttribute("aria-expanded", "true");
    menu.querySelector("button")?.focus();
  };
  filterButton?.addEventListener("click", () => toggle(filterButton, menus[0]));
  newButton?.addEventListener("click", () => toggle(newButton, menus[1]));
  settingsButton?.addEventListener("click", () => toggle(settingsButton, menus[2]));
  document.addEventListener("pointerdown", event => {
    if (!event.target.closest(".library-toolbar, .library-popover")) closeMenus();
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && activeButton) {
      event.preventDefault();
      closeMenus(true);
    }
  });
  menus[0]?.querySelectorAll("[data-library-type]").forEach(button => button.addEventListener("click", () => { state.type = state.type === button.dataset.libraryType ? "" : button.dataset.libraryType; render(); }));
  menus[0]?.querySelectorAll("[data-library-source]").forEach(button => button.addEventListener("click", () => { state.source = state.source === button.dataset.librarySource ? "" : button.dataset.librarySource; render(); }));
  menus[0]?.querySelector("[data-library-filter-clear]")?.addEventListener("click", () => { state.type = ""; state.source = ""; render(); });
  menus[1]?.querySelectorAll("[data-library-create]").forEach(button => button.addEventListener("click", () => { closeMenus(); openNewItem(button.dataset.libraryCreate); }));
  menus[1]?.querySelector("[data-library-upload]")?.addEventListener("click", () => { closeMenus(); document.querySelector("#library-file-input")?.click(); });
  menus[2]?.querySelector("[data-library-trash]")?.addEventListener("click", () => { state.trash = true; state.folderId = null; closeMenus(); render(); });
  menus[2]?.querySelector("[data-library-settings]")?.addEventListener("click", () => {
    closeMenus();
    showLibraryNotice("Tudo nesta biblioteca é salvo localmente no seu perfil do Windows. Os arquivos não são enviados junto das conversas.");
  });
  document.querySelectorAll("[data-library-tab]").forEach(button => button.addEventListener("click", () => {
    state.tab = button.dataset.libraryTab;
    state.trash = false;
    state.folderId = null;
    document.querySelectorAll("[data-library-tab]").forEach(tab => tab.setAttribute("aria-current", String(tab === button)));
    render();
  }));
  document.querySelector("#library-search-input")?.addEventListener("input", event => { state.query = event.target.value.trim(); render(); });
  document.querySelector("#library-grid-button")?.addEventListener("click", () => setLibraryLayout(false));
  document.querySelector("#library-list-button")?.addEventListener("click", () => setLibraryLayout(true));
  const input = document.querySelector("#library-file-input");
  input?.addEventListener("change", async () => {
    for (const file of [...input.files]) {
      const id = crypto.randomUUID();
      try {
        await putFile(id, file);
        const extension = file.name.split(".").at(-1)?.toLowerCase();
        const type = file.type.startsWith("image/") ? "image" : file.type === "application/pdf" || extension === "pdf" ? "pdf" : ["csv", "xls", "xlsx"].includes(extension) ? "sheet" : ["ppt", "pptx"].includes(extension) ? "presentation" : ["txt", "md", "doc", "docx"].includes(extension) ? "document" : "file";
        createItem(type, file.name, { fileId: id, size: file.size, mimeType: file.type, source: "sent" });
      } catch (error) {
        showLibraryNotice(error.message || `Não foi possível salvar ${file.name} localmente.`);
      }
    }
    input.value = "";
  });
}

function setLibraryLayout(list) {
  state.list = list;
  document.querySelector("#library-grid-button")?.setAttribute("aria-pressed", String(!list));
  document.querySelector("#library-list-button")?.setAttribute("aria-pressed", String(list));
  render();
}

function setupEditor() {
  dialog = document.createElement("dialog");
  dialog.id = "library-item-dialog";
  dialog.className = "library-editor-dialog";
  dialog.innerHTML = '<header><h2 data-library-dialog-title></h2><button type="button" data-library-close aria-label="Fechar">×</button></header><label>Nome<input data-library-item-name maxlength="120" /></label><label class="library-editor-content-label">Conteúdo<textarea data-library-item-content rows="12"></textarea></label><div class="library-item-visual" data-library-item-visual></div><footer><a data-library-download hidden>Baixar arquivo</a><button type="button" data-library-cancel>Cancelar</button><button type="button" data-library-save>Salvar</button></footer>';
  document.body.append(dialog);
  dialog.querySelector("[data-library-close]").addEventListener("click", () => dialog.close());
  dialog.querySelector("[data-library-cancel]").addEventListener("click", () => dialog.close());
  dialog.querySelector("[data-library-save]").addEventListener("click", () => {
    const itemId = dialog.dataset.itemId;
    const item = state.items.find(entry => entry.id === itemId);
    const name = dialog.querySelector("[data-library-item-name]").value.trim();
    if (!name) return showLibraryNotice("Digite um nome para continuar.");
    if (item) {
      item.name = name;
      if (!item.fileId) item.content = dialog.querySelector("[data-library-item-content]").value;
      item.updatedAt = new Date().toISOString();
    } else {
      const type = dialog.dataset.createType || "note";
      createItem(type, name, { content: dialog.querySelector("[data-library-item-content]").value });
    }
    persist();
    dialog.close();
  });
}

function showLibraryNotice(message) {
  const notice = document.querySelector("#library-notice");
  if (!notice) return;
  notice.textContent = message;
  notice.hidden = false;
  clearTimeout(showLibraryNotice.timer);
  showLibraryNotice.timer = setTimeout(() => { notice.hidden = true; }, 3600);
}

export function initializeLibrary() {
  if (initialized) return;
  initialized = true;
  state.items = loadItems();
  setupEditor();
  setupMenus();
  render();
}

export function showLibrary() {
  if (!initialized) initializeLibrary();
  state.items = loadItems();
  render();
}
