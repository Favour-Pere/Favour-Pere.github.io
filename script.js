// Portfolio interactions. Content lives in _data/*.yml; this file only
// adds behaviour: theme toggle, mobile menu, project filters, active nav
// highlighting, copy-email and gentle reveal animations.

(function () {
  "use strict";

  const root = document.documentElement;
  const $ = (sel, ctx = document) => ctx.querySelector(sel);
  const $$ = (sel, ctx = document) => Array.from(ctx.querySelectorAll(sel));

  // ---------- Theme ----------
  function currentTheme() {
    const set = root.getAttribute("data-theme");
    if (set) return set;
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }

  const themeBtn = $("#theme-toggle");
  if (themeBtn) {
    const label = () =>
      themeBtn.setAttribute(
        "aria-label",
        currentTheme() === "dark" ? "Switch to light theme" : "Switch to dark theme"
      );
    label();
    themeBtn.addEventListener("click", () => {
      const next = currentTheme() === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try {
        localStorage.setItem("theme", next);
      } catch (e) {
        /* storage blocked: theme still switches for this visit */
      }
      label();
    });
  }

  // ---------- Top bar border on scroll ----------
  const topbar = $("#topbar");
  const onScroll = () => topbar && topbar.classList.toggle("scrolled", window.scrollY > 8);
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  // ---------- Mobile menu ----------
  const menuBtn = $("#menu-btn");
  const nav = $("#nav");
  function setMenu(open) {
    nav.classList.toggle("open", open);
    menuBtn.setAttribute("aria-expanded", String(open));
    menuBtn.setAttribute("aria-label", open ? "Close menu" : "Open menu");
  }
  if (menuBtn && nav) {
    menuBtn.addEventListener("click", () => setMenu(!nav.classList.contains("open")));
    $$("a", nav).forEach((a) => a.addEventListener("click", () => setMenu(false)));
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && nav.classList.contains("open")) {
        setMenu(false);
        menuBtn.focus();
      }
    });
    document.addEventListener("click", (e) => {
      if (nav.classList.contains("open") && !nav.contains(e.target) && !menuBtn.contains(e.target)) {
        setMenu(false);
      }
    });
  }

  // ---------- Project filters ----------
  const chips = $$(".filters .chip");
  const groups = $$("[data-group]");
  function applyFilter(filter) {
    chips.forEach((c) => {
      const on = c.dataset.filter === filter;
      c.classList.toggle("is-active", on);
      c.setAttribute("aria-pressed", String(on));
    });
    groups.forEach((g) => {
      const cards = $$(".project", g);
      let visible = 0;
      cards.forEach((card) => {
        const show = filter === "all" || card.dataset.track === filter;
        card.classList.toggle("is-hidden", !show);
        if (show) visible++;
      });
      const count = $(".count", g);
      if (count) count.textContent = visible;
      const empty = $(".empty", g);
      if (empty) empty.hidden = visible > 0;
    });
  }
  chips.forEach((c) => c.addEventListener("click", () => applyFilter(c.dataset.filter)));
  if (chips.length) applyFilter("all");

  // ---------- Active nav link ----------
  const navLinks = $$(".nav a");
  const sections = navLinks
    .map((a) => document.getElementById(a.getAttribute("href").slice(1)))
    .filter(Boolean);
  if ("IntersectionObserver" in window && sections.length) {
    const spy = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          navLinks.forEach((a) =>
            a.classList.toggle("active", a.getAttribute("href") === "#" + entry.target.id)
          );
        });
      },
      { rootMargin: "-45% 0px -50% 0px" }
    );
    sections.forEach((s) => spy.observe(s));
  }

  // ---------- Copy email ----------
  const toast = $("#toast");
  let toastTimer;
  function showToast(msg) {
    if (!toast) return;
    toast.textContent = msg;
    toast.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove("show"), 2200);
  }
  const copyBtn = $("#copy-email");
  if (copyBtn) {
    copyBtn.addEventListener("click", async () => {
      const email = copyBtn.dataset.email;
      try {
        await navigator.clipboard.writeText(email);
        showToast("Email copied to clipboard");
      } catch (e) {
        showToast(email);
      }
    });
  }

  // ---------- Reveal on scroll ----------
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const revealables = $$(".section-head, .track-card, .pipeline, .project, .toolkit-col, .timeline li, .articles li, .platform");
  if (!reduced && "IntersectionObserver" in window) {
    revealables.forEach((el) => el.classList.add("reveal"));
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("in");
            io.unobserve(entry.target);
          }
        });
      },
      { rootMargin: "0px 0px -40px 0px", threshold: 0.05 }
    );
    revealables.forEach((el) => io.observe(el));
  }
})();
