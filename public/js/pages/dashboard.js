// Leader dashboard: create clubs, review applications, manage members, edit or delete a club.
import { api, getCategories } from "../api.js";
import { initLayout } from "../layout.js";
import {
  avatar, categoryBadge, clearFieldErrors, confirmDialog, doneLoading, formatDate, h, icon, param,
  pluralize, renderEmpty, renderError, renderLoading, setFieldError, showFormError, statusBadge,
  timeAgo, toast, withBusy,
} from "../ui.js";

if (initLayout({ active: "dashboard", requireAuth: true })) {
  const listBox = document.getElementById("club-list");
  const panel = document.getElementById("club-panel");
  const state = {
    clubs: [],
    selectedId: Number(param("club")) || null,
    tab: param("tab") || "applications",
    appFilter: "pending",
  };
  let categories = [];
  const label = (value) => categories.find((c) => c.value === value)?.label || value;

  const selected = () => state.clubs.find((c) => c.id === state.selectedId);

  function syncUrl() {
    const query = new URLSearchParams();
    if (state.selectedId) query.set("club", String(state.selectedId));
    if (state.tab !== "applications") query.set("tab", state.tab);
    history.replaceState(null, "", query.toString() ? `?${query}` : location.pathname);
  }

  // ---------- sidebar ------------------------------------------------------------------------

  async function loadClubs() {
    renderLoading(listBox, { label: "Loading your clubs…" });
    try {
      state.clubs = await api("/me/clubs");
      // Admins may open any club from its page; show it here if they can manage it.
      if (state.selectedId && !selected()) {
        const club = await api(`/clubs/${state.selectedId}`).catch(() => null);
        if (club?.viewer?.can_manage) state.clubs.push({ ...club, pending_count: null, adminView: true });
      }
      if (!selected()) state.selectedId = state.clubs[0]?.id ?? null;
      renderSidebar();
      renderPanel();
    } catch (error) {
      renderError(listBox, error, loadClubs);
      panel.replaceChildren();
    }
  }

  function renderSidebar() {
    if (state.clubs.length === 0) {
      listBox.replaceChildren();
      renderEmpty(panel, {
        title: "You don't lead any clubs yet",
        text: "Create a club and you'll review applications and manage members here.",
        iconName: "crown",
        action: h("button", { class: "btn btn--primary", type: "button", onclick: () => openClubDialog() }, icon("plus"), "Create your first club"),
      });
      return;
    }
    listBox.replaceChildren(
      h("ul", { class: "side-list" },
        state.clubs.map((club) =>
          h("li", {},
            h("button", {
              type: "button",
              class: `side-item ${club.id === state.selectedId ? "is-active" : ""}`,
              "aria-current": club.id === state.selectedId ? "true" : null,
              onclick: () => {
                state.selectedId = club.id;
                state.appFilter = "pending";
                renderSidebar();
                renderPanel();
              },
            },
              h("span", { class: "side-item__name", text: club.name }),
              h("span", { class: "side-item__meta" },
                h("span", { class: "muted small", text: club.adminView ? "Admin access" : pluralize(club.member_count, "member") }),
                club.pending_count ? h("span", { class: "count-badge", text: String(club.pending_count), "aria-label": `${club.pending_count} pending` }) : null,
              ),
            ),
          ),
        ),
      ),
    );
    doneLoading(listBox);
  }

  // ---------- main panel ---------------------------------------------------------------------

  const TABS = [
    { key: "applications", label: "Applications" },
    { key: "members", label: "Members" },
    { key: "settings", label: "Settings" },
  ];

  function renderPanel() {
    syncUrl();
    const club = selected();
    if (!club) return;
    const content = h("div", { class: "panel__content", id: "panel-content", role: "tabpanel", "aria-labelledby": `dtab-${state.tab}` });
    panel.replaceChildren(
      h("div", { class: "panel__head" },
        h("div", {},
          h("div", { class: "panel__badges" },
            categoryBadge(club.category, label(club.category)),
            club.is_recruiting
              ? h("span", { class: "badge badge--open", text: "Recruiting" })
              : h("span", { class: "badge badge--closed", text: "Not recruiting" }),
          ),
          h("h2", { class: "panel__title", text: club.name }),
          h("p", { class: "muted small", text: [pluralize(club.member_count, "member"), club.founded_year ? `founded ${club.founded_year}` : null].filter(Boolean).join(" · ") }),
        ),
        h("a", { class: "btn btn--ghost btn--sm", href: `/club.html?id=${club.id}` }, "View public page", icon("arrowRight")),
      ),
      h("div", { class: "tabs", role: "tablist", "aria-label": "Club management" },
        TABS.map((tab) =>
          h("button", {
            type: "button",
            role: "tab",
            id: `dtab-${tab.key}`,
            class: `tab ${state.tab === tab.key ? "is-active" : ""}`,
            "aria-selected": String(state.tab === tab.key),
            "aria-controls": "panel-content",
            onclick: () => {
              state.tab = tab.key;
              renderPanel();
            },
          }, tab.label,
          tab.key === "applications" && club.pending_count ? h("span", { class: "tab__count", text: String(club.pending_count) }) : null),
        ),
      ),
      content,
    );
    if (state.tab === "members") loadMembers(club, content);
    else if (state.tab === "settings") renderSettings(club, content);
    else loadApplications(club, content);
  }

  async function refreshAfterChange() {
    const id = state.selectedId;
    try {
      const fresh = await api("/me/clubs");
      const admin = state.clubs.filter((c) => c.adminView && !fresh.some((f) => f.id === c.id));
      for (const extra of admin) {
        const club = await api(`/clubs/${extra.id}`).catch(() => null);
        if (club) fresh.push({ ...club, pending_count: null, adminView: true });
      }
      state.clubs = fresh;
      state.selectedId = fresh.some((c) => c.id === id) ? id : fresh[0]?.id ?? null;
    } catch (error) {
      toast(error.message, "error");
    }
    renderSidebar();
    renderPanel();
  }

  // ---------- applications -------------------------------------------------------------------

  async function loadApplications(club, box) {
    const filter = h("select", { id: "app-filter", class: "select select--sm" },
      [["pending", "Pending"], ["approved", "Approved"], ["rejected", "Rejected"], ["cancelled", "Withdrawn"], ["", "All applications"]]
        .map(([value, text]) => h("option", { value, selected: state.appFilter === value, text })),
    );
    filter.addEventListener("change", () => {
      state.appFilter = filter.value;
      loadApplications(club, box);
    });
    const results = h("div", { "aria-live": "polite" });
    box.replaceChildren(
      h("div", { class: "panel__toolbar" }, h("label", { for: "app-filter", class: "small muted", text: "Show" }), filter),
      results,
    );
    renderLoading(results, { label: "Loading applications…" });
    try {
      const query = state.appFilter ? `?status=${state.appFilter}` : "";
      const apps = await api(`/clubs/${club.id}/applications${query}`);
      if (apps.length === 0) {
        renderEmpty(results, {
          title: state.appFilter === "pending" ? "No pending applications" : "Nothing here",
          text: state.appFilter === "pending"
            ? (club.is_recruiting ? "New applications will appear here." : "Your club is not recruiting. Turn recruiting on in Settings.")
            : "No applications with this status.",
        });
        return;
      }
      results.replaceChildren(h("ul", { class: "item-list" }, apps.map((app) => applicationRow(app))));
      doneLoading(results);
    } catch (error) {
      renderError(results, error, () => loadApplications(club, box));
    }
  }

  function applicationRow(app) {
    const actions = h("div", { class: "item__actions" });
    if (app.status === "pending") {
      const approve = h("button", { class: "btn btn--success btn--sm", type: "button" }, icon("check"), "Approve");
      const reject = h("button", { class: "btn btn--danger-ghost btn--sm", type: "button" }, icon("x"), "Reject");
      approve.addEventListener("click", () => decide(app, "approve", approve, reject));
      reject.addEventListener("click", () => decide(app, "reject", reject, approve));
      actions.append(approve, reject);
    }
    return h("li", { class: "item card" },
      h("div", { class: "item__main" },
        h("div", { class: "person person--lg" }, avatar(app.applicant.full_name),
          h("div", {},
            h("strong", { text: app.applicant.full_name }),
            h("p", { class: "muted small", text: `${app.applicant.email} · applied ${timeAgo(app.created_at)}` }),
          ),
        ),
        app.message ? h("p", { class: "item__message", text: `“${app.message}”` }) : h("p", { class: "muted small", text: "No message." }),
      ),
      h("div", { class: "item__side" }, statusBadge(app.status), actions),
    );
  }

  async function decide(app, action, button, other) {
    if (action === "reject") {
      const ok = await confirmDialog({
        title: `Reject ${app.applicant.full_name}?`,
        message: "They will see the application as rejected and may apply again later.",
        confirmText: "Reject",
        danger: true,
      });
      if (!ok) return;
    }
    other.disabled = true;
    try {
      await withBusy(button, action === "approve" ? "Approving…" : "Rejecting…",
        () => api(`/applications/${app.id}/${action}`, { method: "POST" }));
      toast(action === "approve" ? `${app.applicant.full_name} is now a member.` : "Application rejected.");
    } catch (error) {
      toast(error.message, "error");
    }
    refreshAfterChange();
  }

  // ---------- members ------------------------------------------------------------------------

  async function loadMembers(club, box) {
    renderLoading(box, { label: "Loading members…" });
    try {
      const members = await api(`/clubs/${club.id}/members`);
      if (members.length <= 1) {
        box.replaceChildren(memberList(club, members));
        box.append(h("p", { class: "muted small center", text: "Approved applicants will appear here." }));
        return;
      }
      box.replaceChildren(memberList(club, members));
      doneLoading(box);
    } catch (error) {
      renderError(box, error, () => loadMembers(club, box));
    }
  }

  function memberList(club, members) {
    return h("ul", { class: "member-list member-list--manage" },
      members.map((m) => {
        let action = null;
        if (m.role === "leader") action = h("span", { class: "badge badge--leader", text: "Leader" });
        else {
          action = h("button", { class: "btn btn--danger-ghost btn--sm", type: "button" }, "Remove");
          action.addEventListener("click", async () => {
            const ok = await confirmDialog({
              title: `Remove ${m.full_name}?`,
              message: `${m.full_name} will no longer be a member of ${club.name}.`,
              confirmText: "Remove member",
              danger: true,
            });
            if (!ok) return;
            try {
              await withBusy(action, "Removing…", () => api(`/clubs/${club.id}/members/${m.user_id}`, { method: "DELETE" }));
              toast(`${m.full_name} was removed.`);
            } catch (error) {
              toast(error.message, "error");
            }
            refreshAfterChange();
          });
        }
        return h("li", { class: "member" },
          avatar(m.full_name),
          h("div", { class: "member__info" },
            h("strong", { text: m.full_name }),
            h("span", { class: "muted small", text: [m.email, m.role === "leader" ? "Leader" : `joined ${formatDate(m.joined_at)}`].filter(Boolean).join(" · ") }),
          ),
          action,
        );
      }),
    );
  }

  // ---------- club form (create dialog + settings tab) ---------------------------------------

  function clubForm(club, onSubmit, submitText, p = "f-") {
    const count = h("span", { class: "field__hint", text: `${club?.description?.length || 0} / 2000` });
    const description = h("textarea", {
      id: `${p}description`, name: "description", rows: "5", minlength: "10", maxlength: "2000", required: true,
      "aria-describedby": "description-error",
    });
    description.value = club?.description || "";
    description.addEventListener("input", () => (count.textContent = `${description.value.length} / 2000`));
    const name = h("input", { id: `${p}name`, name: "name", type: "text", minlength: "3", maxlength: "80", required: true, "aria-describedby": "name-error" });
    name.value = club?.name || "";
    const category = h("select", { id: `${p}category`, name: "category", class: "select", required: true, "aria-describedby": "category-error" },
      h("option", { value: "", text: "Choose a category…", disabled: true, selected: !club }),
      categories.map((c) => h("option", { value: c.value, text: c.label, selected: club?.category === c.value })),
    );
    const founded = h("input", {
      id: `${p}founded`, name: "founded_year", type: "number", min: "1990", max: String(new Date().getFullYear()),
      inputmode: "numeric", placeholder: "e.g. 2011", "aria-describedby": "founded_year-error",
    });
    founded.value = club?.founded_year ?? "";
    const recruiting = h("input", { type: "checkbox", name: "is_recruiting", id: `${p}recruiting` });
    recruiting.checked = club ? club.is_recruiting : true;
    const submit = h("button", { class: "btn btn--primary", type: "submit" }, submitText);

    const form = h("form", { class: "form", novalidate: true },
      h("div", { class: "form-error", role: "alert", tabindex: "-1", hidden: true }),
      h("div", { class: "field" }, h("label", { for: `${p}name`, text: "Club name" }), name, h("p", { class: "field__error", id: "name-error" })),
      h("div", { class: "field" }, h("label", { for: `${p}category`, text: "Category" }), category, h("p", { class: "field__error", id: "category-error" })),
      h("div", { class: "field" }, h("label", { for: `${p}founded`, text: "Founded (year, optional)" }), founded, h("p", { class: "field__error", id: "founded_year-error" })),
      h("div", { class: "field" }, h("label", { for: `${p}description`, text: "Description" }), description, count, h("p", { class: "field__error", id: "description-error" })),
      h("label", { class: "switch" }, recruiting, h("span", { class: "switch__track", "aria-hidden": "true" }), h("span", { text: "Accepting new applications" })),
      h("div", { class: "form__actions" }, submit),
    );
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      clearFieldErrors(form);
      const payload = {
        name: name.value.trim(),
        category: category.value,
        description: description.value.trim(),
        is_recruiting: recruiting.checked,
        founded_year: founded.value ? Number(founded.value) : null,
      };
      if (payload.name.length < 3) return setFieldError(form, "name", "Name must be at least 3 characters.");
      if (!payload.category) return setFieldError(form, "category", "Choose a category.");
      if (payload.description.length < 10) return setFieldError(form, "description", "Description must be at least 10 characters.");
      try {
        await withBusy(submit, "Saving…", () => onSubmit(payload));
      } catch (error) {
        if (error.status === 409) setFieldError(form, "name", error.message); // duplicate name
        else showFormError(form, error);
      }
    });
    return form;
  }

  function openClubDialog() {
    const dialog = h("dialog", { class: "dialog", "aria-labelledby": "new-club-title" });
    const close = h("button", { class: "icon-btn dialog__close", type: "button", "aria-label": "Close", onclick: () => dialog.close() }, icon("x"));
    const form = clubForm(null, async (payload) => {
      const club = await api("/clubs", { method: "POST", body: payload });
      dialog.close();
      toast(`“${club.name}” created. You are its leader!`);
      state.selectedId = club.id;
      state.tab = "applications";
      await refreshAfterChange();
    }, "Create club", "new-");
    dialog.append(h("div", { class: "dialog__body" }, close, h("h2", { id: "new-club-title", class: "dialog__title", text: "Start a new club" }), form));
    dialog.addEventListener("close", () => dialog.remove());
    document.body.append(dialog);
    dialog.showModal();
    dialog.querySelector("#new-name").focus();
  }

  function renderSettings(club, box) {
    const form = clubForm(club, async (payload) => {
      await api(`/clubs/${club.id}`, { method: "PATCH", body: payload });
      toast("Club details saved.");
      await refreshAfterChange();
    }, "Save changes");

    const del = h("button", { class: "btn btn--danger", type: "button" }, icon("trash"), "Delete club");
    del.addEventListener("click", async () => {
      const ok = await confirmDialog({
        title: `Delete ${club.name}?`,
        message: "This permanently deletes the club, its members list and all applications. This cannot be undone.",
        confirmText: "Delete club",
        danger: true,
      });
      if (!ok) return;
      try {
        await withBusy(del, "Deleting…", () => api(`/clubs/${club.id}`, { method: "DELETE" }));
        toast(`“${club.name}” was deleted.`);
        state.selectedId = null;
        state.tab = "applications";
        refreshAfterChange();
      } catch (error) {
        toast(error.message, "error");
      }
    });

    box.replaceChildren(
      form,
      h("div", { class: "danger-zone" },
        h("div", {}, h("h3", { text: "Danger zone" }), h("p", { class: "muted small", text: "Deleting a club removes all of its memberships and applications." })),
        del,
      ),
    );
  }

  document.getElementById("new-club-btn").addEventListener("click", () => openClubDialog());

  (async () => {
    try {
      categories = await getCategories();
    } catch {
      categories = [];
    }
    await loadClubs();
    if (param("new") === "1") {
      history.replaceState(null, "", location.pathname);
      openClubDialog();
    }
  })();
}
