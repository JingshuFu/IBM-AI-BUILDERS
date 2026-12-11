(() => {
  "use strict";

  window.createMapleOverview = function createMapleOverview(root, { openTool, navigate, ledger, toolLabels = {} }) {
    const document = root.ownerDocument;
    const overview = root.id === "maple-overview" ? root : root.querySelector("#maple-overview");
    const fixture = ledger;
    const dollars = new Intl.NumberFormat("en-CA", {
      style: "currency", currency: fixture.currency, minimumFractionDigits: 0, maximumFractionDigits: 2
    });
    const dateLabel = new Intl.DateTimeFormat("en-CA", {
      timeZone: "UTC", month: "short", day: "numeric"
    });
    const sampleDate = new Date(fixture.demo_date + "T00:00:00Z");
    const days = Array.from({ length: 8 }, (_, index) => {
      const date = new Date(sampleDate);
      date.setUTCDate(date.getUTCDate() + index - 7);
      return date.toISOString().slice(0, 10);
    });
    const kpis = [
      ["visits", "Today’s visits"],
      ["unassigned", "Unassigned orders"],
      ["finished", "Completed visits"],
      ["results", "Collected today (CAD)"]
    ];
    let measure = "receipts";
    let selectedDay = fixture.demo_date;
    let blank = true;
    let bookings = [];
    let awaitingDispatch = 0;

    function make(tag, className, text) {
      const element = document.createElement(tag);
      element.className = className;
      if (text !== undefined) element.textContent = text;
      return element;
    }

    const dateText = day => dateLabel.format(new Date(day + "T00:00:00Z"));
    const receiptTotal = rows => rows.reduce((sum, row) => sum + row.amount_cents, 0);
    const distanceTotal = rows => rows.reduce((sum, row) => sum + row.odometer_end_km - row.odometer_start_km, 0);
    const pretty = value => measure === "receipts" ? dollars.format(value / 100) : value + " km";
    const byDay = (rows, day) => rows.filter(row => row.date === day);
    const get = role => overview.querySelector('[data-part="' + role + '"]');

    overview.innerHTML = `
      <div class="ov-kpis" data-part="kpis"></div>
      <div class="ov-grid">
        <div class="ov-main">
          <section class="ov-card ov-schedule" aria-labelledby="ov-schedule-title">
            <div class="ov-head"><h3 id="ov-schedule-title">Technician dispatch</h3>
              <select class="ov-technician" data-part="technician" aria-label="Filter dispatch by technician"></select>
            </div>
            <div class="ov-shift-progress">
              <div><label for="ov-booked-progress">Booked visits completed</label>
                <strong data-part="booked-count"></strong></div>
              <progress id="ov-booked-progress" data-part="booked-progress" value="0" max="1"></progress>
            </div>
            <div class="ov-rows" data-part="schedule"></div>
            <div class="ov-dispatch-footer">
              <button type="button" class="ov-link" data-part="dispatch-queue" data-tool="unassigned"></button>
              <button type="button" class="ov-link" data-tool="calendar">View calendar <span aria-hidden="true">↗</span></button>
            </div>
          </section>
          <section class="ov-card ov-finances" aria-labelledby="ov-figures-title">
            <div class="ov-head">
              <h3 id="ov-figures-title">Operating figures</h3>
              <div class="ov-switch" role="group" aria-label="Chart measure">
                <button type="button" data-measure="receipts" aria-pressed="true">Receipts</button>
                <button type="button" data-measure="trips" aria-pressed="false">Mileage</button>
              </div>
            </div>
            <div class="ov-chart-summary"><strong class="ov-chart-total" data-part="period-total"></strong>
              <span class="ov-muted" data-part="period"></span></div>
            <div class="ov-chart" data-part="chart">
              <div class="ov-axis" data-part="axis" aria-hidden="true"></div>
              <div class="ov-plot" data-part="plot" role="group" aria-label="Select a day to inspect recorded transactions"></div>
            </div>
            <p class="ov-muted" data-part="empty-figures" hidden></p>
            <details class="ov-ledger" data-part="ledger">
              <summary class="ov-ledger-toggle" data-part="ledger-label"></summary>
              <div data-part="ledger-rows"></div>
            </details>
          </section>
        </div>
        <div class="ov-side">
          <section class="ov-card ov-agent" aria-labelledby="ov-agent-title">
            <div class="ov-head"><span class="ov-request-ref" data-part="request-ref"></span>
              <span class="ov-pill" data-part="agent-status"></span></div>
            <h3 id="ov-agent-title" data-part="request-title"></h3>
            <p class="ov-agent-caption" data-part="agent-caption"></p>
            <button type="button" class="ov-primary" data-part="agent-action"><span data-part="agent-action-label"></span>
              <span class="ov-arrow" aria-hidden="true">→</span></button>
          </section>
          <section class="ov-card ov-completion" aria-labelledby="ov-status-title">
            <div class="ov-head"><h3 id="ov-status-title">Service status</h3></div>
            <div class="ov-gauge" data-part="gauge"><div class="ov-gauge-center">
              <strong data-part="percent"></strong><span>Complete</span></div></div>
            <div class="ov-status-list" data-part="status-list"></div>
          </section>
        </div>
      </div>
      <section class="ov-card" data-part="other-tools" hidden>
        <h3 data-part="other-title"></h3><div class="workspace-actions" data-part="other-actions"></div>
      </section>`;

    for (const [tool, label] of kpis) {
      const card = make("button", "ov-kpi");
      card.type = "button";
      card.dataset.tool = tool;
      card.append(make("span", "ov-label", label), make("strong", "ov-value"));
      get("kpis").append(card);
    }

    for (const [status, tool] of [["Completed", "finished"], ["Scheduled", "calendar"], ["Unassigned", "unassigned"]]) {
      const row = make("button", "");
      row.type = "button";
      row.dataset.state = status.toLowerCase();
      row.dataset.tool = tool;
      const dot = make("span", "ov-dot");
      dot.setAttribute("aria-hidden", "true");
      row.append(dot, make("span", "", status), make("strong", ""));
      get("status-list").append(row);
    }

    for (const day of days) {
      const column = make("button", "ov-column");
      column.type = "button";
      column.dataset.day = day;
      const track = make("span", "ov-column-track");
      track.append(make("span", "ov-bar"));
      column.append(track, make("span", "ov-date", dateText(day)));
      get("plot").append(column);
    }

    function updateLedger(rows, total) {
      const dayRows = byDay(rows, selectedDay);
      const records = get("ledger-rows");
      records.replaceChildren();
      get("ledger-label").textContent = dateText(selectedDay) + " · " + pretty(total(dayRows)) + " · View records (" + dayRows.length + ")";
      for (const row of dayRows) {
        const item = make("div", "ov-ledger-row");
        item.append(make("strong", "", row.work_order_id + " · " + pretty(total([row]))),
          make("span", "ov-muted", row.id + " · " + row.source));
        records.append(item);
      }
      if (!dayRows.length) records.append(make("p", "ov-muted", "No records for this day."));
    }

    function renderFigures() {
      const receiptMode = measure === "receipts";
      const rows = blank ? [] : fixture[measure];
      const total = receiptMode ? receiptTotal : distanceTotal;
      for (const button of overview.querySelectorAll("[data-measure]")) {
        button.setAttribute("aria-pressed", String(button.dataset.measure === measure));
      }
      get("period-total").textContent = pretty(total(rows.filter(row => days.includes(row.date))));
      get("period").textContent = blank ? "" : dateText(days[0]) + " – " + dateText(days.at(-1));
      get("chart").hidden = blank;
      get("ledger").hidden = blank;
      get("empty-figures").hidden = !blank;
      if (blank) {
        get("empty-figures").textContent = receiptMode ? "Your first recorded payment will appear here." : "Your first recorded trip will appear here.";
        return;
      }

      const dayTotals = days.map(day => total(byDay(rows, day)));
      const max = Math.max(...dayTotals, 1);
      const interval = 10 ** Math.floor(Math.log10(max)) / 2;
      const ceiling = Math.ceil(max / interval) * interval;
      get("axis").replaceChildren(...[ceiling, ceiling / 2, 0].map(value => make("span", "", pretty(value))));
      for (const [index, column] of [...get("plot").children].entries()) {
        const amount = dayTotals[index];
        column.style.setProperty("--bar-height", (100 * amount / ceiling) + "%");
        column.dataset.empty = String(amount === 0);
        column.setAttribute("aria-pressed", String(days[index] === selectedDay));
        const description = dateText(days[index]) + ", " + pretty(amount) + (receiptMode ? " in receipts" : " driven");
        column.setAttribute("aria-label", description);
        column.title = description;
      }
      updateLedger(rows, total);
    }

    function setDispatchRecords(visits, unassigned) {
      bookings = visits;
      awaitingDispatch = unassigned;
      const select = get("technician");
      const previous = select.value;
      const technicians = [...new Set(visits.map(visit => visit.technician))];
      select.replaceChildren(new Option("All technicians", ""), ...technicians.map(name => new Option(name, name)));
      if (technicians.includes(previous)) select.value = previous;
      select.disabled = !technicians.length;
      renderSchedule();
    }

    function renderSchedule() {
      const technician = get("technician").value;
      const visible = technician ? bookings.filter(visit => visit.technician === technician) : bookings;
      const completed = visible.filter(visit => visit.status === "Completed").length;
      get("booked-count").textContent = completed + " / " + visible.length;
      get("booked-progress").max = Math.max(visible.length, 1);
      get("booked-progress").value = completed;
      get("booked-progress").setAttribute("aria-valuetext", completed + " of " + visible.length + " booked visits completed");
      const queue = get("dispatch-queue");
      queue.hidden = Boolean(technician) || awaitingDispatch === 0;
      queue.textContent = awaitingDispatch + (awaitingDispatch === 1 ? " work order" : " work orders") + " awaiting assignment";
      const list = get("schedule");
      list.replaceChildren();
      if (!visible.length) {
        list.append(make("p", "ov-muted", "Your first scheduled visit will appear here."));
        return;
      }
      for (const visit of visible) {
        const row = make("button", "ov-row");
        row.type = "button";
        row.dataset.tool = "calendar";
        if (visit.id) row.dataset.order = visit.id;
        const name = make("span", "ov-row-name", visit.site);
        name.append(make("small", "ov-muted", visit.technician));
        const badge = make("span", "ov-status", visit.status);
        badge.dataset.state = visit.status.toLowerCase();
        row.append(make("span", "ov-row-time", visit.time), name, badge);
        list.append(row);
      }
    }
    get("technician").addEventListener("change", renderSchedule);

    overview.addEventListener("click", event => {
      const button = event.target.closest("button");
      if (!button || !overview.contains(button)) return;
      if (button.dataset.tool) return openTool(button.dataset.tool, button.dataset.order);
      if (button.dataset.route) return navigate(button.dataset.route);
      if (button.dataset.customize) return document.getElementById("maple-personalize").click();
      if (button.dataset.measure) {
        measure = button.dataset.measure;
      } else if (button.dataset.day) {
        selectedDay = button.dataset.day;
        get("ledger").open = true;
      } else return;
      renderFigures();
    });

    function render(snapshot) {
      blank = snapshot.blank;
      const {visits, unassigned, completed} = snapshot.counts;
      const status = snapshot.statusCounts;
      const cash = blank ? 0 : receiptTotal(byDay(fixture.receipts, fixture.demo_date));
      const values = new Map([["visits", visits], ["unassigned", unassigned], ["finished", completed],
        ["results", dollars.format(cash / 100)]]);
      const pins = snapshot.layout;
      const orderedKpis = [...get("kpis").children].sort((a, b) => pins.indexOf(a.dataset.tool) - pins.indexOf(b.dataset.tool));
      for (const card of orderedKpis) {
        card.hidden = !pins.includes(card.dataset.tool);
        card.querySelector(".ov-value").textContent = values.get(card.dataset.tool);
        get("kpis").append(card);
      }
      get("kpis").hidden = orderedKpis.every(card => card.hidden);
      for (const [section, key] of [[".ov-finances", "results"], [".ov-schedule", "calendar"],
                                    [".ov-agent", "shortcut"], [".ov-completion", "visits"]]) {
        overview.querySelector(section).hidden = !pins.includes(key);
      }
      const columns = [...overview.querySelectorAll(".ov-grid > div")];
      for (const column of columns) column.hidden = [...column.children].every(card => card.hidden);
      overview.querySelector(".ov-grid").hidden = columns.every(column => column.hidden);
      overview.querySelector(".ov-grid").dataset.single = String(columns.some(column => column.hidden));
      const otherTools = get("other-tools");
      otherTools.hidden = !get("kpis").hidden || !overview.querySelector(".ov-grid").hidden;
      if (!otherTools.hidden) {
        get("other-title").textContent = pins.length ? "Pinned tools" : "Your dashboard is empty";
        const actions = get("other-actions");
        actions.replaceChildren();
        for (const key of pins) {
          const title = toolLabels[key] || key;
          const link = make("button", "outline", title);
          link.type = "button";
          link.dataset.tool = key;
          actions.append(link);
        }
        if (!pins.length) {
          const customize = make("button", "outline", "Choose dashboard tools");
          customize.type = "button";
          customize.dataset.customize = "true";
          actions.append(customize);
        }
      }
      const percent = visits ? 100 * status.completed / visits : 0;
      get("percent").textContent = Math.round(percent) + "%";
      get("gauge").style.setProperty("--complete-end", percent + "%");
      get("gauge").style.setProperty("--scheduled-end", (visits ? 100 * (status.completed + status.scheduled) / visits : 0) + "%");
      get("gauge").dataset.empty = String(visits === 0);
      overview.querySelectorAll(".ov-status-list strong").forEach((value, index) => {
        value.textContent = [status.completed, status.scheduled, status.unassigned][index];
      });
      const ticket = snapshot.ticket;
      get("request-ref").textContent = ticket.ref;
      get("request-title").textContent = ticket.title;
      get("agent-status").textContent = ticket.status;
      get("agent-caption").textContent = ticket.caption;
      get("agent-action-label").textContent = ticket.label;
      get("agent-action").dataset.route = ticket.action;
      renderFigures();
      setDispatchRecords(snapshot.bookings, unassigned);
    }
    return { render };
  };
})();
