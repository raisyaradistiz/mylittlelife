(function () {
  "use strict";

  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute("content") || "";

  // Password visibility controls on sign-in, registration, and settings forms.
  document.querySelectorAll("[data-password-toggle]").forEach((button) => {
    const input = document.getElementById(button.getAttribute("aria-controls"));
    if (!input) return;
    button.addEventListener("click", () => {
      const showPassword = input.type === "password";
      input.type = showPassword ? "text" : "password";
      button.setAttribute("aria-pressed", String(showPassword));
      button.setAttribute("aria-label", showPassword ? "Hide password" : "Show password");
      button.setAttribute("title", showPassword ? "Hide password" : "Show password");
      button.querySelector("[data-eye-open]")?.classList.toggle("hidden", showPassword);
      button.querySelector("[data-eye-closed]")?.classList.toggle("hidden", !showPassword);
    });
  });

  // Toast helper
  window.showToast = function (message, category = "info") {
    const container = document.getElementById("toast-container");
    if (!container) return;

    const item = document.createElement("div");
    item.className =
      "toast-item pointer-events-auto flex items-start gap-3 p-3.5 rounded-2xl border shadow-lg bg-[var(--bg-card)] border-[var(--border-soft)] text-[var(--text-main)] animate-toast-in";
    item.innerHTML = `
      <span class="text-sm flex-1 leading-snug"></span>
      <button type="button" class="toast-close text-[var(--text-muted)] hover:text-[var(--text-main)]" aria-label="Dismiss">✕</button>
    `;
    item.querySelector("span").textContent = message;
    container.appendChild(item);
    bindToastDismiss(item);
    setTimeout(() => item.remove(), 4500);
  };

  function bindToastDismiss(toastEl) {
    const btn = toastEl.querySelector(".toast-close");
    if (btn) {
      btn.addEventListener("click", () => toastEl.remove());
    }
    setTimeout(() => {
      if (toastEl.isConnected) toastEl.remove();
    }, 5500);
  }

  document.querySelectorAll(".toast-item").forEach(bindToastDismiss);

  // Mobile sidebar drawer
  const sidebar = document.getElementById("app-sidebar");
  const backdrop = document.getElementById("sidebar-backdrop");
  const openMenuBtn = document.getElementById("mobile-menu-btn");
  const closeMenuBtn = document.getElementById("sidebar-close-btn");

  function openSidebar() {
    if (!sidebar || !backdrop) return;
    sidebar.classList.remove("-translate-x-full");
    backdrop.classList.remove("hidden");
  }

  function closeSidebar() {
    if (!sidebar || !backdrop) return;
    sidebar.classList.add("-translate-x-full");
    backdrop.classList.add("hidden");
  }

  openMenuBtn?.addEventListener("click", openSidebar);
  closeMenuBtn?.addEventListener("click", closeSidebar);
  backdrop?.addEventListener("click", closeSidebar);

  // Dropdowns
  document.querySelectorAll("[data-dropdown]").forEach((dropdown) => {
    const toggle = dropdown.querySelector("[data-dropdown-toggle]");
    const menu = dropdown.querySelector("[data-dropdown-menu]");
    if (!toggle || !menu) return;

    toggle.addEventListener("click", (e) => {
      e.stopPropagation();
      menu.classList.toggle("hidden");
    });

    document.addEventListener("click", (e) => {
      if (!dropdown.contains(e.target)) {
        menu.classList.add("hidden");
      }
    });
  });

  // Generic Modal open/close
  function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (!modal) return;
    modal.classList.remove("hidden");
    modal.classList.add("flex");
  }

  function closeModal(modal) {
    if (!modal) return;
    modal.classList.add("hidden");
    modal.classList.remove("flex");
  }

  window.openCozyModal = openModal;
  window.closeCozyModal = closeModal;

  document.querySelectorAll("[data-modal-open]").forEach((btn) => {
    btn.addEventListener("click", () => openModal(btn.getAttribute("data-modal-open")));
  });

  document.querySelectorAll("[data-modal-close]").forEach((btn) => {
    btn.addEventListener("click", () => closeModal(btn.closest(".fixed")));
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      document.querySelectorAll(".fixed.flex[id]").forEach(closeModal);
    }
  });

  // Auto-open add modal if URL has ?open=add
  const params = new URLSearchParams(window.location.search);
  if (params.get("open") === "add") {
    ["wishlist-add-modal", "collection-add-modal", "event-add-modal"].forEach((id) => {
      if (document.getElementById(id)) openModal(id);
    });
  }

  // Delete confirmation modal
  const confirmModal = document.getElementById("confirm-modal");
  const confirmMsg = document.getElementById("confirm-modal-message");
  const confirmCancel = document.getElementById("confirm-modal-cancel");
  const confirmOk = document.getElementById("confirm-modal-ok");
  let pendingForm = null;

  document.addEventListener("submit", (e) => {
    const form = e.target;
    if (!(form instanceof HTMLFormElement)) return;
    const msg = form.getAttribute("data-confirm");
    if (!msg) return;

    if (form.dataset.confirmed === "true") {
      form.dataset.confirmed = "";
      return;
    }

    e.preventDefault();
    pendingForm = form;
    if (confirmMsg) confirmMsg.textContent = msg;
    openModal("confirm-modal");
  });

  confirmCancel?.addEventListener("click", () => {
    pendingForm = null;
    closeModal(confirmModal);
  });

  confirmOk?.addEventListener("click", () => {
    if (pendingForm) {
      pendingForm.dataset.confirmed = "true";
      const formToSubmit = pendingForm;
      pendingForm = null;
      closeModal(confirmModal);
      formToSubmit.submit();
    }
  });

  // Image preview before upload (single)
  document.querySelectorAll("input[type='file'][data-preview-target]").forEach((input) => {
    input.addEventListener("change", () => {
      const target = document.querySelector(input.getAttribute("data-preview-target"));
      if (!target) return;
      const file = input.files?.[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = (ev) => {
        target.src = ev.target?.result;
        target.classList.remove("hidden");
        const fallback = document.getElementById("avatar-fallback");
        if (fallback) fallback.classList.add("hidden");
      };
      reader.readAsDataURL(file);
    });
  });

  // Multi-image preview (journal photos)
  document.querySelectorAll("input[type='file'][data-multi-preview]").forEach((input) => {
    input.addEventListener("change", () => {
      const container = document.querySelector(input.getAttribute("data-multi-preview"));
      if (!container) return;
      container.innerHTML = "";
      Array.from(input.files || []).forEach((file) => {
        const reader = new FileReader();
        reader.onload = (ev) => {
          const wrap = document.createElement("div");
          wrap.className = "rounded-xl overflow-hidden border border-[var(--border-soft)] bg-white p-1 shadow-sm";
          wrap.innerHTML = `<img src="${ev.target?.result}" class="w-full h-20 object-cover rounded-lg" alt="Preview">`;
          container.appendChild(wrap);
        };
        reader.readAsDataURL(file);
      });
    });
  });

  // Wishlist edit modal population
  document.querySelectorAll("[data-edit-wishlist]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const form = document.getElementById("wishlist-edit-form");
      if (!form) return;
      form.action = btn.dataset.action || "";
      document.getElementById("edit-wl-name").value = btn.dataset.name || "";
      document.getElementById("edit-wl-description").value = btn.dataset.description || "";
      document.getElementById("edit-wl-category").value = btn.dataset.category || "Lifestyle";
      document.getElementById("edit-wl-price").value = btn.dataset.price || "0";
      document.getElementById("edit-wl-saved").value = btn.dataset.saved || "0";
      document.getElementById("edit-wl-priority").value = btn.dataset.priority || "Medium";
      document.getElementById("edit-wl-status").value = btn.dataset.status || "Want to Buy";
      document.getElementById("edit-wl-target-date").value = btn.dataset.targetDate || "";
      document.getElementById("edit-wl-image-url").value = btn.dataset.imageUrl || "";
      document.getElementById("edit-wl-product-link").value = btn.dataset.productLink || "";
      document.getElementById("edit-wl-favorite").checked = btn.dataset.favorite === "1";
      openModal("wishlist-edit-modal");
    });
  });

  // Favorite heart AJAX toggle
  document.addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-favorite-toggle]");
    if (!btn) return;
    const url = btn.getAttribute("data-url");
    if (!url) return;

    try {
      const res = await fetch(url, {
        method: "POST",
        headers: {
          "X-CSRFToken": csrfToken,
          "X-Requested-With": "XMLHttpRequest",
          "Content-Type": "application/json",
        },
        body: JSON.stringify({}),
      });
      if (!res.ok) return;
      const data = await res.json();
      const svg = btn.querySelector("svg, i");
      if (svg) {
        if (data.is_favorite) {
          svg.classList.add("fill-rose-400", "text-rose-500");
          svg.classList.remove("text-[var(--text-muted)]");
        } else {
          svg.classList.remove("fill-rose-400", "text-rose-500");
          svg.classList.add("text-[var(--text-muted)]");
        }
      }
      const labelSpan = btn.querySelector("span");
      if (labelSpan) {
        labelSpan.textContent = data.is_favorite ? "Favorited" : "Favorite";
      }
    } catch (err) {
      console.error(err);
    }
  });

  // Quick Theme Toggle
  const themeBtn = document.getElementById("quick-theme-toggle");
  themeBtn?.addEventListener("click", async () => {
    const url = themeBtn.getAttribute("data-url");
    if (!url) return;
    try {
      const res = await fetch(url, {
        method: "POST",
        headers: {
          "X-CSRFToken": csrfToken,
          "X-Requested-With": "XMLHttpRequest",
        },
      });
      if (!res.ok) return;
      const data = await res.json();
      document.documentElement.setAttribute("data-theme", data.theme_mode);
      themeBtn.innerHTML =
        data.theme_mode === "dark"
          ? '<i data-lucide="sun" class="w-4 h-4"></i>'
          : '<i data-lucide="moon" class="w-4 h-4"></i>';
      if (window.lucide) lucide.createIcons();
    } catch (err) {
      console.error(err);
    }
  });

  // Dashboard Random Throwback Shuffle
  const shuffleBtn = document.getElementById("shuffle-throwback-btn");
  shuffleBtn?.addEventListener("click", async () => {
    const url = shuffleBtn.getAttribute("data-url");
    const box = document.getElementById("throwback-content");
    if (!url || !box) return;
    try {
      const res = await fetch(url);
      if (!res.ok) return;
      const data = await res.json();
      if (!data.ok) return;

      box.innerHTML = `
        <p class="text-xs text-[var(--text-muted)]">${escapeHtml(data.entry_date)} · ${escapeHtml(data.mood)}</p>
        <h3 class="font-serif text-lg font-semibold text-[var(--text-main)] mt-1">${escapeHtml(data.title)}</h3>
        <p class="text-sm text-[var(--text-muted)] mt-2.5 line-clamp-3 leading-relaxed">${escapeHtml(data.excerpt)}</p>
        <a href="${escapeHtml(data.url)}" class="inline-flex items-center gap-1 text-xs font-medium text-[var(--cocoa)] mt-3 hover:underline">
          Read full memory →
        </a>
      `;
    } catch (err) {
      console.error(err);
    }
  });

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text || "";
    return div.innerHTML;
  }
  window.escapeCozyHtml = escapeHtml;
})();
