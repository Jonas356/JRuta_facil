import { apiRequest, makeCell, makeElement, notify, setBusy } from "./api.js";

const pageSize = 10;
const state = { drivers: [], page: 1 };
const tableBody = document.querySelector("[data-table-body]");
const mobileList = document.querySelector("[data-mobile-list]");
const skeleton = document.querySelector("[data-skeleton]");
const emptyState = document.querySelector("[data-empty]");
const errorPanel = document.querySelector("[data-error]");
const loading = document.querySelector("[data-loading]");
const form = document.getElementById("driver-form");
const modal = document.getElementById("driver-modal");
const docsForm = document.getElementById("driver-doc-form");
const docsModal = document.getElementById("driver-docs-modal");

function licenseStatus(driver) {
  const expiry = new Date(`${driver.licencia_vigencia}T00:00:00`);
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const days = Math.ceil((expiry.getTime() - today.getTime()) / 86400000);
  if (days < 0) return { text: "Vencida", tone: "danger" };
  if (days <= 30) return { text: "Por vencer", tone: "warning" };
  return { text: "Vigente", tone: "ok" };
}

function badge(status) {
  const result = makeElement("span", `rf-badge-semaforo rf-semaforo--${status.tone}`);
  result.append(makeElement("span", "", status.tone === "ok" ? "●" : "▲"), document.createTextNode(` ${status.text}`));
  result.firstChild.setAttribute("aria-hidden", "true");
  return result;
}

function filtered() {
  const query = document.getElementById("driver-search").value.trim().toLowerCase();
  const filter = document.getElementById("driver-status-filter").value;
  return state.drivers.filter(driver => {
    const status = licenseStatus(driver);
    const matchesText = `${driver.nombre} ${driver.licencia_categoria}`.toLowerCase().includes(query);
    const matchesStatus = !filter
      || (filter === "vigente" && status.tone !== "danger")
      || (filter === "vencida" && status.tone === "danger")
      || (filter === "inactivo" && !driver.activo);
    return matchesText && matchesStatus;
  });
}

function actionButton(label, action, id, style = "outline-primary") {
  const button = makeElement("button", `btn btn-sm btn-${style}`, label);
  button.type = "button";
  button.dataset[action] = String(id);
  button.setAttribute("aria-label", `${label} chofer ${id}`);
  return button;
}

function makeCard(driver) {
  const card = makeElement("article", "rf-card rf-mobile-card");
  const head = makeElement("div", "rf-mobile-card-head");
  head.append(makeElement("h2", "rf-mobile-card-title", driver.nombre), badge(licenseStatus(driver)));
  const meta = makeElement("div", "rf-mobile-card-meta");
  for (const [label, value] of [
    ["Categoría", `Licencia ${driver.licencia_categoria}`],
    ["Vence", driver.licencia_vigencia],
    ["Disponibilidad", driver.activo ? "Activo" : "Inactivo"],
  ]) {
    const item = makeElement("div");
    item.append(makeElement("span", "", label), makeElement("strong", "", value));
    meta.append(item);
  }
  card.append(head, meta);
  const actions = makeElement("div", "rf-mobile-card-actions");
  actions.append(actionButton("Documentos", "driverDocs", driver.id, "outline-secondary"));
  if (form) actions.append(actionButton("Editar", "editDriver", driver.id), actionButton("Desactivar", "disableDriver", driver.id, "outline-danger"));
  card.append(actions);
  return card;
}

function makeRow(driver) {
  const row = document.createElement("tr");
  row.append(makeCell(driver.nombre));
  const category = makeCell("");
  category.append(makeElement("span", "rf-license-category", `Cat. ${driver.licencia_categoria}`));
  row.append(category, makeCell(driver.licencia_vigencia));
  const statusCell = makeCell("");
  statusCell.append(badge(licenseStatus(driver)));
  if (!driver.activo) statusCell.append(document.createTextNode(" "), badge({ text: "Inactivo", tone: "danger" }));
  row.append(statusCell);
  const actions = makeCell("", "text-end");
  actions.append(actionButton("Documentos", "driverDocs", driver.id, "outline-secondary"), document.createTextNode(" "));
  if (form) actions.append(actionButton("Editar", "editDriver", driver.id), document.createTextNode(" "), actionButton("Desactivar", "disableDriver", driver.id, "outline-danger"));
  row.append(actions);
  return row;
}

