(() => {
  const root = document.documentElement;
  const setModality = (modality) => {
    root.classList.toggle("using-pointer", modality === "pointer");
    root.classList.toggle("using-keyboard", modality === "keyboard");
  };

  setModality("pointer");
  document.addEventListener("pointerdown", () => setModality("pointer"), true);
  document.addEventListener("keydown", (event) => {
    if (event.key === "Tab") setModality("keyboard");
  }, true);
})();
