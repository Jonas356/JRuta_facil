for (const toggle of document.querySelectorAll("[data-password-toggle]")) {
  toggle.addEventListener("click", () => {
    const input = document.getElementById(toggle.dataset.passwordToggle);
    if (!input) return;
    const visible = input.type === "password";
    input.type = visible ? "text" : "password";
    const icon = toggle.querySelector("[data-password-icon]") || toggle.querySelector("i")
    if (icon) {
      icon.className = visible ? "bi bi-eye-slash": "bi bi-eye"
    }
    toggle.setAttribute("aria-label", visible ? "Ocultar contraseña" : "Mostrar contraseña");
    toggle.setAttribute("aria-pressed", String(visible));
    input.focus();
  });
}

for (const form of document.querySelectorAll(".rf-validated-form")) {
  form.addEventListener("submit", event => {
    if (!form.checkValidity()) {
      event.preventDefault();
      event.stopPropagation();
      form.classList.add("was-validated");
      form.querySelector(":invalid")?.focus();
    }

    if (form.dataset.asyncForm === "true" || !form.checkValidity()) return;
    const button = form.querySelector('[type="submit"]');
    if (!button) return;
    button.disabled = true;
    const label = button.dataset.submitLabel;
    const labelNode = button.querySelector(".rf-button-label");
    if (labelNode && label) labelNode.textContent = label;
    button.querySelector(".spinner-border")?.classList.remove("d-none");
  });
}

for (const toast of document.querySelectorAll(".rf-flash")) {
  window.setTimeout(() => {
    if (window.bootstrap?.Alert) bootstrap.Alert.getOrCreateInstance(toast).close();
  }, 6500);
}

document.addEventListener("DOMContentLoaded", () => {
  const alerts = document.querySelectorAll(".rf-toast-stack .alert, .rf-auth-flashes .alert");

  alerts.forEach((alertEl) => {
    setTimeout(() => {
      // Usa la instancia nativa de Bootstrap para animar el fade-out y eliminar el nodo
      if (window.bootstrap && bootstrap.Alert) {
        bootstrap.Alert.getOrCreateInstance(alertEl).close();
      } else {
        alertEl.classList.remove("show");
        setTimeout(() => alertEl.remove(), 200);
      }
    }, 1800); // 3000 ms = 3 segundos
  });
});