function renderDocuments(documents) {
  const list = document.querySelector("[data-driver-doc-list]");
  if (!documents.length) {
    list.replaceChildren(makeElement("p", "rf-text-muted mb-0", "No hay documentos adicionales registrados."));
    return;
  }
  list.replaceChildren(...documents.map(document => {
    const row = makeElement("div", "rf-parameter-row");
    const copy = makeElement("div");
    copy.append(makeElement("strong", "", document.tipo), makeElement("small", "", `Vence ${document.vence}`));
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    const days = Math.ceil((new Date(`${document.vence}T00:00:00`).getTime() - today.getTime()) / 86400000);
    const status = days < 0
      ? { text: "Vencido", tone: "danger" }
      : days <= 30
        ? { text: "Por vencer", tone: "warning" }
        : { text: "Vigente", tone: "ok" };
    row.append(copy, makeElement("span", `rf-badge-semaforo rf-semaforo--${status.tone}`, status.text));
    return row;
  }));
}

async function openDocuments(driver) {
  document.getElementById("driver-docs-title").textContent = `Documentos · ${driver.nombre}`;
  if (docsForm) docsForm.elements.chofer_id.value = driver.id;
  document.querySelector("[data-driver-doc-error]")?.classList.add("d-none");
  document.querySelector("[data-driver-doc-list]").replaceChildren(makeElement("div", "rf-inline-skeleton"));
  bootstrap.Modal.getOrCreateInstance(docsModal).show();
  try {
    const documents = await apiRequest(`/api/flota/choferes/${driver.id}/documentacion`);
    renderDocuments(documents);
  } catch (error) {
    const panel = document.querySelector("[data-driver-doc-error]");
    panel.textContent = error.message;
    panel.classList.remove("d-none");
    document.querySelector("[data-driver-doc-list]").replaceChildren();
  }
}

function render() {
  const rows = filtered();
  mobileList.replaceChildren(...rows.map(makeCard));
  mobileList.hidden = rows.length === 0;
  const pages = Math.max(1, Math.ceil(rows.length / pageSize));
  state.page = Math.min(state.page, pages);
  tableBody.replaceChildren(...rows.slice((state.page - 1) * pageSize, state.page * pageSize).map(makeRow));
  const summary = document.querySelector("[data-page-summary]");
  if (summary) summary.textContent = `${rows.length ? (state.page - 1) * pageSize + 1 : 0}–${Math.min(state.page * pageSize, rows.length)} de ${rows.length} choferes`;
  const previous = document.querySelector("[data-page-prev]");
  const next = document.querySelector("[data-page-next]");
  if (previous) previous.disabled = state.page <= 1;
  if (next) next.disabled = state.page >= pages;
  emptyState.hidden = rows.length > 0;
}

async function load() {
  loading.hidden = false;
  skeleton.classList.remove("d-none");
  errorPanel.classList.add("d-none");
  try {
    state.drivers = await apiRequest("/api/flota/choferes");
    skeleton.classList.add("d-none");
    loading.hidden = true;
    render();
  } catch (error) {
    skeleton.classList.add("d-none");
    loading.hidden = true;
    errorPanel.classList.remove("d-none");
    errorPanel.querySelector("[data-error-message]").textContent = ` ${error.message}`;
  }
}

function openForEdit(driver) {
  form.elements.id.value = driver.id;
  form.elements.nombre.value = driver.nombre;
  form.elements.licencia_categoria.value = driver.licencia_categoria;
  form.elements.licencia_vigencia.value = driver.licencia_vigencia;
  document.getElementById("driver-modal-title").textContent = "Editar chofer";
  bootstrap.Modal.getOrCreateInstance(modal).show();
}

