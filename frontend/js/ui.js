// DOM helpers. Untrusted text is ALWAYS inserted with textContent / text nodes, never innerHTML,
// so user-provided names and descriptions cannot inject HTML or scripts (XSS).

/**
 * Create an element: h("a", { class: "btn", href: "/" }, "Home", childNode)
 * Attributes starting with "on" become event listeners; `text` sets textContent.
 */
export function h(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs || {})) {
    if (value === undefined || value === null || value === false) continue;
    if (key === "class") node.className = value;
    else if (key === "text") node.textContent = value;
    else if (key === "dataset") Object.assign(node.dataset, value);
    else if (key.startsWith("on") && typeof value === "function") {
      node.addEventListener(key.slice(2).toLowerCase(), value);
    } else if (value === true) node.setAttribute(key, "");
    else node.setAttribute(key, String(value));
  }
  append(node, children);
  return node;
}

function append(node, children) {
  for (const child of children.flat(Infinity)) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
}

/** Inline SVG icons (static markup we control, no user data). */
const ICONS = {
  search: "M21 21l-4.3-4.3M11 18a7 7 0 1 1 0-14 7 7 0 0 1 0 14z",
  users: "M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zm14 10v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8",
  plus: "M12 5v14M5 12h14",
  check: "M20 6L9 17l-5-5",
  x: "M18 6L6 18M6 6l12 12",
  arrowLeft: "M19 12H5M12 19l-7-7 7-7",
  arrowRight: "M5 12h14M12 5l7 7-7 7",
  sun: "M12 17a5 5 0 1 0 0-10 5 5 0 0 0 0 10zM12 1v2M12 21v2M4.2 4.2l1.4 1.4M18.4 18.4l1.4 1.4M1 12h2M21 12h2M4.2 19.8l1.4-1.4M18.4 5.6l1.4-1.4",
  moon: "M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z",
  menu: "M3 12h18M3 6h18M3 18h18",
  logout: "M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9",
  alert: "M12 9v4M12 17h.01M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z",
  inbox: "M22 12h-6l-2 3h-4l-2-3H2M5.5 5.1L2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.5-6.9A2 2 0 0 0 16.8 4H7.2a2 2 0 0 0-1.7 1.1z",
  edit: "M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7M18.5 2.5a2.1 2.1 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z",
  trash: "M3 6h18M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6M10 11v6M14 11v6M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2",
  calendar: "M8 2v4M16 2v4M3 10h18M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z",
  crown: "M2 18h20M3 7l4 5 5-7 5 7 4-5-2 11H5z",
  grid: "M3 3h7v7H3zM14 3h7v7h-7zM14 14h7v7h-7zM3 14h7v7H3z",
  refresh: "M23 4v6h-6M1 20v-6h6M3.5 9a9 9 0 0 1 14.8-3.4L23 10M1 14l4.7 4.4A9 9 0 0 0 20.5 15",
};

export function icon(name, extraClass = "") {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("class", `icon ${extraClass}`.trim());
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute("d", ICONS[name] || "");
  svg.append(path);
  return svg;
}

// ---------- toasts & flash messages ----------------------------------------------------------

export function toast(message, type = "success") {
  let region = document.getElementById("toasts");
  if (!region) {
    region = h("div", { id: "toasts", class: "toasts", role: "status", "aria-live": "polite" });
    document.body.append(region);
  }
  const iconName = { success: "check", error: "alert", info: "inbox" }[type] || "inbox";
  const item = h("div", { class: `toast toast--${type}` }, icon(iconName), h("span", { text: message }));
  region.append(item);
  setTimeout(() => {
    item.classList.add("toast--leaving");
    setTimeout(() => item.remove(), 300);
  }, type === "error" ? 6000 : 3500);
}

/** Show a toast on the NEXT page (e.g. after a redirect). */
export function flash(message, type = "success") {
  sessionStorage.setItem("clubhub.flash", JSON.stringify({ message, type }));
}

export function showFlash() {
  const raw = sessionStorage.getItem("clubhub.flash");
  if (!raw) return;
  sessionStorage.removeItem("clubhub.flash");
  try {
    const { message, type } = JSON.parse(raw);
    toast(message, type);
  } catch {
    /* ignore malformed flash */
  }
}

// ---------- loading / empty / error states ---------------------------------------------------

export function renderLoading(container, { label = "Loading…", skeletons = 0 } = {}) {
  container.setAttribute("aria-busy", "true");
  if (skeletons > 0) {
    container.replaceChildren(
      ...Array.from({ length: skeletons }, () =>
        h("div", { class: "skeleton-card", "aria-hidden": "true" },
          h("div", { class: "skeleton skeleton--badge" }),
          h("div", { class: "skeleton skeleton--title" }),
          h("div", { class: "skeleton skeleton--line" }),
          h("div", { class: "skeleton skeleton--line skeleton--short" }),
        ),
      ),
      h("span", { class: "sr-only", text: label }),
    );
  } else {
    container.replaceChildren(
      h("div", { class: "state state--loading" }, h("div", { class: "spinner", "aria-hidden": "true" }), h("p", { text: label })),
    );
  }
}

export function renderEmpty(container, { title, text, action, iconName = "inbox" } = {}) {
  container.removeAttribute("aria-busy");
  container.replaceChildren(
    h("div", { class: "state state--empty" },
      h("div", { class: "state__icon" }, icon(iconName)),
      h("h3", { text: title }),
      text ? h("p", { text }) : null,
      action || null,
    ),
  );
}

