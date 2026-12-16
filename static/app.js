const labels = {
  players: "Players",
  coaches: "Coaches",
  training: "Training schedule",
  matches: "Matches",
  performances: "Performance",
  payments: "Payments",
  feedback: "Feedback",
};
const singulars = {
  players: "player",
  coaches: "coach",
  training: "training session",
  matches: "match",
  performances: "performance",
  payments: "payment",
  feedback: "feedback",
};
const csrfToken = document.querySelector('meta[name="csrf-token"]').content;
const root = document.getElementById("view-root");
const primaryAction = document.getElementById("primary-action");
let activeView = "overview";
let activeFields = [];
let editingId = null;
let toastTimer;

const icons = {
  players: "♙",
  coaches: "♧",
  training: "◷",
  matches: "◎",
  performances: "↗",
  payments: "＄",
  feedback: "☆",
};

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[character]);
}

async function api(url, options = {}) {
  const response = await fetch(url, {
    ...options,
    headers: {
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...(options.method && options.method !== "GET" ? { "X-CSRF-Token": csrfToken } : {}),
      ...options.headers,
    },
  });
  const result = await response.json();
  if (response.status === 401) {
    window.location.assign("/login");
    throw new Error("Please sign in again.");
  }
  if (!response.ok) throw new Error(result.error || "Something went wrong.");
  return result;
}

function showToast(message) {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.classList.add("visible");
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => toast.classList.remove("visible"), 2800);
}

function humanize(value) {
  if (value === null || value === undefined || value === "") return "—";
  return String(value).replace("T", " ");
}

function renderTable(rows, fields, resource) {
  const headers = fields.map((field) => `<th>${escapeHtml(field.label)}</th>`).join("");
  const body = rows.length
    ? rows.map((row) => `<tr>${fields.map((field) =>
        `<td>${escapeHtml(humanize(row[field.key]))}</td>`
      ).join("")}<td class="row-actions">
        <button class="text-action" data-edit="${escapeHtml(row.id)}">Edit</button>
        <button class="text-action text-danger" data-delete="${escapeHtml(row.id)}">Delete</button>
      </td></tr>`).join("")
    : `<tr><td class="empty-cell" colspan="${fields.length + 1}">No records yet. Add your first ${escapeHtml(singulars[resource])}.</td></tr>`;
  root.innerHTML = `<section class="panel table-panel">
    <div class="panel-heading"><div><h2>${escapeHtml(labels[resource])}</h2><p class="muted">${rows.length} ${rows.length === 1 ? "record" : "records"} shown</p></div>
    <div class="table-tools"><input id="table-search" class="search-input" type="search" placeholder="Search records..." aria-label="Search records"><span class="table-count">${rows.length} total</span></div></div>
    <div class="table-scroll"><table><thead><tr>${headers}<th><span class="sr-only">Actions</span></th></tr></thead><tbody>${body}</tbody></table></div>
  </section>`;
  document.getElementById("table-search").addEventListener("input", (event) => {
    const query = event.target.value.toLowerCase();
    root.querySelectorAll("tbody tr").forEach((row) => {
      row.hidden = !row.textContent.toLowerCase().includes(query);
    });
  });
  root.querySelectorAll("[data-edit]").forEach((button) => {
    button.addEventListener("click", () => openModal(resource, rows.find((row) => String(row.id) === button.dataset.edit)).catch((error) => showToast(error.message)));
  });
  root.querySelectorAll("[data-delete]").forEach((button) => {
    button.addEventListener("click", () => removeRecord(resource, button.dataset.delete));
  });
}

async function loadResource(resource) {
  const response = await api(`/api/${resource}`);
  activeFields = response.fields;
  const rows = response.rows.map((row) => ({ ...row, id: row[resource === "training" ? "training_id" : resource === "players" ? "player_id" : resource === "coaches" ? "coach_id" : resource === "matches" ? "match_id" : resource === "performances" ? "performance_id" : resource === "payments" ? "payment_id" : "feedback_id"] }));
  const columns = {
    players: ["Name", "Playing role", "Phone", "Email", "Joining date"],
    coaches: ["Name", "Specialization", "Experience (years)", "Phone", "Email"],
    training: ["Training date", "Start time", "End time", "Training type", "Venue"],
    matches: ["Match date", "Opponent", "Match type", "Result", "Venue"],
    performances: ["Player ID", "Match ID", "Runs", "Wickets", "Strike rate"],
    payments: ["Player ID", "Payment date", "Amount", "Payment type", "Status"],
    feedback: ["Player ID", "Feedback date", "Rating (1–5)", "Comments"],
  };
  renderTable(rows, columns[resource].map((label, index) => ({
    label,
    key: response.fields.find((field) => field.label === label)?.key
      || (resource === "training" && label === "Start time" ? "strtime" : ""),
  })).filter((column) => column.key), resource);
}

