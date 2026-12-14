(() => {
  "use strict";

  const $ = (selector) => document.querySelector(selector);
  const pages = ["home", "inventory", "agents", "news"];
  const nav = $("#mainNav");
  const toast = $("#toast");
  let toastTimer;

  function notify(message) {
    toast.textContent = message;
    toast.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove("show"), 2600);
  }

  function showPage(name) {
    if (!pages.includes(name)) return;
    document.querySelectorAll(".page").forEach((page) => page.classList.toggle("active", page.id === `page-${name}`));
    document.querySelectorAll(".nav-item").forEach((button) => button.classList.toggle("active", button.dataset.page === name));
    nav.classList.remove("open");
    $("#mobileMenuToggle").setAttribute("aria-expanded", "false");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  document.querySelectorAll("[data-page]").forEach((button) => {
    button.addEventListener("click", () => showPage(button.dataset.page));
  });

  $("#mobileMenuToggle").addEventListener("click", () => {
    const isOpen = nav.classList.toggle("open");
    $("#mobileMenuToggle").setAttribute("aria-expanded", String(isOpen));
  });

  function loadProfile() {
    const savedName = localStorage.getItem("csmobile.playerName") || "PLAYER";
    $("#profileName").textContent = savedName.toUpperCase();
    $("#profileAvatar").textContent = savedName.trim().charAt(0).toUpperCase() || "P";
    $("#playerInput").value = savedName;
    const savedVolume = Number(localStorage.getItem("csmobile.uiVolume") ?? 60);
    $("#volumeInput").value = String(Math.max(0, Math.min(100, savedVolume)));
    $("#volumeValue").textContent = `${$("#volumeInput").value}%`;
  }

  const modal = $("#modalBackdrop");
  function openSettings() {
    modal.hidden = false;
    $("#playerInput").focus();
  }
  function closeSettings() { modal.hidden = true; }
  $("#settingsButton").addEventListener("click", openSettings);
  $("#profileButton").addEventListener("click", openSettings);
  $("#modalClose").addEventListener("click", closeSettings);
  modal.addEventListener("click", (event) => { if (event.target === modal) closeSettings(); });
  document.addEventListener("keydown", (event) => { if (event.key === "Escape") closeSettings(); });

  $("#volumeInput").addEventListener("input", (event) => {
    $("#volumeValue").textContent = `${event.target.value}%`;
  });
  $("#saveSettings").addEventListener("click", () => {
    const name = $("#playerInput").value.trim().slice(0, 16) || "PLAYER";
    localStorage.setItem("csmobile.playerName", name);
    localStorage.setItem("csmobile.uiVolume", $("#volumeInput").value);
    loadProfile();
    closeSettings();
    notify("Настройки сохранены");
  });

  async function startGame() {
    const button = $("#playButton");
    button.disabled = true;
    button.innerHTML = '<span class="play-icon">…</span> ЗАПУСК';
    try {
      const response = await fetch("/api/start", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
      const result = await response.json();
      if (!response.ok) throw new Error(result.message || "Не удалось запустить сцену");
      notify(result.message || "Игровая сцена запускается");
    } catch (error) {
      notify(error.message || "Сервер Python не отвечает");
    } finally {
      button.disabled = false;
      button.innerHTML = '<span class="play-icon">▶</span> ИГРАТЬ';
    }
  }
  $("#playButton").addEventListener("click", startGame);

  $("#modeInfoButton").addEventListener("click", () => notify("Игровые режимы будут добавлены позже."));
  $("#mapInfoButton").addEventListener("click", () => notify("Карты пока представлены концепцией интерфейса."));
  loadProfile();

  async function runBootSequence() {
    const screen = $("#bootScreen");
    const bar = $("#bootProgress");
    const percent = $("#bootPercent");
    const status = $("#bootStatus");
    if (!screen || !bar || !percent || !status) return;
    const setProgress = (value, label) => {
      bar.style.width = value + "%";
      percent.textContent = value + "%";
      status.textContent = label;
    };
    setProgress(18, "ЗАГРУЗКА ИНТЕРФЕЙСА");
    await new Promise(resolve => setTimeout(resolve, 220));
    setProgress(48, "ПРОВЕРКА PYTHON RUNTIME");
    try {
      const response = await fetch("/api/status", { cache: "no-store" });
      if (!response.ok) throw new Error("Runtime unavailable");
      const runtime = await response.json();
      setProgress(76, "DTGE RUNTIME " + (runtime.dtge || "READY"));
    } catch {
      setProgress(76, "ПОДГОТОВКА ЛОКАЛЬНОГО КЛИЕНТА");
    }
    await new Promise(resolve => setTimeout(resolve, 280));
    setProgress(100, "ГОТОВО");
    await new Promise(resolve => setTimeout(resolve, 300));
    screen.classList.add("is-hidden");
    window.setTimeout(() => screen.remove(), 650);
  }
  if (document.readyState === "complete") runBootSequence();
  else window.addEventListener("load", runBootSequence, { once: true });
})();