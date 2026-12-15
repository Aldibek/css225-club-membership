import { api } from "../api.js";
import { isLoggedIn, safeNext, saveSession } from "../auth.js";
import { initLayout } from "../layout.js";
import { clearFieldErrors, flash, param, setFieldError, showFormError, withBusy } from "../ui.js";

const next = safeNext(param("next"));
if (isLoggedIn()) location.replace(next);
initLayout({});

const form = document.getElementById("register-form");
const bar = document.getElementById("strength-bar");

function strength(password) {
  let score = 0;
  if (password.length >= 8) score++;
  if (password.length >= 12) score++;
  if (/[a-z]/.test(password) && /[A-Z]/.test(password)) score++;
  if (/\d/.test(password)) score++;
  if (/[^A-Za-z0-9]/.test(password)) score++;
  return score; // 0..5
}

form.password.addEventListener("input", () => {
  const score = strength(form.password.value);
  bar.dataset.score = String(score);
  bar.style.width = `${(score / 5) * 100}%`;
});

function validate() {
  const fullName = form.full_name.value.trim();
  const email = form.email.value.trim();
  const password = form.password.value;
  if (fullName.length < 2) return setFieldError(form, "full_name", "Enter your full name (at least 2 characters).");
  if (!email || !form.email.checkValidity()) return setFieldError(form, "email", "Enter a valid e-mail address.");
  if (password.length < 8 || !/[A-Za-z]/.test(password) || !/\d/.test(password)) {
    return setFieldError(form, "password", "Use at least 8 characters with a letter and a digit.");
  }
  if (password !== form.confirm.value) return setFieldError(form, "confirm", "Passwords do not match.");
  return { full_name: fullName, email, password };
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearFieldErrors(form);
  const payload = validate();
  if (!payload) return;

  const button = form.querySelector("button[type=submit]");
  try {
    await withBusy(button, "Creating account…", async () => {
      await api("/auth/register", { method: "POST", body: payload, auth: false });
      const session = await api("/auth/login", {
        method: "POST",
        body: { email: payload.email, password: payload.password },
        auth: false,
      });
      saveSession(session);
      flash(`Welcome to ClubHub, ${session.user.full_name}!`);
      location.assign(next);
    });
  } catch (error) {
    showFormError(form, error);
  }
});