function statCard(label, value, note, icon) {
  return `<article class="stat-card"><div class="stat-top"><span class="stat-icon">${icon}</span><span class="stat-note">${note}</span></div><p>${label}</p><strong>${value}</strong></article>`;
}

async function loadOverview() {
  const response = await api("/api/summary");
  const counts = response.counts;
  const dateText = new Intl.DateTimeFormat("en", { weekday: "long", month: "long", day: "numeric" }).format(new Date());
  document.getElementById("today-label").textContent = dateText;
  root.innerHTML = `<div class="stats-grid">
    ${statCard("Academy players", counts.players, "Academy roster", "♙")}
    ${statCard("Coaching team", counts.coaches, "Dedicated coaches", "♧")}
    ${statCard("Upcoming sessions", counts.training, "Scheduled sessions", "◷")}
    ${statCard("Fees collected", new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(counts.revenue), "Paid fees to date", "↗")}
  </div>
  <div class="overview-grid">
    <section class="panel upcoming-panel"><div class="panel-heading"><div><p class="eyebrow">ON THE CALENDAR</p><h2>Upcoming training</h2></div><button class="text-action" data-open-view="training">View schedule →</button></div>
      ${response.upcoming.length ? `<div class="upcoming-list">${response.upcoming.map((item) => `<article class="upcoming-item"><div class="date-tile"><strong>${escapeHtml(new Date(`${item.training_day}T00:00:00`).getDate())}</strong><span>${escapeHtml(new Intl.DateTimeFormat("en", { month: "short" }).format(new Date(`${item.training_day}T00:00:00`)))}</span></div><div><strong>${escapeHtml(item.training_type)}</strong><p>${escapeHtml(item.venue)} · ${escapeHtml(item.strtime)}–${escapeHtml(item.end_time)}</p></div><span class="upcoming-arrow">↗</span></article>`).join("")}</div>` : `<div class="empty-state"><span class="empty-icon">◷</span><strong>No upcoming sessions</strong><p>Add a training session to see it here.</p><button class="button button-quiet" data-open-view="training">Open schedule</button></div>`}
    </section>
    <section class="welcome-panel"><div class="welcome-mark">B</div><p class="eyebrow">YOUR ACADEMY, IN PLAY</p><h2>Small steps.<br><em>Big innings.</em></h2><p>Keep your roster organized, your sessions on track and your players growing.</p><button class="button button-light" data-open-view="players">Explore your roster <span>→</span></button><div class="field-lines"></div></section>
  </div>
  <section class="quick-actions"><div><p class="eyebrow">MOVE THE GAME FORWARD</p><h2>Quick actions</h2></div><div class="quick-grid">
    ${["players", "training", "matches", "payments"].map((item) => `<button class="quick-action" data-quick-add="${item}"><span class="quick-icon">${icons[item]}</span><span><strong>Add ${singulars[item]}</strong><small>Keep your academy up to date</small></span><b>＋</b></button>`).join("")}
  </div></section>`;
  root.querySelectorAll("[data-open-view]").forEach((button) => button.addEventListener("click", () => setView(button.dataset.openView)));
  root.querySelectorAll("[data-quick-add]").forEach((button) => button.addEventListener("click", () => openModal(button.dataset.quickAdd).catch((error) => showToast(error.message))));
}

function setView(view) {
  activeView = view;
  document.querySelectorAll(".nav-link[data-view]").forEach((link) => link.classList.toggle("active", link.dataset.view === view));
  const title = view === "overview" ? "Overview" : labels[view];
  document.getElementById("breadcrumb-current").textContent = title;
  document.getElementById("page-title").textContent = view === "overview" ? "Good morning, Coach." : title;
  document.getElementById("page-eyebrow").textContent = view === "overview" ? "YOUR ACADEMY AT A GLANCE" : "MANAGE YOUR ACADEMY";
  document.getElementById("page-description").textContent = view === "overview"
    ? "Here’s what’s happening across your academy today."
    : `Keep your ${title.toLowerCase()} organized and up to date.`;
  primaryAction.innerHTML = `<span>＋</span> Add ${view === "overview" ? "player" : singulars[view]}`;
  if (view === "overview") loadOverview().catch(showError);
  else loadResource(view).catch(showError);
  document.getElementById("sidebar").classList.remove("sidebar-open");
}

