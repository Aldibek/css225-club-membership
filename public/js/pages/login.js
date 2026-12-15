import { api } from "../api.js";
import { isLoggedIn, safeNext, saveSession } from "../auth.js";
import { initLayout } from "../layout.js";
import { clearFieldErrors, flash, param, setFieldError, showFormError, withBusy } from "../ui.js";

const next = safeNext(param("next"));
if (isLoggedIn()) location.replace(next);
initLayout({});

document.getElementById("register-link").href = `/register.html?next=${encodeURIComponent(next)}`;
const form = document.getElementById("login-form");

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearFieldErrors(form);
  const email = form.email.value.trim();
  const password = form.password.value;
  if (!email || !form.email.checkValidity()) return setFieldError(form, "email", "Enter a valid e-mail address.");
  if (!password) return setFieldError(form, "password", "Enter your password.");

  const button = form.querySelector("button[type=submit]");
  try {
    await withBusy(button, "Logging in…", async () => {
      const session = await api("/auth/login", { method: "POST", body: { email, password }, auth: false });
      saveSession(session);
      flash(`Welcome back, ${session.user.full_name}!`);
      location.assign(next);
    });
  } catch (error) {
    showFormError(form, error);
  }
});
