/* ==========================================================================
   ENTRE TABLAS | by Wood & Sweet — Interactividad JS accesible
   Nota: El calculo oficial del precio siempre se recalcula y valida en Python.
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  // 1. Menu movil accesible
  const navToggle = document.querySelector("[data-nav-toggle]");
  const navMenu = document.getElementById("main-nav");
  if (navToggle && navMenu) {
    navToggle.addEventListener("click", () => {
      const expanded = navToggle.getAttribute("aria-expanded") === "true";
      navToggle.setAttribute("aria-expanded", String(!expanded));
      navMenu.classList.toggle("is-open", !expanded);
    });
  }

  // 2. Configurador por pasos (Personaliza tu tabla)
  const formConfig = document.getElementById("configurador-form");
  if (!formConfig) return;

  const stepPanels = Array.from(formConfig.querySelectorAll("[data-step-panel]"));
  const stepButtons = Array.from(document.querySelectorAll("[data-step-tab]"));
  let currentStep = 1;

  function showStep(stepNumber) {
    currentStep = Math.max(1, Math.min(stepPanels.length, stepNumber));
    stepPanels.forEach((panel) => {
      const num = Number(panel.getAttribute("data-step-panel"));
      panel.hidden = num !== currentStep;
    });
    stepButtons.forEach((btn) => {
      const num = Number(btn.getAttribute("data-step-tab"));
      if (num === currentStep) {
        btn.setAttribute("aria-current", "step");
        btn.classList.remove("completed");
      } else {
        btn.removeAttribute("aria-current");
        btn.classList.toggle("completed", num < currentStep);
      }
    });
    const activePanel = stepPanels.find(
      (p) => Number(p.getAttribute("data-step-panel")) === currentStep
    );
    const heading = activePanel ? activePanel.querySelector("h2, h3") : null;
    if (heading) {
      heading.setAttribute("tabindex", "-1");
      heading.focus({ preventScroll: false });
    }
    actualizarResumenPaso5();
  }

  stepButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      showStep(Number(btn.getAttribute("data-step-tab")));
    });
  });

  formConfig.querySelectorAll("[data-next-step]").forEach((btn) => {
    btn.addEventListener("click", () => showStep(currentStep + 1));
  });

  formConfig.querySelectorAll("[data-prev-step]").forEach((btn) => {
    btn.addEventListener("click", () => showStep(currentStep - 1));
  });

  // Si hay errores de validacion del servidor, ir al paso con el primer error o al 5
  if (formConfig.querySelector(".field-error, .alert-error")) {
    showStep(5);
  } else {
    showStep(1);
  }

  // 3. Previsualizacion dinamica consultando al endpoint Python (/api/presupuesto/)
  const elBase = document.getElementById("resumen-base");
  const elAjuste = document.getElementById("resumen-ajuste");
  const elExtras = document.getElementById("resumen-extras");
  const elTotal = document.getElementById("resumen-total");
  const elProdNombre = document.getElementById("resumen-producto-nombre");
  const elStockInfo = document.getElementById("resumen-stock-info");
  const elDisponibilidadMsg = document.getElementById("disponibilidad-fecha-msg");

  function obtenerProductoSeleccionado() {
    return formConfig.querySelector('input[name="producto_id"]:checked');
  }

  function obtenerTamanoSeleccionado() {
    const radio = formConfig.querySelector('input[name="tamano"]:checked');
    return radio ? radio.value : "M";
  }

  async function recalcularDesdeServidor() {
    const prodInput = obtenerProductoSeleccionado();
    if (!prodInput) return;

    if (elProdNombre) {
      elProdNombre.textContent = prodInput.getAttribute("data-nombre") || "Propuesta seleccionada";
    }

    const comensales = document.getElementById("id_numero_comensales")?.value || "4";
    const cantidad = document.getElementById("id_cantidad_tablas")?.value || "1";
    const tamano = obtenerTamanoSeleccionado();

    const extrasPairs = [];
    formConfig.querySelectorAll("[data-extra-qty]").forEach((input) => {
      const val = Number(input.value || 0);
      if (val > 0) {
        extrasPairs.push(`${input.getAttribute("data-extra-id")}:${val}`);
      }
    });

    const params = new URLSearchParams({
      producto_id: prodInput.value,
      tamano,
      comensales,
      cantidad,
      extras: extrasPairs.join(","),
    });

    try {
      const resp = await fetch(`/api/presupuesto/?${params.toString()}`);
      const data = await resp.json();
      if (data.ok) {
        if (elBase) elBase.textContent = `${data.importe_base} €`;
        if (elAjuste) elAjuste.textContent = `${data.ajuste_tamano} €`;
        if (elExtras) elExtras.textContent = `${data.importe_extras} €`;
        if (elTotal) elTotal.textContent = `${data.importe_total} €`;
        if (elStockInfo) {
          elStockInfo.textContent =
            data.stock_disponible > 0
              ? "Propuesta disponible para preparar a medida"
              : "Disponibilidad limitada para esta fecha";
        }
      }
    } catch {
      // Silencioso en previsualizacion; el servidor validara al enviar el POST
    }
  }

  async function comprobarDisponibilidadFecha() {
    const fechaInput = document.getElementById("id_fecha_reserva");
    if (!fechaInput || !fechaInput.value || !elDisponibilidadMsg) return;

    try {
      const resp = await fetch(
        `/api/disponibilidad/?fecha=${encodeURIComponent(fechaInput.value)}`
      );
      const data = await resp.json();
      if (data.ok) {
        elDisponibilidadMsg.textContent = data.motivo;
        elDisponibilidadMsg.className = data.disponible
          ? "badge badge-oliva"
          : "badge badge-burdeos";
      }
    } catch {
      elDisponibilidadMsg.textContent = "Comprueba la disponibilidad al confirmar.";
    }
  }

  function actualizarResumenPaso5() {
    const target = document.getElementById("paso5-resumen-texto");
    if (!target) return;
    const prodInput = obtenerProductoSeleccionado();
    const prodNombre = prodInput ? prodInput.getAttribute("data-nombre") : "-";
    const tamano = obtenerTamanoSeleccionado();
    const comensales = document.getElementById("id_numero_comensales")?.value || "-";
    const fecha = document.getElementById("id_fecha_reserva")?.value || "-";
    const franja = document.getElementById("id_franja_horaria")?.value || "-";
    target.textContent = `${prodNombre} · Tamaño ${tamano} · ${comensales} comensales · ${fecha} (${franja})`;
  }

  formConfig.addEventListener("change", (ev) => {
    if (ev.target.id === "id_fecha_reserva") {
      comprobarDisponibilidadFecha();
    }
    recalcularDesdeServidor();
    actualizarResumenPaso5();
  });

  formConfig.addEventListener("input", (ev) => {
    if (
      ev.target.id === "id_numero_comensales" ||
      ev.target.id === "id_cantidad_tablas" ||
      ev.target.hasAttribute("data-extra-qty")
    ) {
      recalcularDesdeServidor();
    }
  });

  recalcularDesdeServidor();
  comprobarDisponibilidadFecha();
});