export function renderError(container, error, onRetry) {
  container.removeAttribute("aria-busy");
  container.replaceChildren(
    h("div", { class: "state state--error", role: "alert" },
      h("div", { class: "state__icon" }, icon("alert")),
      h("h3", { text: "Something went wrong" }),
      h("p", { text: error?.message || "Unexpected error." }),
      onRetry ? h("button", { class: "btn btn--secondary", type: "button", onclick: onRetry }, icon("refresh"), "Try again") : null,
    ),
  );
}

export function doneLoading(container) {
  container.removeAttribute("aria-busy");
}

// ---------- buttons, forms, dialogs ----------------------------------------------------------

export function setBusy(button, busy, busyLabel = "Please wait…") {
  if (!button) return;
  if (busy) {
    button.dataset.label = button.dataset.label || button.textContent;
    button.disabled = true;
    button.setAttribute("aria-busy", "true");
    button.replaceChildren(h("span", { class: "spinner spinner--small", "aria-hidden": "true" }), busyLabel);
  } else {
    button.disabled = false;
    button.removeAttribute("aria-busy");
    if (button._content) button.replaceChildren(...button._content);
    else if (button.dataset.label) button.textContent = button.dataset.label;
  }
}

/** Run an async action while a button shows a spinner; keeps its original icon + text. */
export async function withBusy(button, busyLabel, action) {
  if (button) button._content = [...button.childNodes];
  setBusy(button, true, busyLabel);
  try {
    return await action();
  } finally {
    setBusy(button, false);
  }
}

export function clearFieldErrors(form) {
  form.querySelectorAll("[aria-invalid]").forEach((input) => input.removeAttribute("aria-invalid"));
  form.querySelectorAll(".field__error").forEach((el) => (el.textContent = ""));
  const summary = form.querySelector(".form-error");
  if (summary) {
    summary.textContent = "";
    summary.hidden = true;
  }
}

/** Show an ApiError on a form: per-field messages for 422, otherwise a summary banner. */
export function showFormError(form, error) {
  clearFieldErrors(form);
  let focused = false;
  for (const { field, message } of error.fieldErrors || []) {
    const input = field && form.elements.namedItem(field);
    const holder = field && form.querySelector(`#${CSS.escape(field)}-error`);
    if (input && holder) {
      input.setAttribute("aria-invalid", "true");
      holder.textContent = capitalize(message);
      if (!focused) {
        input.focus();
        focused = true;
      }
    }
  }
  if (!focused) {
    const summary = form.querySelector(".form-error");
    if (summary) {
      summary.textContent = error.message;
      summary.hidden = false;
      summary.focus?.();
    } else {
      toast(error.message, "error");
    }
  }
}

export function setFieldError(form, field, message) {
  const input = form.elements.namedItem(field);
  const holder = form.querySelector(`#${CSS.escape(field)}-error`);
  if (input) input.setAttribute("aria-invalid", "true");
  if (holder) holder.textContent = message;
  input?.focus();
}

/** Accessible confirm dialog built on <dialog>. Resolves to true/false. */
export function confirmDialog({ title, message, confirmText = "Confirm", danger = false }) {
  return new Promise((resolve) => {
    const dialog = h("dialog", { class: "dialog dialog--small", "aria-labelledby": "confirm-title" },
      h("form", { method: "dialog", class: "dialog__body" },
        h("h2", { id: "confirm-title", class: "dialog__title", text: title }),
        h("p", { class: "muted", text: message }),
        h("div", { class: "dialog__actions" },
          h("button", { class: "btn btn--ghost", value: "cancel", type: "submit" }, "Cancel"),
          h("button", { class: `btn ${danger ? "btn--danger" : "btn--primary"}`, value: "ok", type: "submit" }, confirmText),
        ),
      ),
    );
    dialog.addEventListener("close", () => {
      resolve(dialog.returnValue === "ok");
      dialog.remove();
    });
    document.body.append(dialog);
    dialog.showModal();
  });
}

// ---------- formatting & small widgets -------------------------------------------------------

const dateFormat = new Intl.DateTimeFormat(undefined, { day: "numeric", month: "short", year: "numeric" });

export function formatDate(iso) {
  return iso ? dateFormat.format(new Date(iso)) : "—";
}

export function timeAgo(iso) {
  if (!iso) return "";
  const seconds = Math.round((Date.now() - new Date(iso).getTime()) / 1000);
  const rtf = new Intl.RelativeTimeFormat(undefined, { numeric: "auto" });
  const steps = [[60, "second"], [60, "minute"], [24, "hour"], [7, "day"], [4.35, "week"], [12, "month"], [Infinity, "year"]];
  let value = seconds;
  for (const [size, unit] of steps) {
    if (Math.abs(value) < size) return rtf.format(-Math.round(value), unit);
    value /= size;
  }
  return formatDate(iso);
}

export const capitalize = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s);

export function pluralize(count, word) {
  return `${count} ${word}${count === 1 ? "" : "s"}`;
}

export function avatar(name, size = "") {
  const initials = (name || "?")
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join("");
  let hash = 0;
  for (const ch of name || "") hash = (hash * 31 + ch.charCodeAt(0)) % 360;
  const el = h("span", { class: `avatar ${size ? `avatar--${size}` : ""}`, "aria-hidden": "true", text: initials });
  el.style.setProperty("--avatar-hue", String(hash));
  return el;
}

const STATUS_LABELS = {
  pending: "Pending",
  approved: "Member",
  rejected: "Rejected",
  cancelled: "Withdrawn",
  left: "Left",
  removed: "Removed",
};

export function statusBadge(status) {
  return h("span", { class: `badge badge--status badge--${status}`, text: STATUS_LABELS[status] || status });
}

export function categoryBadge(value, label) {
  return h("span", { class: `badge badge--cat cat--${value}`, text: label || capitalize(value) });
}

export function param(name) {
  return new URLSearchParams(location.search).get(name);
}

export function debounce(fn, wait = 300) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), wait);
  };
}
