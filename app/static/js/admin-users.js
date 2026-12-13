import { apiRequest, makeCell, makeElement, notify, setBusy } from "./api.js";

const form = document.getElementById("user-form");
const modal = document.getElementById("user-modal");
const tableBody = document.querySelector("[data-table-body]");
const mobileList = document.querySelector("[data-mobile-list]");
const skeleton = document.querySelector("[data-skeleton]");
const empty = document.querySelector("[data-empty]");
const errorPanel = document.querySelector("[data-error]");
const loading = document.querySelector("[data-loading]");
const state = { users: [] };

function roleBadge(role) {
  return makeElement("span", "rf-role-pill", role);
}

function userActions(user) {
  const actions = makeElement("div", "rf-mobile-card-actions");
  const edit = makeElement("button", "btn btn-sm btn-outline-primary", "Editar");
  edit.type = "button";
  edit.dataset.editUser = String(user.id);
  edit.setAttribute("aria-label", `Editar usuario ${user.nombre}`);
  const disable = makeElement("button", "btn btn-sm btn-outline-danger", user.activo ? "Desactivar" : "Inactivo");
  disable.type = "button";
  disable.disabled = !user.activo;
  disable.dataset.disableUser = String(user.id);
  disable.setAttribute("aria-label", `Desactivar usuario ${user.nombre}`);
  actions.append(edit, disable);
  return actions;
}

function makeCard(user) {
  const card = makeElement("article", "rf-card rf-mobile-card");
  const head = makeElement("div", "rf-mobile-card-head");
  head.append(makeElement("h2", "rf-mobile-card-title", user.nombre));
  const status = makeElement("span", `rf-badge-semaforo ${user.activo ? "rf-semaforo--ok" : "rf-semaforo--danger"}`, user.activo ? "Activo" : "Inactivo");
  head.append(status);
  card.append(head, makeElement("p", "rf-text-muted mt-2 mb-2", user.email));
  const roles = makeElement("div", "rf-role-list");
  user.roles.forEach(role => roles.append(roleBadge(role)));
  card.append(roles, userActions(user));
  return card;
}

function makeRow(user) {
  const row = document.createElement("tr");
  row.append(makeCell(user.nombre), makeCell(user.email));
  const rolesCell = makeCell("");
  const roles = makeElement("div", "rf-role-list");
  user.roles.forEach(role => roles.append(roleBadge(role)));
  rolesCell.append(roles);
  row.append(rolesCell);
  const statusCell = makeCell("");
  statusCell.append(makeElement("span", `rf-badge-semaforo ${user.activo ? "rf-semaforo--ok" : "rf-semaforo--danger"}`, user.activo ? "Activo" : "Inactivo"));
  row.append(statusCell);
  const actions = makeCell("", "text-end");
  const buttons = userActions(user);
  actions.append(...buttons.children);
  row.append(actions);
  return row;
}

function render() {
  const query = document.getElementById("user-search").value.trim().toLowerCase();
  const users = state.users.filter(user => `${user.nombre} ${user.email}`.toLowerCase().includes(query));
  tableBody.replaceChildren(...users.map(makeRow));
  mobileList.replaceChildren(...users.map(makeCard));
  mobileList.hidden = users.length === 0;
  empty.hidden = users.length > 0;
  const summary = document.querySelector("[data-page-summary]");
  if (summary) summary.textContent = `${users.length} usuario${users.length === 1 ? "" : "s"}`;
}

async function load() {
  loading.hidden = false;
  skeleton.classList.remove("d-none");
  errorPanel.classList.add("d-none");
  try {
    state.users = await apiRequest("/api/admin/usuarios");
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

function setForm(user = null) {
  form.reset();
  form.elements.id.value = user?.id || "";
  form.elements.nombre.value = user?.nombre || "";
  form.elements.email.value = user?.email || "";
  form.elements.email.readOnly = Boolean(user);
  form.elements.password.required = !user;
  form.elements.password.value = "";
  form.elements.activo.checked = user?.activo ?? true;
  for (const input of form.querySelectorAll('input[name="roles"]')) {
    input.checked = user ? user.roles.includes(input.value) : input.value === "Operador";
  }
  document.getElementById("user-modal-title").textContent = user ? "Editar usuario" : "Añadir usuario";
  form.querySelector('[type="submit"]').textContent = user ? "Guardar cambios" : "Crear usuario";
  form.querySelector("[data-password-help]").textContent = user
    ? "Déjala vacía para conservar la contraseña actual."
    : "Mínimo 12 caracteres.";
}

function chosenRoles() {
  return [...form.querySelectorAll('input[name="roles"]:checked')].map(input => input.value);
}

document.querySelector("[data-refresh]")?.addEventListener("click", load);
document.querySelector("[data-retry]")?.addEventListener("click", load);
document.getElementById("user-search")?.addEventListener("input", render);
document.querySelector('[data-bs-target="#user-modal"]')?.addEventListener("click", () => setForm());

document.addEventListener("click", async event => {
  const edit = event.target.closest("[data-edit-user]");
  const disable = event.target.closest("[data-disable-user]");
  if (edit) {
    const user = state.users.find(item => item.id === Number(edit.dataset.editUser));
    if (user) {
      setForm(user);
      bootstrap.Modal.getOrCreateInstance(modal).show();
    }
  } else if (disable && window.confirm("¿Desactivar este usuario?")) {
    try {
      await apiRequest(`/api/admin/usuarios/${disable.dataset.disableUser}`, { method: "DELETE" });
      notify("Usuario desactivado.");
      await load();
    } catch (error) {
      notify(error.message, "danger");
    }
  }
});

form.addEventListener("submit", async event => {
  event.preventDefault();
  if (!form.checkValidity()) {
    form.classList.add("was-validated");
    return;
  }
  const button = form.querySelector('[type="submit"]');
  const error = form.querySelector("[data-form-error]");
  const id = form.elements.id.value;
  const payload = {
    nombre: form.elements.nombre.value.trim(),
    roles: chosenRoles(),
  };
  if (!id) {
    payload.email = form.elements.email.value.trim();
    payload.password = form.elements.password.value;
  } else {
    payload.activo = form.elements.activo.checked;
    if (form.elements.password.value) payload.password = form.elements.password.value;
  }
  if (!payload.roles.length) {
    error.textContent = "Selecciona al menos un rol.";
    error.classList.remove("d-none");
    return;
  }
  setBusy(button, true, id ? "Guardando…" : "Creando…");
  error.classList.add("d-none");
  try {
    if (id) {
      await apiRequest(`/api/admin/usuarios/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ nombre: payload.nombre, activo: payload.activo, ...(payload.password ? { password: payload.password } : {}) }),
      });
      await apiRequest(`/api/admin/usuarios/${id}/roles`, {
        method: "PUT",
        body: JSON.stringify({ roles: payload.roles }),
      });
    } else {
      await apiRequest("/api/admin/usuarios", { method: "POST", body: JSON.stringify(payload) });
    }
    bootstrap.Modal.getOrCreateInstance(modal).hide();
    notify(id ? "Usuario actualizado." : "Usuario creado.");
    await load();
  } catch (requestError) {
    error.textContent = requestError.message;
    error.classList.remove("d-none");
  } finally {
    setBusy(button, false);
  }
});

modal.addEventListener("hidden.bs.modal", () => {
  setForm();
  form.classList.remove("was-validated");
});

load();
