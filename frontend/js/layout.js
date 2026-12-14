// Shared page chrome: header with navigation, theme switch, user menu and footer.
import { clearSession, getUser, isLoggedIn, loginUrl } from "./auth.js";
import { avatar, flash, h, icon, showFlash } from "./ui.js";

const NAV = [
  { href: "/", label: "Explore clubs", key: "clubs", icon: "grid" },
  { href: "/my.html", label: "My clubs", key: "my", icon: "users", auth: true },
  { href: "/dashboard.html", label: "Leader dashboard", key: "dashboard", icon: "crown", auth: true },
];

export function logout() {
  clearSession();
  flash("You have been logged out.", "info");
  location.assign("/");
}

function themeToggle() {
  const isDark = () => document.documentElement.dataset.theme === "dark";
  const button = h("button", {
    class: "icon-btn",
    type: "button",
    "aria-label": "Toggle dark mode",
    "aria-pressed": String(isDark()),
    onclick: () => {
      const next = isDark() ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      localStorage.setItem("clubhub.theme", next);
      button.setAttribute("aria-pressed", String(next === "dark"));
      button.replaceChildren(icon(next === "dark" ? "sun" : "moon"));
    },
  }, icon(isDark() ? "sun" : "moon"));
  return button;
}

function renderHeader(active) {
  const user = getUser();
  const links = NAV.filter((item) => !item.auth || user).map((item) =>
    h("li", {},
      h("a", {
        href: item.href,
        class: `nav__link ${item.key === active ? "is-active" : ""}`,
        "aria-current": item.key === active ? "page" : null,
      }, icon(item.icon), h("span", { text: item.label })),
    ),
  );

  const account = user
    ? h("div", { class: "account" },
        h("span", { class: "account__user" }, avatar(user.full_name, "sm"), h("span", { class: "account__name", text: user.full_name })),
        h("button", { class: "btn btn--ghost btn--sm", type: "button", onclick: logout }, icon("logout"), h("span", { text: "Log out" })),
      )
    : h("div", { class: "account" },
        h("a", { class: "btn btn--ghost btn--sm", href: loginUrl() }, "Log in"),
        h("a", { class: "btn btn--primary btn--sm", href: "/register.html" }, "Sign up"),
      );

  const nav = h("nav", { class: "nav", id: "main-nav", "aria-label": "Main" }, h("ul", { class: "nav__list" }, links), account);
  const menuButton = h("button", {
    class: "icon-btn nav-toggle",
    type: "button",
    "aria-label": "Open menu",
    "aria-expanded": "false",
    "aria-controls": "main-nav",
    onclick: () => {
      const open = nav.classList.toggle("is-open");
      menuButton.setAttribute("aria-expanded", String(open));
    },
  }, icon("menu"));

  const header = document.getElementById("site-header");
  header.className = "site-header";
  header.replaceChildren(
    h("div", { class: "container site-header__inner" },
      h("a", { class: "brand", href: "/", "aria-label": "ClubHub home" },
        h("img", { src: "/favicon.svg", alt: "", width: "32", height: "32" }),
        h("span", { text: "ClubHub" }),
      ),
      nav,
      h("div", { class: "site-header__tools" }, themeToggle(), menuButton),
    ),
  );
}

function renderFooter() {
  const footer = document.getElementById("site-footer");
  if (!footer) return;
  footer.className = "site-footer";
  footer.replaceChildren(
    h("div", { class: "container site-footer__inner" },
      h("span", { text: `ClubHub · Student Club Membership · ${new Date().getFullYear()}` }),
      h("a", { href: "/docs", text: "API docs" }),
    ),
  );
}

/**
 * Call at the top of every page script.
 * requireAuth: redirect anonymous visitors to the login page (UI only; the API enforces it too).
 */
export function initLayout({ active, requireAuth = false } = {}) {
  if (requireAuth && !isLoggedIn()) {
    flash("Please log in to open that page.", "info");
    location.replace(loginUrl());
    return false;
  }
  renderHeader(active);
  renderFooter();
  showFlash();
  return true;
}