function showError(error) {
  root.innerHTML = `<div class="error-panel"><strong>Couldn’t load this view</strong><p>${escapeHtml(error.message)}</p><button class="button button-quiet" onclick="window.location.reload()">Try again</button></div>`;
}

async function openModal(resource, record = null) {
  activeView = resource;
  editingId = record?.id ?? null;
  const { fields: recordFields } = await api(`/api/${resource}`);
  activeFields = recordFields;
  const optionFields = recordFields.filter((field) => field.options_resource);
  const optionResults = await Promise.all(optionFields.map((field) =>
    api(`/api/options/${field.options_resource}`)
  ));
  const optionsByField = new Map(optionFields.map((field, index) => [
    field.key,
    optionResults[index].rows,
  ]));
  const modal = document.getElementById("modal-backdrop");
  document.getElementById("modal-title").textContent = `${editingId ? "Edit" : "Add"} ${singulars[resource]}`;
  document.getElementById("record-error").textContent = "";
  document.getElementById("record-submit").innerHTML = `${editingId ? "Save changes" : "Save record"} <span aria-hidden="true">→</span>`;
  const fields = document.getElementById("record-fields");
  fields.innerHTML = activeFields.map((field) => {
    const value = record?.[field.key] ?? "";
    const span = field.type === "textarea" ? " form-field-wide" : "";
    const inputType = field.type === "decimal" ? "number" : field.type;
    const options = optionsByField.get(field.key);
    const input = options
      ? `<select id="field-${escapeHtml(field.key)}" name="${escapeHtml(field.key)}" ${field.required ? "required" : ""}><option value="">Select ${escapeHtml(field.label.toLowerCase())}</option>${options.map((option) => `<option value="${escapeHtml(option.id)}" ${String(option.id) === String(value) ? "selected" : ""}>${escapeHtml(option.label)} · #${escapeHtml(option.id)}</option>`).join("")}</select>`
      : field.type === "textarea"
      ? `<textarea id="field-${escapeHtml(field.key)}" name="${escapeHtml(field.key)}" rows="3" ${field.required ? "required" : ""}>${escapeHtml(value)}</textarea>`
      : `<input id="field-${escapeHtml(field.key)}" name="${escapeHtml(field.key)}" type="${escapeHtml(inputType)}" value="${escapeHtml(field.type === "datetime-local" ? String(value).slice(0, 16) : value)}" ${field.required ? "required" : ""} ${field.type === "decimal" ? 'step="any"' : field.type === "number" ? 'step="1"' : ""}>`;
    return `<label class="form-field${span}" for="field-${escapeHtml(field.key)}"><span>${escapeHtml(field.label)}${field.required ? ' <i>*</i>' : ""}</span>${input}</label>`;
  }).join("");
  modal.hidden = false;
  fields.querySelector("input, textarea")?.focus();
}

function closeModal() {
  document.getElementById("modal-backdrop").hidden = true;
  document.getElementById("record-form").reset();
  editingId = null;
}

async function removeRecord(resource, id) {
  if (!window.confirm("Delete this record? This can’t be undone.")) return;
  try {
    await api(`/api/${resource}/${id}`, { method: "DELETE" });
    showToast("Record deleted.");
    setView(resource);
  } catch (error) {
    showToast(error.message);
  }
}

document.querySelectorAll(".nav-link[data-view]").forEach((button) => {
  button.addEventListener("click", () => setView(button.dataset.view));
});
primaryAction.addEventListener("click", () => openModal(activeView === "overview" ? "players" : activeView).catch((error) => showToast(error.message)));
document.getElementById("mobile-menu").addEventListener("click", () => document.getElementById("sidebar").classList.toggle("sidebar-open"));
document.getElementById("modal-close").addEventListener("click", closeModal);
document.getElementById("modal-cancel").addEventListener("click", closeModal);
document.getElementById("modal-backdrop").addEventListener("click", (event) => {
  if (event.target.id === "modal-backdrop") closeModal();
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeModal();
});
document.getElementById("record-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const values = Object.fromEntries(new FormData(form).entries());
  try {
    await api(editingId ? `/api/${activeView}/${editingId}` : `/api/${activeView}`, {
      method: editingId ? "PUT" : "POST",
      body: JSON.stringify(values),
    });
    closeModal();
    showToast(editingId ? "Changes saved." : "Record added.");
    setView(activeView);
  } catch (error) {
    document.getElementById("record-error").textContent = error.message;
  }
});
document.getElementById("signout").addEventListener("click", async () => {
  try {
    await api("/api/logout", { method: "POST" });
    window.location.assign("/login");
  } catch (error) {
    showToast(error.message);
  }
});

setView("overview");
