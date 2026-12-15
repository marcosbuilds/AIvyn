const reduceMotion = Boolean(window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches);
const mascotImages = [...document.querySelectorAll("[data-mascot-image]")];

function setMascotLook(event) {
  if (reduceMotion) return;
  mascotImages.forEach((image) => {
    const rect = image.getBoundingClientRect();
    if (!rect.width || !rect.height || rect.bottom < 0 || rect.top > window.innerHeight) return;
    const x = Math.max(-1, Math.min(1, ((event.clientX - rect.left) / rect.width) * 2 - 1));
    const y = Math.max(-1, Math.min(1, ((event.clientY - rect.top) / rect.height) * 2 - 1));
    image.style.setProperty("--mascot-look-x", `${x * 1.8}deg`);
    image.style.setProperty("--mascot-look-y", `${y * -1.2}deg`);
  });
}

function resetMascotLook() {
  mascotImages.forEach((image) => {
    image.style.removeProperty("--mascot-look-x");
    image.style.removeProperty("--mascot-look-y");
  });
}

function signalMascot(kind = "blink") {
  mascotImages.forEach((image) => {
    image.classList.remove("is-signalled");
    if (kind === "blink") {
      void image.offsetWidth;
      image.classList.add("is-signalled");
    }
  });
}

function bindPasswordSignals() {
  document.querySelectorAll('input[type="password"]').forEach((field) => {
    field.addEventListener("focus", () => signalMascot("blink"));
    field.addEventListener("input", () => signalMascot("blink"));
  });
}

if (mascotImages.length) {
  let pointerFrame = 0;
  document.addEventListener("pointermove", (event) => {
    if (pointerFrame) return;
    pointerFrame = window.requestAnimationFrame(() => {
      pointerFrame = 0;
      setMascotLook(event);
    });
  }, { passive: true });
  document.addEventListener("pointerleave", resetMascotLook, { passive: true });
  bindPasswordSignals();
  window.aivynMascotSignal = signalMascot;
}
