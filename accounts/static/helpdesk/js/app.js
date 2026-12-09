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
const readyForms = new WeakSet();

function clearPendingForms() {
  for (const [form, {feedback, timer}] of pendingForms) {
    clearTimeout(timer);
    form.removeAttribute("aria-busy");
    feedback.remove();
  }
  pendingForms.clear();
}

document.addEventListener("submit", (event) => {
  const form = event.target;
  if (form.hasAttribute("data-immediate-submit")) return;
  if (event.defaultPrevented || !form.matches('form[method="post" i], form[method="get" i]')) return;
  if (readyForms.delete(form)) return;

  event.preventDefault();
  if (pendingForms.has(form)) return;

  const submitter = event.submitter;
  const feedback = document.createElement("span");
  feedback.className = "submit-feedback";
  feedback.setAttribute("role", "status");
  form.after(feedback);

  const brand = document.createElement("span");
  brand.className = "campus-loader";
  brand.textContent = "IFPB João Pessoa";
  feedback.append(brand);
  form.setAttribute("aria-busy", "true");

  const timer = setTimeout(() => {
    readyForms.add(form);
    form.requestSubmit(submitter || undefined);

    // Libera o formulário caso um campo tenha ficado inválido durante a espera.
    if (readyForms.delete(form)) {
      form.removeAttribute("aria-busy");
      feedback.remove();
      pendingForms.delete(form);
    }
  }, 3000);

  pendingForms.set(form, {feedback, timer});
});

window.addEventListener("pagehide", clearPendingForms);

const content = document.getElementById("conteudo");
const loader = document.getElementById("content-loader");

if (content && loader) {
  let timer;

  function showContent() {
    clearTimeout(timer);
    content.classList.remove("is-loading");
    loader.hidden = true;
  }

  function showLoader() {
    clearTimeout(timer);
    content.classList.add("is-loading");
    loader.hidden = false;
    timer = setTimeout(showContent, 2000);
  }

  showLoader();
  window.addEventListener("pagehide", showContent);
  window.addEventListener("pageshow", (event) => {
    if (event.persisted) showLoader();
  });
}
