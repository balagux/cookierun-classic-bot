/* CookieRun Classic Guide — interactions (ไม่ใช้ dependency ภายนอก) */
(function () {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const THEME_KEY = "crc-guide-theme";
  const CHECK_KEY = "crc-guide-checklist-v1";

  /* ---------- Toast ---------- */
  let toastTimer = null;
  function showToast(message) {
    const toast = $("#toast");
    if (!toast) return;
    toast.textContent = message;
    toast.classList.add("show");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => toast.classList.remove("show"), 1900);
  }

  /* ---------- Theme ---------- */
  const themeToggle = $("#themeToggle");
  function applyTheme(theme) {
    const value = theme === "dark" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", value);
    if (themeToggle) {
      themeToggle.textContent = value === "dark" ? "☀️" : "🌙";
      themeToggle.setAttribute("aria-label", value === "dark" ? "สลับเป็นโหมดสว่าง" : "สลับเป็นโหมดมืด");
    }
  }
  let savedTheme = "light";
  try { savedTheme = localStorage.getItem(THEME_KEY) || "light"; } catch (e) { /* ignore */ }
  if (!savedTheme && window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
    savedTheme = "dark";
  }
  applyTheme(savedTheme);
  if (themeToggle) {
    themeToggle.addEventListener("click", () => {
      const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
      applyTheme(next);
      try { localStorage.setItem(THEME_KEY, next); } catch (e) { /* ignore */ }
    });
  }

  /* ---------- Mobile nav ---------- */
  const nav = $("#mainNav");
  const menuToggle = $("#menuToggle");
  function setNav(open) {
    if (!nav || !menuToggle) return;
    nav.classList.toggle("open", open);
    menuToggle.setAttribute("aria-expanded", String(open));
    document.body.classList.toggle("nav-open", open);
    menuToggle.textContent = open ? "✕" : "☰";
  }
  if (menuToggle) {
    menuToggle.addEventListener("click", () => setNav(!nav.classList.contains("open")));
  }
  if (nav) {
    nav.addEventListener("click", (event) => {
      if (event.target.closest("a")) setNav(false);
    });
  }
  window.addEventListener("resize", () => {
    if (window.innerWidth > 900) setNav(false);
  });

  /* ---------- Scroll progress + back to top ---------- */
  const progress = $("#scrollProgress");
  const backToTop = $("#backToTop");
  function onScroll() {
    const doc = document.documentElement;
    const max = doc.scrollHeight - doc.clientHeight;
    const pct = max > 0 ? Math.min(100, Math.max(0, (doc.scrollTop / max) * 100)) : 0;
    if (progress) progress.style.width = pct + "%";
    if (backToTop) backToTop.classList.toggle("show", doc.scrollTop > 600);
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  window.addEventListener("resize", onScroll);
  onScroll();
  if (backToTop) {
    backToTop.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));
  }

  /* ---------- Scroll spy ---------- */
  const navLinks = $$("#mainNav a");
  const linkById = {};
  navLinks.forEach((link) => {
    const href = link.getAttribute("href") || "";
    if (href.startsWith("#")) linkById[href.slice(1)] = link;
  });
  const spySections = Object.keys(linkById)
    .map((id) => document.getElementById(id))
    .filter(Boolean);
  if ("IntersectionObserver" in window && spySections.length) {
    const visible = new Map();
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          visible.set(entry.target.id, entry.isIntersecting ? entry.intersectionRatio : 0);
        });
        let bestId = null;
        let bestRatio = 0;
        visible.forEach((ratio, id) => {
          if (ratio > bestRatio) { bestRatio = ratio; bestId = id; }
        });
        if (bestId) {
          navLinks.forEach((link) => link.classList.remove("active"));
          if (linkById[bestId]) linkById[bestId].classList.add("active");
        }
      },
      { rootMargin: "-25% 0px -55% 0px", threshold: [0, 0.15, 0.35, 0.6, 1] }
    );
    spySections.forEach((section) => observer.observe(section));
  }

  /* ---------- Copy buttons ---------- */
  function fallbackCopy(text) {
    const area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    let ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    document.body.removeChild(area);
    return ok;
  }
  async function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      try { await navigator.clipboard.writeText(text); return true; } catch (e) { /* fall through */ }
    }
    return fallbackCopy(text);
  }
  $$("[data-copy]").forEach((button) => {
    const original = button.textContent;
    button.addEventListener("click", async () => {
      const text = button.getAttribute("data-copy") || "";
      const ok = await copyText(text);
      if (ok) {
        button.classList.add("copied");
        button.textContent = button.classList.contains("sm") ? "คัดลอกแล้ว ✓" : "คัดลอกแล้ว ✓";
        showToast("คัดลอกลงคลิปบอร์ดแล้ว");
        window.setTimeout(() => {
          button.classList.remove("copied");
          button.textContent = original;
        }, 1600);
      } else {
        showToast("คัดลอกไม่สำเร็จ — ลองเลือกข้อความแล้วกด Ctrl+C");
      }
    });
  });

  /* ---------- Treasure filter + search ---------- */
  const filterButtons = $$(".filter-btn");
  const searchInput = $("#treasureSearch");
  const treasureRows = $$("#treasureTable tbody tr");
  const emptyNote = $("#treasureEmpty");
  let activeFilter = "all";

  function applyTreasureFilter() {
    const query = (searchInput ? searchInput.value : "").trim().toLowerCase();
    let shown = 0;
    treasureRows.forEach((row) => {
      const tags = (row.getAttribute("data-tags") || "").split(/\s+/);
      const haystack = ((row.getAttribute("data-name") || "") + " " + row.textContent).toLowerCase();
      const matchFilter = activeFilter === "all" || tags.includes(activeFilter);
      const matchQuery = !query || haystack.includes(query);
      const visible = matchFilter && matchQuery;
      row.hidden = !visible;
      if (visible) shown += 1;
    });
    if (emptyNote) emptyNote.classList.toggle("show", shown === 0);
  }
  filterButtons.forEach((button) => {
    button.addEventListener("click", () => {
      activeFilter = button.getAttribute("data-filter") || "all";
      filterButtons.forEach((other) => other.classList.toggle("active", other === button));
      applyTreasureFilter();
    });
  });
  if (searchInput) searchInput.addEventListener("input", applyTreasureFilter);
  applyTreasureFilter();

  /* ---------- Checklist (localStorage) ---------- */
  const checklist = $("#checklist");
  const checkBar = $("#checkBar");
  const checkCount = $("#checkCount");
  const resetButton = $("#resetChecklist");

  function loadChecks() {
    try {
      const raw = localStorage.getItem(CHECK_KEY);
      return raw ? JSON.parse(raw) : {};
    } catch (e) { return {}; }
  }
  function saveChecks(state) {
    try { localStorage.setItem(CHECK_KEY, JSON.stringify(state)); } catch (e) { /* ignore */ }
  }
  function updateChecklistUI() {
    if (!checklist) return;
    const boxes = $$("input[type=checkbox]", checklist);
    const done = boxes.filter((box) => box.checked).length;
    const total = boxes.length;
    if (checkCount) checkCount.textContent = done + " / " + total;
    if (checkBar) checkBar.style.width = total ? (done / total) * 100 + "%" : "0%";
  }
  if (checklist) {
    const state = loadChecks();
    $$("input[type=checkbox]", checklist).forEach((box) => {
      const key = box.getAttribute("data-check");
      if (key && state[key]) box.checked = true;
      box.addEventListener("change", () => {
        const current = loadChecks();
        if (key) current[key] = box.checked;
        saveChecks(current);
        updateChecklistUI();
      });
    });
    updateChecklistUI();
  }
  if (resetButton) {
    resetButton.addEventListener("click", () => {
      if (!checklist) return;
      $$("input[type=checkbox]", checklist).forEach((box) => { box.checked = false; });
      saveChecks({});
      updateChecklistUI();
      showToast("รีเซ็ตเช็กลิสต์แล้ว");
    });
  }
})();
