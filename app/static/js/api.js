function cookieValue(name) {
  const prefix = `${name}=`;
  const cookie = document.cookie.split("; ").find(item => item.startsWith(prefix));
  return cookie ? decodeURIComponent(cookie.slice(prefix.length)) : "";
}

async function refreshSession() {
  const csrf = cookieValue("csrf_refresh_token");
  if (!csrf) return false;
  const response = await fetch("/api/auth/refresh", {
    method: "POST",
    credentials: "same-origin",
    headers: { "X-CSRF-TOKEN": csrf },
  });
  return response.ok;
}

export async function apiRequest(url, options = {}, retry = true) {
  const headers = new Headers(options.headers || {});
  const method = (options.method || "GET").toUpperCase();
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
    const csrf = cookieValue("csrf_access_token");
    if (csrf) headers.set("X-CSRF-TOKEN", csrf);
  }

  const response = await fetch(url, {
    ...options,
    method,
    headers,
    credentials: "same-origin",
  });
  if (response.status === 401 && retry && await refreshSession()) {
    return apiRequest(url, options, false);
  }

  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json")
    ? await response.json()
    : await response.text();
  if (!response.ok) {
    const message = typeof payload === "object" && payload
      ? payload.error || payload.mensaje
      : payload;
    throw new Error(message || `Error HTTP ${response.status}`);
  }
  return payload;
}

export function setStatus(node, message, type = "info") {
  if (!node) return;
  node.textContent = message;
  node.className = `alert alert-${type}`;
  node.hidden = false;
}

export function setBusy(button, busy, label = "Guardando…") {
  if (!button) return;
  button.disabled = busy;
  if (busy) {
    button.dataset.originalLabel = button.textContent.trim();
    button.textContent = label;
  } else if (button.dataset.originalLabel) {
    button.textContent = button.dataset.originalLabel;
    delete button.dataset.originalLabel;
  }
}

export function makeCell(text, className = "") {
  const cell = document.createElement("td");
  cell.textContent = text ?? "—";
  if (className) cell.className = className;
  return cell;
}

export function makeElement(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

export function notify(message, type = "success") {
  let stack = document.querySelector("[data-notice-stack]");
  if (!stack) {
    stack = makeElement("div", "rf-notice-stack");
    stack.dataset.noticeStack = "";
    stack.setAttribute("aria-live", "polite");
    stack.setAttribute("aria-atomic", "true");
    document.body.append(stack);
  }
  const notice = makeElement("div", `alert alert-${type} rf-notice`, message);
  notice.setAttribute("role", "status");
  stack.append(notice);
  window.setTimeout(() => notice.remove(), 6000);
}
