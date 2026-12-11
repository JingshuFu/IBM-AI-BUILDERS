(() => {
  "use strict";
  const root = document.documentElement;
  const theme = document.getElementById("maple-theme");
  function labelTheme() {
    const label = root.dataset.theme === "dark" ? "Switch to light theme" : "Switch to dark theme";
    theme.title = label;
    theme.setAttribute("aria-label", label);
  }
  labelTheme();
  theme.addEventListener("click", () => {
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    try { localStorage.setItem("maple-appearance", root.dataset.theme); } catch {}
    labelTheme();
  });

  const dataNode = document.getElementById("desk-data");
  if (dataNode) {
    const data = JSON.parse(dataNode.textContent);
    const desk = window.createMapleOverview(document.getElementById("maple-overview"), {
      ledger: data.ledger, toolLabels: data.labels,
      openTool(key, order) {
        if (order) {
          const url = new URL(data.calendar, location.origin);
          url.searchParams.set("order", order);
          location.assign(url);
        } else if (data.urls[key]) location.assign(data.urls[key]);
      },
      navigate: url => location.assign(url)
    });
    desk.render(data.snapshot);
    const filters = ["today-complete", "booked", "today-unassigned"];
    document.querySelectorAll(".ov-status-list button").forEach((btn, i) => { btn.dataset.tool = filters[i]; });
  }
  const list = document.querySelector(".pin-order");
  if (list) {
    const update = () => [...list.children].forEach((row,i) => {
      row.querySelector('[data-move="-1"]').disabled = i === 0;
      row.querySelector('[data-move="1"]').disabled = i === list.children.length - 1;
    });
    update();
    list.addEventListener("click", event => {
      const btn = event.target.closest("[data-move]");
      if (!btn) return;
      const row = btn.closest("li");
      if (btn.dataset.move === "-1" && row.previousElementSibling) row.previousElementSibling.before(row);
      if (btn.dataset.move === "1" && row.nextElementSibling) row.nextElementSibling.after(row);
      update();
      (btn.disabled ? row.querySelector("input") : btn).focus();
    });
  }
})();
