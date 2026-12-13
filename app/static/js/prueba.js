let accessToken = null;
const loginForm = document.getElementById("login-form");
const loginButton = document.getElementById("login-button");
const logoutButton = document.getElementById("logout-button");
const moduleSection = document.getElementById("module-section");
const sessionMessage = document.getElementById("session-message");
const responseOutput = document.getElementById("response-output");

function showMessage(message, type) {
  sessionMessage.className = `alert alert-${type} mt-3 mb-0`;
  sessionMessage.textContent = message;
}

loginForm.addEventListener("submit", async event => {
  event.preventDefault();
  loginButton.disabled = true;
  showMessage("Validando credenciales...", "info");
  try {
    const response = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        empresa_id: Number(document.getElementById("empresa-id").value),
        email: document.getElementById("email").value,
        password: document.getElementById("password").value,
      }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || `Error HTTP ${response.status}`);
    accessToken = result.access_token;
    document.getElementById("password").value = "";
    moduleSection.hidden = false;
    logoutButton.hidden = false;
    showMessage(`Sesión iniciada. Roles: ${result.roles.join(", ") || "sin roles"}.`, "success");
    responseOutput.textContent = "Selecciona un módulo para consultar sus datos.";
  } catch (error) {
    accessToken = null;
    moduleSection.hidden = true;
    showMessage(error.message, "danger");
  } finally {
    loginButton.disabled = false;
  }
});

document.querySelectorAll(".module-link").forEach(link => {
  link.addEventListener("click", async event => {
    event.preventDefault();
    if (!accessToken) {
      showMessage("Inicia sesión antes de consultar un módulo.", "warning");
      return;
    }
    responseOutput.textContent = "Cargando...";
    try {
      const response = await fetch(link.dataset.endpoint, {
        headers: { Authorization: `Bearer ${accessToken}` },
      });
      const body = await response.json();
      responseOutput.textContent = JSON.stringify(body, null, 2);
      if (!response.ok) {
        showMessage(body.error || `Error HTTP ${response.status}`, "danger");
      } else {
        showMessage(`Consulta completada: ${link.textContent.trim()}.`, "success");
      }
    } catch (error) {
      responseOutput.textContent = error.message;
      showMessage("No se pudo consultar el módulo.", "danger");
    }
  });
});

logoutButton.addEventListener("click", async () => {
  let message = "Sesión cerrada.";
  let type = "secondary";
  try {
    if (accessToken) {
      const response = await fetch("/api/auth/logout", {
        method: "POST",
        headers: { Authorization: `Bearer ${accessToken}` },
      });
      if (!response.ok) {
        const result = await response.json();
        throw new Error(result.error || `Error HTTP ${response.status}`);
      }
    }
  } catch (error) {
    message = `Se cerró el menú, pero no se pudo revocar el token: ${error.message}`;
    type = "warning";
  } finally {
    accessToken = null;
    moduleSection.hidden = true;
    logoutButton.hidden = true;
    showMessage(message, type);
    responseOutput.textContent = "Inicia sesión y elige un enlace.";
  }
});
