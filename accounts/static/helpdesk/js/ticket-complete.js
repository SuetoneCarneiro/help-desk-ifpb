const form = document.querySelector("form[data-resolution-min]");
if (form) {
  const field = form.elements.resolution;
  const feedback = document.getElementById("resolution-feedback");
  const minimum = Number(form.dataset.resolutionMin);

  function updateFeedback() {
    // O serviço usa NFC, quebras de linha simples e strip() do Python.
    const text = field.value.normalize("NFC").replace(/\r\n/g, "\n")
      .replace(/^[\p{White_Space}\u001c-\u001f]+|[\p{White_Space}\u001c-\u001f]+$/gu, "");
    const missing = minimum - Array.from(text).length;
    feedback.hidden = false;
    feedback.textContent = missing > 0
      ? (missing === 1 ? "Falta 1 caractere." : `Faltam ${missing} caracteres.`)
      : "Descrição com o tamanho necessário para concluir.";
  }

  field.addEventListener("input", updateFeedback);
  if (field.value) updateFeedback();
}