document.querySelector("[data-refresh]")?.addEventListener("click", load);
document.querySelector("[data-retry]")?.addEventListener("click", load);
document.getElementById("driver-search")?.addEventListener("input", () => { state.page = 1; render(); });
document.getElementById("driver-status-filter")?.addEventListener("change", () => { state.page = 1; render(); });
document.querySelector("[data-page-prev]")?.addEventListener("click", () => { state.page -= 1; render(); });
document.querySelector("[data-page-next]")?.addEventListener("click", () => { state.page += 1; render(); });

document.addEventListener("click", async event => {
  const edit = event.target.closest("[data-edit-driver]");
  const disable = event.target.closest("[data-disable-driver]");
  const docs = event.target.closest("[data-driver-docs]");
  if (docs) {
    const driver = state.drivers.find(item => item.id === Number(docs.dataset.driverDocs));
    if (driver) await openDocuments(driver);
  } else if (edit) {
    const driver = state.drivers.find(item => item.id === Number(edit.dataset.editDriver));
    if (driver) openForEdit(driver);
  } else if (disable && window.confirm("¿Desactivar este chofer?")) {
    try {
      await apiRequest(`/api/flota/choferes/${disable.dataset.disableDriver}`, { method: "DELETE" });
      notify("Chofer desactivado.");
      await load();
    } catch (error) {
      notify(error.message, "danger");
    }
  }
});

form?.addEventListener("submit", async event => {
  event.preventDefault();
  if (!form.checkValidity()) {
    form.classList.add("was-validated");
    return;
  }
  const button = form.querySelector('[type="submit"]');
  const error = form.querySelector("[data-form-error]");
  const values = new FormData(form);
  const payload = {
    nombre: values.get("nombre").trim(),
    licencia_categoria: values.get("licencia_categoria"),
    licencia_vigencia: values.get("licencia_vigencia"),
  };
  setBusy(button, true);
  error.classList.add("d-none");
  try {
    const id = form.elements.id.value;
    await apiRequest(id ? `/api/flota/choferes/${id}` : "/api/flota/choferes", {
      method: id ? "PATCH" : "POST",
      body: JSON.stringify(payload),
    });
    bootstrap.Modal.getOrCreateInstance(modal).hide();
    form.reset();
    form.elements.id.value = "";
    form.classList.remove("was-validated");
    document.getElementById("driver-modal-title").textContent = "Añadir chofer";
    notify(id ? "Chofer actualizado." : "Chofer registrado.");
    await load();
  } catch (requestError) {
    error.textContent = requestError.message;
    error.classList.remove("d-none");
  } finally {
    setBusy(button, false, "Guardando…");
  }
});

docsForm?.addEventListener("submit", async event => {
  event.preventDefault();
  if (!docsForm.reportValidity()) return;
  const button = docsForm.querySelector('[type="submit"]');
  const driverId = docsForm.elements.chofer_id.value;
  const payload = {
    tipo: docsForm.elements.tipo.value.trim(),
    vence: docsForm.elements.vence.value,
  };
  setBusy(button, true, "Añadiendo…");
  try {
    await apiRequest(`/api/flota/choferes/${driverId}/documentacion`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    docsForm.reset();
    notify("Documento añadido.");
    const driver = state.drivers.find(item => item.id === Number(driverId));
    if (driver) await openDocuments(driver);
  } catch (error) {
    const panel = document.querySelector("[data-driver-doc-error]");
    panel.textContent = error.message;
    panel.classList.remove("d-none");
  } finally {
    setBusy(button, false, "Añadiendo…");
  }
});

modal?.addEventListener("hidden.bs.modal", () => {
  form.reset();
  form.elements.id.value = "";
  form.classList.remove("was-validated");
});

load();
