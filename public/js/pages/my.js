// "My clubs": the student's memberships, pending applications and history.
import { api, getCategories } from "../api.js";
import { initLayout } from "../layout.js";
import {
  categoryBadge, confirmDialog, doneLoading, formatDate, h, icon, pluralize, renderEmpty,
  renderError, renderLoading, statusBadge, timeAgo, toast, withBusy,
} from "../ui.js";

if (initLayout({ active: "my", requireAuth: true })) {
  const list = document.getElementById("my-list");
  const tabsBox = document.getElementById("my-tabs");
  const statsBox = document.getElementById("my-stats");
  const ledBox = document.getElementById("led-list");

  const TABS = [
    { key: "active", label: "Memberships", statuses: ["approved"] },
    { key: "pending", label: "Pending", statuses: ["pending"] },
    { key: "history", label: "History", statuses: ["rejected", "cancelled", "left", "removed"] },
  ];
  let current = new URLSearchParams(location.search).get("tab") || "active";
  let items = [];
  let labels = {};

  const renderTabs = () => {
    tabsBox.replaceChildren(
      ...TABS.map((tab) => {
        const count = items.filter((m) => tab.statuses.includes(m.status)).length;
        const selected = tab.key === current;
        return h("button", {
          class: `tab ${selected ? "is-active" : ""}`,
          role: "tab",
          type: "button",
          id: `tab-${tab.key}`,
          "aria-selected": String(selected),
          "aria-controls": "my-list",
          tabindex: selected ? "0" : "-1",
          onclick: () => {
            current = tab.key;
            history.replaceState(null, "", `?tab=${tab.key}`);
            renderTabs();
            renderList();
          },
          onkeydown: (event) => {
            if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
            const index = TABS.findIndex((t) => t.key === current);
            const nextIndex = (index + (event.key === "ArrowRight" ? 1 : -1) + TABS.length) % TABS.length;
            current = TABS[nextIndex].key;
            renderTabs();
            renderList();
            document.getElementById(`tab-${current}`).focus();
          },
        }, tab.label, h("span", { class: "tab__count", text: String(count) }));
      }),
    );
    list.setAttribute("aria-labelledby", `tab-${current}`);
  };

  const renderStats = () => {
    const count = (status) => items.filter((m) => m.status === status).length;
    statsBox.replaceChildren(
      stat("Clubs joined", count("approved"), "users"),
      stat("Pending applications", count("pending"), "inbox"),
      stat("Total applications", items.length, "calendar"),
    );
  };

  const stat = (label, value, iconName) =>
    h("div", { class: "stat card" },
      h("span", { class: "stat__icon" }, icon(iconName)),
      h("div", {}, h("p", { class: "stat__value", text: String(value) }), h("p", { class: "stat__label", text: label })),
    );

  const renderList = () => {
    const tab = TABS.find((t) => t.key === current) || TABS[0];
    const visible = items.filter((m) => tab.statuses.includes(m.status));
    if (visible.length === 0) {
      const texts = {
        active: ["You haven't joined any clubs yet", "Find a club you like and apply."],
        pending: ["No pending applications", "Applications waiting for a leader's decision appear here."],
        history: ["No history yet", "Rejected, withdrawn and past memberships appear here."],
      }[tab.key];
      renderEmpty(list, {
        title: texts[0],
        text: texts[1],
        action: tab.key === "history" ? null : h("a", { class: "btn btn--primary", href: "/" }, "Explore clubs"),
      });
      return;
    }
    list.replaceChildren(h("ul", { class: "item-list" }, visible.map(row)));
    doneLoading(list);
  };

  const row = (m) => {
    const actions = h("div", { class: "item__actions" });
    if (m.status === "pending") {
      const btn = h("button", { class: "btn btn--secondary btn--sm", type: "button" }, "Withdraw");
      btn.addEventListener("click", () =>
        act(btn, "Withdraw your application?", `Your application to ${m.club.name} will be withdrawn.`, "Withdraw",
          () => api(`/applications/${m.id}/cancel`, { method: "POST" }), "Application withdrawn."));
      actions.append(btn);
    } else if (m.status === "approved") {
      const btn = h("button", { class: "btn btn--danger-ghost btn--sm", type: "button" }, "Leave");
      btn.addEventListener("click", () =>
        act(btn, `Leave ${m.club.name}?`, "You can apply again later.", "Leave club",
          () => api(`/clubs/${m.club_id}/leave`, { method: "POST" }), "You left the club.", true));
      actions.append(btn);
    } else if (["rejected", "cancelled", "left", "removed"].includes(m.status)) {
      actions.append(h("a", { class: "btn btn--ghost btn--sm", href: `/club.html?id=${m.club_id}` }, "View club"));
    }
    const when = m.status === "pending" ? `Applied ${timeAgo(m.created_at)}` :
      m.status === "approved" ? `Member since ${formatDate(m.decided_at)}` : `Updated ${formatDate(m.updated_at)}`;
    return h("li", { class: "item card" },
      h("div", { class: "item__main" },
        h("div", { class: "item__title" },
          h("a", { href: `/club.html?id=${m.club_id}`, text: m.club.name }),
          categoryBadge(m.club.category, labels[m.club.category]),
        ),
        h("p", { class: "muted small", text: when }),
        m.message ? h("p", { class: "item__message", text: `“${m.message}”` }) : null,
      ),
      h("div", { class: "item__side" }, statusBadge(m.status), actions),
    );
  };

  const act = async (button, title, message, confirmText, request, success, danger = false) => {
    if (!(await confirmDialog({ title, message, confirmText, danger }))) return;
    try {
      await withBusy(button, "Saving…", request);
      toast(success);
    } catch (error) {
      toast(error.message, "error");
    }
    load();
  };

  const loadLed = async () => {
    try {
      const clubs = await api("/me/clubs");
      if (clubs.length === 0) {
        renderEmpty(ledBox, {
          title: "You don't lead any clubs",
          text: "Have an idea? Start a club and become its leader.",
          iconName: "crown",
          action: h("a", { class: "btn btn--secondary", href: "/dashboard.html?new=1" }, "Start a club"),
        });
        return;
      }
      ledBox.replaceChildren(
        h("ul", { class: "led-grid" },
          clubs.map((c) =>
            h("li", { class: "card led-card" },
              h("a", { href: `/dashboard.html?club=${c.id}`, class: "stretched-link", text: c.name }),
              h("span", { class: "muted small", text: pluralize(c.member_count, "member") }),
              c.pending_count > 0
                ? h("span", { class: "badge badge--pending", text: `${c.pending_count} pending` })
                : h("span", { class: "badge badge--muted", text: "No pending" }),
            ),
          ),
        ),
      );
    } catch (error) {
      renderError(ledBox, error, loadLed);
    }
  };

  async function load() {
    renderLoading(list, { label: "Loading your clubs…" });
    try {
      const [memberships, categories] = await Promise.all([api("/me/memberships"), getCategories()]);
      labels = Object.fromEntries(categories.map((c) => [c.value, c.label]));
      items = memberships;
      renderStats();
      renderTabs();
      renderList();
    } catch (error) {
      renderError(list, error, load);
    }
  }

  load();
  loadLed();
}
