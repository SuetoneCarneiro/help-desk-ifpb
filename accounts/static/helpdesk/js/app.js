const menuToggle = document.querySelector(".menu-toggle");
const accountMenu = document.getElementById("account-menu");

if (menuToggle && accountMenu) {
  const mobile = window.matchMedia("(max-width: 48rem)");

  function updateMenu(expanded) {
    accountMenu.hidden = !expanded;
    menuToggle.setAttribute("aria-expanded", String(expanded));
  }

  function applyLayout() {
    menuToggle.hidden = !mobile.matches;
    updateMenu(!mobile.matches);
  }

  menuToggle.addEventListener("click", () => updateMenu(accountMenu.hidden));

  accountMenu.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && mobile.matches) {
      updateMenu(false);
      menuToggle.focus();
    }
  });

  mobile.addEventListener("change", applyLayout);
  applyLayout();
}

document.addEventListener("click", (event) => {
  const trigger = event.target.closest("button[data-open-dialog]");
  if (!trigger) return;

  const dialog = document.getElementById(trigger.dataset.openDialog);
  if (dialog instanceof HTMLDialogElement && !dialog.open) {
    dialog.showModal();
  }
});

// PA16: preservar o botão usado e todos os dados do envio nativo.
const pendingForms = new Map();

function clearPendingForms() {
  for (const [form, feedback] of pendingForms) {
    form.removeAttribute("aria-busy");
    feedback.remove();
  }
  pendingForms.clear();
}

document.addEventListener("submit", (event) => {
  const form = event.target;
  if (event.defaultPrevented || !form.matches('form[method="post" i], form[method="get" i]')) return;

  if (pendingForms.has(form)) {
    event.preventDefault();
    return;
  }

  const feedback = document.createElement("span");
  feedback.className = "submit-feedback";
  feedback.setAttribute("role", "status");
  form.after(feedback);
  feedback.textContent = form.method === "get" ? "Carregando resultados…" : "Enviando…";

  form.setAttribute("aria-busy", "true");
  pendingForms.set(form, feedback);
});

window.addEventListener("pageshow", clearPendingForms);
