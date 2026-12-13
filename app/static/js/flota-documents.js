import { apiRequest, makeElement } from "./api.js";

const panel = document.querySelector("[data-document-groups]");
const empty = document.querySelector("[data-empty]");
const skeleton = document.querySelector("[data-skeleton]");
const errorPanel = document.querySelector("[data-error]");
const loading = document.querySelector("[data-loading]");

function formatDate(value) {
  const date = new Date(`${value}T00:00:00`);
  return new Intl.DateTimeFormat("es-BO", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "America/La_Paz",
  }).format(date);
}

function documentCard(title, records, nameLookup) {
  const card = makeElement("section", "rf-card rf-panel-card");
  const heading = makeElement("div", "rf-section-heading");
  heading.append(makeElement("h2", "", title));
  heading.append(makeElement("span", "rf-badge-semaforo rf-semaforo--warning", `${records.length} alertas`));
  card.append(heading);
  if (!records.length) {
    card.append(makeElement("p", "rf-text-muted mb-0", "No hay vencimientos próximos."));
    return card;
  }
  const list = makeElement("div", "rf-alert-list");
  for (const record of records) {
    const row = makeElement("article", "rf-alert-row");
    const isExpired = record.estado === "Vencido";
    row.append(makeElement("span", `rf-alert-mark${isExpired ? " is-danger" : ""}`, isExpired ? "!" : "◷"));
    const copy = makeElement("div");
    const itemName = nameLookup.get(record.vehiculo_id ?? record.chofer_id) || "Registro";
    copy.append(
      makeElement("strong", "", `${record.tipo} · ${itemName}`),
      makeElement("small", "", `${isExpired ? "Vencido" : "Vence"} ${formatDate(record.vence)}`),
    );
    row.append(copy);
    list.append(row);
  }
  card.append(list);
  return card;
}

async function load() {
  loading.hidden = false;
  skeleton.classList.remove("d-none");
  errorPanel.classList.add("d-none");
  try {
    const [alerts, vehicles, drivers] = await Promise.all([
      apiRequest("/api/flota/documentacion/alertas"),
      apiRequest("/api/flota/vehiculos"),
      apiRequest("/api/flota/choferes"),
    ]);
    skeleton.classList.add("d-none");
    loading.hidden = true;
    const records = [...alerts.vehiculos, ...alerts.choferes];
    empty.hidden = records.length > 0;
    panel.replaceChildren();
    if (records.length) {
      const vehicleNames = new Map(vehicles.map(vehicle => [vehicle.id, vehicle.placa]));
      const driverNames = new Map(drivers.map(driver => [driver.id, driver.nombre]));
      panel.append(
        documentCard("Documentos de vehículos", alerts.vehiculos, vehicleNames),
        documentCard("Documentos de choferes", alerts.choferes, driverNames),
      );
    }
  } catch (error) {
    skeleton.classList.add("d-none");
    loading.hidden = true;
    errorPanel.classList.remove("d-none");
    errorPanel.querySelector("[data-error-message]").textContent = ` ${error.message}`;
  }
}

document.querySelector("[data-refresh]")?.addEventListener("click", load);
document.querySelector("[data-retry]")?.addEventListener("click", load);
load();
