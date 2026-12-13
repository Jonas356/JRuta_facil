import { apiRequest, makeElement, notify, setBusy } from "./api.js";

const parameterList = document.querySelector("[data-parameters]");
const fuelList = document.querySelector("[data-fuel-prices]");
const errorPanel = document.querySelector("[data-error]");
const loading = document.querySelector("[data-loading]");
const parameterForm = document.getElementById("parameter-form");
const fuelForm = document.getElementById("fuel-form");
const agencyForm = document.getElementById("agency-form");

function parameterRow(parameter) {
  const row = makeElement("div", "rf-parameter-row");
  const label = makeElement("div");
  label.append(
    makeElement("strong", "", parameter.clave.replaceAll("_", " ")),
    makeElement("small", "", parameter.clave),
  );
  const value = makeElement("div", "rf-parameter-value", `Bs ${Number(parameter.valor).toFixed(2)}`);
  const actions = makeElement("div", "d-flex align-items-center gap-2");
  const update = makeElement("button", "btn btn-sm btn-outline-primary", "Editar");
  update.type = "button";
  update.dataset.updateParameter = parameter.clave;
  update.dataset.value = String(parameter.valor);
  const remove = makeElement("button", "btn btn-sm btn-outline-danger", "Eliminar");
  remove.type = "button";
  remove.dataset.deleteParameter = parameter.clave;
  remove.setAttribute("aria-label", `Eliminar parámetro ${parameter.clave}`);
  actions.append(value, update, remove);
  row.append(label, actions);
  return row;
}

function fuelRow(item) {
  const row = makeElement("div", "rf-parameter-row");
  const label = makeElement("div");
  label.append(
    makeElement("strong", "", item.combustible),
    makeElement("small", "", `Vigente desde ${item.vigente_desde}`),
  );
  row.append(label, makeElement("span", "rf-parameter-value", `Bs ${Number(item.precio).toFixed(2)}/L`));
  return row;
}

async function load() {
  loading.hidden = false;
  errorPanel.classList.add("d-none");
  try {
    const [parameters, prices, agency] = await Promise.all([
      apiRequest("/api/admin/parametros"),
      apiRequest("/api/admin/combustibles"),
      apiRequest("/api/admin/empresa/base"),
    ]);
    parameterList.replaceChildren(...(parameters.length ? parameters.map(parameterRow) : [makeElement("p", "rf-text-muted", "Aún no hay parámetros configurados.")]));
    fuelList.replaceChildren(...(prices.length ? prices.map(fuelRow) : [makeElement("p", "rf-text-muted", "No hay precios registrados.")]));
    agencyForm.elements.direccion_base_agencia.value = agency.direccion_base_agencia || "";
    agencyForm.elements.latitud.value = agency.latitud ?? "";
    agencyForm.elements.longitud.value = agency.longitud ?? "";
    loading.hidden = true;
  } catch (error) {
    loading.hidden = true;
    errorPanel.classList.remove("d-none");
    errorPanel.querySelector("[data-error-message]").textContent = ` ${error.message}`;
  }
}

parameterForm.addEventListener("submit", async event => {
  event.preventDefault();
  if (!parameterForm.reportValidity()) return;
  const button = parameterForm.querySelector('[type="submit"]');
  const key = parameterForm.elements.clave.value.trim();
  const value = Number(parameterForm.elements.valor.value);
  setBusy(button, true);
  try {
    await apiRequest(`/api/admin/parametros/${encodeURIComponent(key)}`, {
      method: "PUT",
      body: JSON.stringify({ valor: value }),
    });
    parameterForm.reset();
    notify("Parámetro guardado.");
    await load();
  } catch (error) {
    notify(error.message, "danger");
  } finally {
    setBusy(button, false);
  }
});

fuelForm.addEventListener("submit", async event => {
  event.preventDefault();
  if (!fuelForm.reportValidity()) return;
  const button = fuelForm.querySelector('[type="submit"]');
  const payload = {
    combustible: fuelForm.elements.combustible.value,
    precio: Number(fuelForm.elements.precio.value),
    vigente_desde: fuelForm.elements.vigente_desde.value,
  };
  setBusy(button, true, "Registrando…");
  try {
    await apiRequest("/api/admin/combustibles", { method: "POST", body: JSON.stringify(payload) });
    fuelForm.reset();
    notify("Precio de combustible registrado.");
    await load();
  } catch (error) {
    notify(error.message, "danger");
  } finally {
    setBusy(button, false, "Registrando…");
  }
});

agencyForm.addEventListener("submit", async event => {
  event.preventDefault();
  if (!agencyForm.reportValidity()) return;
  const button = agencyForm.querySelector('[type="submit"]');
  const payload = {
    direccion_base_agencia: agencyForm.elements.direccion_base_agencia.value.trim(),
    latitud: Number(agencyForm.elements.latitud.value),
    longitud: Number(agencyForm.elements.longitud.value),
  };
  setBusy(button, true, "Actualizando…");
  try {
    await apiRequest("/api/admin/empresa/base", { method: "PUT", body: JSON.stringify(payload) });
    notify("Base de la agencia actualizada.");
  } catch (error) {
    notify(error.message, "danger");
  } finally {
    setBusy(button, false, "Actualizando…");
  }
});

document.addEventListener("click", async event => {
  const update = event.target.closest("[data-update-parameter]");
  const remove = event.target.closest("[data-delete-parameter]");
  if (update) {
    const next = window.prompt(`Nuevo valor para ${update.dataset.updateParameter}`, update.dataset.value);
    if (next === null) return;
    const value = Number(next);
    if (!Number.isFinite(value) || value < 0) {
      notify("Ingresa un monto válido mayor o igual a cero.", "danger");
      return;
    }
    try {
      await apiRequest(`/api/admin/parametros/${encodeURIComponent(update.dataset.updateParameter)}`, {
        method: "PUT",
        body: JSON.stringify({ valor: value }),
      });
      notify("Parámetro actualizado.");
      await load();
    } catch (error) {
      notify(error.message, "danger");
    }
  } else if (remove && window.confirm(`¿Eliminar el parámetro ${remove.dataset.deleteParameter}?`)) {
    try {
      await apiRequest(`/api/admin/parametros/${encodeURIComponent(remove.dataset.deleteParameter)}`, { method: "DELETE" });
      notify("Parámetro eliminado.");
      await load();
    } catch (error) {
      notify(error.message, "danger");
    }
  }
});

document.querySelector("[data-retry]")?.addEventListener("click", load);
load();
