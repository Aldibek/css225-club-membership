// Club directory: search, category chips, recruiting filter, pagination. State lives in the URL.
import { api, getCategories } from "../api.js";
import { isLoggedIn } from "../auth.js";
import { initLayout } from "../layout.js";
import {
  avatar, categoryBadge, debounce, h, icon, pluralize, renderEmpty, renderError, renderLoading, doneLoading,
} from "../ui.js";

initLayout({ active: "clubs" });

const grid = document.getElementById("club-grid");
const pagination = document.getElementById("pagination");
const resultCount = document.getElementById("result-count");
const searchInput = document.getElementById("search");
const recruitingInput = document.getElementById("recruiting");
const chips = document.getElementById("category-chips");

const params = new URLSearchParams(location.search);
const state = {
  search: params.get("search") || "",
  category: params.get("category") || "",
  recruiting: params.get("recruiting") === "true",
  page: Math.max(1, Number(params.get("page")) || 1),
};
let categoryLabels = {};
let controller;

searchInput.value = state.search;
recruitingInput.checked = state.recruiting;

function syncUrl() {
  const query = new URLSearchParams();
  if (state.search) query.set("search", state.search);
  if (state.category) query.set("category", state.category);
  if (state.recruiting) query.set("recruiting", "true");
  if (state.page > 1) query.set("page", String(state.page));
  const qs = query.toString();
  history.replaceState(null, "", qs ? `?${qs}` : location.pathname);
}

function renderHero(total) {
  const actions = document.getElementById("hero-actions");
  actions.replaceChildren(
    isLoggedIn()
      ? h("a", { class: "btn btn--light", href: "/dashboard.html?new=1" }, icon("plus"), "Start a club")
      : h("a", { class: "btn btn--light", href: "/register.html" }, "Create a free account"),
    h("a", { class: "btn btn--outline-light", href: "#directory-title" }, "Browse clubs"),
  );
  if (total !== undefined && !state.search && !state.category && !state.recruiting) {
    document.getElementById("hero-stats").replaceChildren(
      h("div", {}, h("dt", { text: "Clubs" }), h("dd", { text: String(total) })),
      h("div", {}, h("dt", { text: "Categories" }), h("dd", { text: String(Object.keys(categoryLabels).length) })),
    );
  }
}

function renderChips() {
  const options = [["", "All"], ...Object.entries(categoryLabels)];
  chips.replaceChildren(
    ...options.map(([value, label]) =>
      h("button", {
        type: "button",
        class: `chip ${value ? `cat--${value}` : ""} ${state.category === value ? "is-active" : ""}`,
        "aria-pressed": String(state.category === value),
        onclick: () => {
          state.category = value;
          state.page = 1;
          renderChips();
          load();
        },
      }, label),
    ),
  );
}

function monogram(name) {
  const words = name.split(/\s+/).filter((w) => /^[\p{L}\p{N}]/u.test(w));
  return (words.length > 1 ? words[0][0] + words[1][0] : name.slice(0, 2)).toUpperCase();
}

function clubCard(club) {
  return h("article", { class: `club-card cat--${club.category}` },
    h("div", { class: "club-card__cover", "aria-hidden": "true" },
      h("span", { class: "club-card__mono", text: monogram(club.name) }),
    ),
    h("div", { class: "club-card__top" },
      categoryBadge(club.category, categoryLabels[club.category]),
      club.is_recruiting
        ? h("span", { class: "badge badge--open", text: "Recruiting" })
        : h("span", { class: "badge badge--closed", text: "Closed" }),
    ),
    h("h3", { class: "club-card__title" },
      h("a", { href: `/club.html?id=${club.id}`, class: "stretched-link", text: club.name }),
    ),
    h("p", { class: "club-card__desc", text: club.description }),
    h("div", { class: "club-card__footer" },
      h("span", { class: "person" }, avatar(club.leader.full_name, "sm"), h("span", { text: club.leader.full_name })),
      h("span", { class: "meta" }, icon("users"), h("span", { text: String(club.member_count) }),
        h("span", { class: "sr-only", text: " members" })),
    ),
  );
}

function renderPagination(data) {
  if (data.pages <= 1) {
    pagination.replaceChildren();
    return;
  }
  const go = (page) => {
    state.page = page;
    load();
    document.getElementById("directory-title").scrollIntoView({ behavior: "smooth" });
  };
  pagination.replaceChildren(
    h("button", { class: "btn btn--ghost btn--sm", type: "button", disabled: data.page <= 1, onclick: () => go(data.page - 1) },
      icon("arrowLeft"), "Previous"),
    h("span", { class: "pagination__info", text: `Page ${data.page} of ${data.pages}` }),
    h("button", { class: "btn btn--ghost btn--sm", type: "button", disabled: data.page >= data.pages, onclick: () => go(data.page + 1) },
      "Next", icon("arrowRight")),
  );
}

function clearFilters() {
  Object.assign(state, { search: "", category: "", recruiting: false, page: 1 });
  searchInput.value = "";
  recruitingInput.checked = false;
  renderChips();
  load();
}

async function load() {
  syncUrl();
  controller?.abort();
  controller = new AbortController();
  renderLoading(grid, { label: "Loading clubs…", skeletons: 6 });
  resultCount.textContent = "";

  const query = new URLSearchParams({ page: String(state.page), size: "9" });
  if (state.search) query.set("search", state.search);
  if (state.category) query.set("category", state.category);
  if (state.recruiting) query.set("recruiting", "true");

  try {
    const data = await api(`/clubs?${query}`, { signal: controller.signal });
    if (data.items.length === 0 && data.total > 0 && state.page > 1) {
      state.page = data.pages; // page out of range (e.g. after a filter change)
      return load();
    }
    resultCount.textContent = pluralize(data.total, "club");
    renderPagination(data);
    renderHero(data.total);
    if (data.items.length === 0) {
      const filtered = state.search || state.category || state.recruiting;
      renderEmpty(grid, {
        title: filtered ? "No clubs match your filters" : "No clubs yet",
        text: filtered ? "Try another search or category." : "Be the first to start a club on campus!",
        iconName: "search",
        action: filtered
          ? h("button", { class: "btn btn--secondary", type: "button", onclick: clearFilters }, "Clear filters")
          : isLoggedIn() ? h("a", { class: "btn btn--primary", href: "/dashboard.html?new=1" }, "Start a club") : null,
      });
      return;
    }
    grid.replaceChildren(...data.items.map(clubCard));
    doneLoading(grid);
  } catch (error) {
    if (error.name === "AbortError") return;
    pagination.replaceChildren();
    renderError(grid, error, load);
  }
}

searchInput.addEventListener("input", debounce(() => {
  state.search = searchInput.value.trim();
  state.page = 1;
  load();
}, 300));
recruitingInput.addEventListener("change", () => {
  state.recruiting = recruitingInput.checked;
  state.page = 1;
  load();
});
document.getElementById("filters").addEventListener("submit", (event) => event.preventDefault());

renderHero();
try {
  const categories = await getCategories();
  categoryLabels = Object.fromEntries(categories.map((c) => [c.value, c.label]));
} catch {
  categoryLabels = {};
}
renderChips();
load();
