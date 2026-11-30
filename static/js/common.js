/* ==========================================================================
   NetGuard – JavaScript i përbashkët për të gjitha faqet
   ========================================================================== */

/** Mbron tekstin para se ta fusim në innerHTML. */
function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

/** Kthen HTML për një ikonë nga sprite-i (static/img/icons.svg). */
function icon(name, cls = "") {
  return `<svg class="icon ${cls}" aria-hidden="true"><use href="${window.NG_ICONS}#${name}"></use></svg>`;
}

const SEVERITY_ICON = { critical: "alert-triangle", warning: "alert-triangle", ok: "check-circle", info: "info" };

/**
 * Shfaq një njoftim (poshtë djathtas) – simulon mesazhin që pronari merr në Viber.
 * NUK dërgohet asnjë mesazh real.
 */
function showToast({ severity = "info", title = "", message = "" }) {
  const stack = document.getElementById("toast-stack");
  if (!stack) return;
  const now = new Date().toLocaleTimeString("sq-AL", { hour: "2-digit", minute: "2-digit" });
  const el = document.createElement("div");
  el.className = `toast ${severity}`;
  el.innerHTML = `
    <div class="icon-box">${icon(SEVERITY_ICON[severity] || "info")}</div>
    <div class="toast-body">
      <div class="toast-head">
        <span class="via">${icon("message")} Viber</span> · NetGuard · ${esc(now)}
        <button class="toast-close" title="Mbyll">${icon("x")}</button>
      </div>
      <div class="toast-title">${esc(title)}</div>
      <div class="toast-msg">${esc(message)}</div>
    </div>`;
  const close = () => { el.classList.add("out"); setTimeout(() => el.remove(), 250); };
  el.querySelector(".toast-close").addEventListener("click", close);
  stack.prepend(el);
  setTimeout(close, 8000);
  [...stack.children].slice(3).forEach((t) => t.remove());   // maksimumi 3 njoftime
}

/** "98.76" -> "98,76" (formati shqip) */
function fmtPct(n) {
  return Number(n).toFixed(2).replace(".", ",") + "%";
}

document.addEventListener("DOMContentLoaded", () => {
  // Hap/mbyll menytë në celular (data-toggle="<selektor>")
  document.querySelectorAll("[data-toggle]").forEach((btn) => {
    const target = document.querySelector(btn.dataset.toggle);
    if (target) btn.addEventListener("click", () => target.classList.toggle("open"));
  });

  // Butonat që në prototip nuk bëjnë asgjë reale (p.sh. "Zgjidh paketën")
  document.querySelectorAll("[data-demo-toast]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.preventDefault();
      showToast({ severity: "info", title: "Prototip demonstrues", message: btn.dataset.demoToast });
    });
  });

  // Ndërrimi i lokacionit (menyja anësore)
  document.querySelectorAll("[data-location-switch]").forEach((sel) => {
    sel.addEventListener("change", () => {
      const url = new URL(window.location.href);
      url.searchParams.set("lokacioni", sel.value);
      window.location.href = url.toString();
    });
  });

  // Ora në shiritin sipër
  const clock = document.getElementById("clock");
  if (clock) {
    const tick = () => { clock.textContent = new Date().toLocaleTimeString("sq-AL", { hour12: false }); };
    tick();
    setInterval(tick, 1000);
  }
});
