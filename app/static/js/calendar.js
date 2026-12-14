(function () {
  "use strict";

  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute("content") || "";
  const inspector = document.getElementById("day-inspector");
  const inspectorTitle = document.getElementById("inspector-date-title");
  const inspectorBody = document.getElementById("inspector-body");
  const inspectorAddBtn = document.getElementById("inspector-add-event-btn");
  const addEventDateInput = document.getElementById("add-event-date");

  function bindEditEventButtons() {
    document.querySelectorAll("[data-edit-event]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const form = document.getElementById("event-edit-form");
        if (!form) return;
        form.action = btn.dataset.action || "";
        document.getElementById("edit-ev-title").value = btn.dataset.title || "";
        document.getElementById("edit-ev-description").value = btn.dataset.description || "";
        document.getElementById("edit-ev-date").value = btn.dataset.date || "";
        document.getElementById("edit-ev-time").value = btn.dataset.time || "";
        document.getElementById("edit-ev-category").value = btn.dataset.category || "Personal";
        document.getElementById("edit-ev-completed").checked = btn.dataset.completed === "1";
        if (window.openCozyModal) window.openCozyModal("event-edit-modal");
      });
    });
  }

  bindEditEventButtons();

  inspectorAddBtn?.addEventListener("click", () => {
    if (addEventDateInput && inspector?.dataset.selectedDate) {
      addEventDateInput.value = inspector.dataset.selectedDate;
    }
    if (window.openCozyModal) window.openCozyModal("event-add-modal");
  });

  document.querySelectorAll("[data-calendar-day]").forEach((cell) => {
    cell.addEventListener("click", async () => {
      const dateStr = cell.getAttribute("data-calendar-day");
      const url = cell.getAttribute("data-url");
      if (!url || !dateStr) return;

      document.querySelectorAll(".calendar-day-cell").forEach((c) => {
        c.classList.remove("ring-2", "ring-[var(--accent)]", "border-[var(--accent)]");
        c.classList.add("border-[var(--border-soft)]");
      });
      cell.classList.add("ring-2", "ring-[var(--accent)]", "border-[var(--accent)]");

      if (inspector) inspector.dataset.selectedDate = dateStr;
      if (addEventDateInput) addEventDateInput.value = dateStr;

      try {
        const res = await fetch(url);
        if (!res.ok) return;
        const data = await res.json();
        if (!data.ok) return;

        if (inspectorTitle) inspectorTitle.textContent = data.formatted_date;
        renderInspector(data);
      } catch (err) {
        console.error(err);
      }
    });
  });

  function renderInspector(data) {
    if (!inspectorBody) return;
    const esc = window.escapeCozyHtml || ((s) => s);
    let html = "";

    if (data.mood) {
      html += `
        <div class="p-3 rounded-2xl bg-[var(--bg-soft)] border border-[var(--border-soft)] flex items-center gap-2.5 text-sm">
          <span class="text-xl">${esc(data.mood.emoji)}</span>
          <div>
            <p class="font-medium text-[var(--text-main)]">Mood: ${esc(data.mood.mood)}</p>
            ${data.mood.note ? `<p class="text-xs text-[var(--text-muted)]">${esc(data.mood.note)}</p>` : ""}
          </div>
        </div>
      `;
    }

    html += `<div><h4 class="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)] mb-2">Personal Events</h4>`;
    if (data.events.length) {
      html += `<div class="space-y-2">`;
      data.events.forEach((ev) => {
        html += `
          <div class="p-3 rounded-2xl border border-[var(--border-soft)] bg-[var(--bg-soft)]/50 space-y-1.5">
            <div class="flex items-start justify-between gap-2">
              <div class="flex items-start gap-2 min-w-0">
                <form action="/calendar/events/${ev.id}/toggle" method="POST" class="mt-0.5">
                  <input type="hidden" name="csrf_token" value="${esc(csrfToken)}">
                  <button type="submit" class="w-4 h-4 rounded border border-[var(--cocoa)] flex items-center justify-center ${ev.is_completed ? "bg-[var(--accent)] border-transparent text-white" : ""}">
                    ${ev.is_completed ? "✓" : ""}
                  </button>
                </form>
                <div class="min-w-0">
                  <p class="text-sm font-medium text-[var(--text-main)] ${ev.is_completed ? "line-through opacity-60" : ""}">${esc(ev.title)}</p>
                  <p class="text-xs text-[var(--text-muted)]">${esc(ev.category)}${ev.event_time ? " · " + esc(ev.event_time) : ""}</p>
                </div>
              </div>
              <div class="flex items-center gap-1 shrink-0">
                <button type="button"
                  data-edit-event
                  data-action="/calendar/events/${ev.id}/edit"
                  data-title="${esc(ev.title)}"
                  data-description="${esc(ev.description)}"
                  data-date="${esc(ev.event_date)}"
                  data-time="${esc(ev.event_time)}"
                  data-category="${esc(ev.category)}"
                  data-completed="${ev.is_completed ? "1" : "0"}"
                  class="p-1 text-[var(--text-muted)] hover:text-[var(--text-main)]">✎</button>
                <form action="/calendar/events/${ev.id}/delete" method="POST" data-confirm="Delete event '${esc(ev.title)}'?">
                  <input type="hidden" name="csrf_token" value="${esc(csrfToken)}">
                  <button type="submit" class="p-1 text-[var(--text-muted)] hover:text-rose-600">✕</button>
                </form>
              </div>
            </div>
            ${ev.description ? `<p class="text-xs text-[var(--text-muted)] pl-6">${esc(ev.description)}</p>` : ""}
          </div>
        `;
      });
      html += `</div>`;
    } else {
      html += `<p class="text-xs text-[var(--text-muted)]">No events scheduled for this day.</p>`;
    }
    html += `</div>`;

    html += `
      <div>
        <div class="flex items-center justify-between mb-2">
          <h4 class="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">Memories</h4>
          <a href="/journal/new?date=${encodeURIComponent(data.date)}" class="text-xs text-[var(--cocoa)] hover:underline">+ Write</a>
        </div>
    `;
    if (data.journals.length) {
      html += `<div class="space-y-2">`;
      data.journals.forEach((j) => {
        html += `
          <a href="${esc(j.url)}" class="block p-3 rounded-2xl border border-[var(--border-soft)] bg-[var(--sage-green)]/30 hover:bg-[var(--sage-green)]/50 transition">
            <p class="text-sm font-medium text-[var(--text-main)]">${esc(j.title)}</p>
            <p class="text-xs text-[var(--text-muted)] line-clamp-2 mt-0.5">${esc(j.excerpt)}</p>
          </a>
        `;
      });
      html += `</div>`;
    } else {
      html += `<p class="text-xs text-[var(--text-muted)]">No journal entries on this date.</p>`;
    }
    html += `</div>`;

    if (data.wishlists.length) {
      html += `<div><h4 class="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)] mb-2">Wishlist Target Dates</h4><div class="space-y-2">`;
      data.wishlists.forEach((w) => {
        html += `
          <a href="${esc(w.url)}" class="block p-3 rounded-2xl border border-[var(--border-soft)] bg-[var(--pink-soft)]/35">
            <p class="text-sm font-medium text-[var(--text-main)]">${esc(w.name)}</p>
            <p class="text-xs text-[var(--text-muted)]">${esc(w.status)} · ${esc(w.priority)} priority</p>
          </a>
        `;
      });
      html += `</div></div>`;
    }

    inspectorBody.innerHTML = html;
    bindEditEventButtons();
  }
})();
