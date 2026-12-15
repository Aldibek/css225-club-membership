// Club details: apply / withdraw / leave, depending on how the viewer relates to the club.
import { api, getCategories } from "../api.js";
import { loginUrl } from "../auth.js";
import { initLayout } from "../layout.js";
import {
  avatar, categoryBadge, confirmDialog, doneLoading, formatDate, h, icon, param, pluralize,
  renderEmpty, renderError, renderLoading, statusBadge, toast, withBusy,
} from "../ui.js";

initLayout({ active: "clubs" });

const root = document.getElementById("club-root");
const clubId = Number(param("id"));
let labels = {};

async function load() {
  if (!Number.isInteger(clubId) || clubId < 1) {
    renderEmpty(root, { title: "Club not found", text: "The link looks broken.", iconName: "alert" });
    return;
  }
  renderLoading(root, { label: "Loading club…" });
  try {
    const [club, categories] = await Promise.all([api(`/clubs/${clubId}`), getCategories()]);
    labels = Object.fromEntries(categories.map((c) => [c.value, c.label]));
    document.title = `${club.name} · ClubHub`;
    render(club);
  } catch (error) {
    if (error.status === 404) {
      renderEmpty(root, {
        title: "Club not found",
        text: "It may have been deleted by its leader.",
        iconName: "alert",
        action: h("a", { class: "btn btn--secondary", href: "/" }, "Back to clubs"),
      });
    } else {
      renderError(root, error, load);
    }
  }
}

function render(club) {
  const membersBox = h("div", { class: "members", id: "members" });
  root.replaceChildren(
    h("div", { class: "club-layout" },
      h("article", { class: `club-main card cat--${club.category}` },
        h("div", { class: "club-hero" },
          h("div", { class: "club-hero__badges" },
            categoryBadge(club.category, labels[club.category]),
            club.is_recruiting
              ? h("span", { class: "badge badge--open", text: "Recruiting" })
              : h("span", { class: "badge badge--closed", text: "Not recruiting" }),
          ),
          h("h1", { class: "club-hero__title", text: club.name }),
          h("ul", { class: "facts" },
            h("li", {}, icon("crown"), h("span", { text: `Led by ${club.leader.full_name}` })),
            h("li", {}, icon("users"), h("span", { text: pluralize(club.member_count, "member") })),
            club.founded_year
              ? h("li", {}, icon("calendar"), h("span", { text: `Founded ${club.founded_year}` }))
              : null,
          ),
        ),
        h("h2", { class: "section__title", text: "About" }),
        h("p", { class: "prose", text: club.description }),
        h("h2", { class: "section__title", text: "Members" }),
        membersBox,
      ),
      h("aside", { class: "club-side" }, actionPanel(club)),
    ),
  );
  doneLoading(root);
  loadMembers(club, membersBox);
}

function actionPanel(club) {
  const { viewer } = club;
  const panel = h("div", { class: "card action-card" });

  if (!viewer.authenticated) {
    panel.append(
      h("h2", { text: "Interested?" }),
      h("p", { class: "muted", text: "Log in or create an account to apply to this club." }),
      h("a", { class: "btn btn--primary btn--block", href: loginUrl() }, "Log in to apply"),
      h("a", { class: "btn btn--ghost btn--block", href: "/register.html" }, "Create an account"),
    );
    return panel;
  }

  if (viewer.can_manage) {
    panel.append(
      h("div", { class: "action-card__status" }, icon("crown"),
        h("strong", { text: viewer.is_leader ? "You lead this club" : "You can manage this club (admin)" })),
      h("p", { class: "muted", text: "Review applications, manage members and edit club details." }),
      h("a", { class: "btn btn--primary btn--block", href: `/dashboard.html?club=${club.id}` }, "Open leader dashboard"),
    );
    if (viewer.is_leader) return panel;
  }

  const membership = viewer.membership;
  if (membership?.status === "approved") {
    const leaveBtn = h("button", { class: "btn btn--danger-ghost btn--block", type: "button" }, "Leave club");
    leaveBtn.addEventListener("click", async () => {
      const ok = await confirmDialog({
        title: `Leave ${club.name}?`,
        message: "You can apply again later, but the leader will need to approve you.",
        confirmText: "Leave club",
        danger: true,
      });
      if (!ok) return;
      await runAction(leaveBtn, "Leaving…", () => api(`/clubs/${club.id}/leave`, { method: "POST" }), "You left the club.");
    });
    panel.append(
      h("div", { class: "action-card__status" }, statusBadge("approved"), h("strong", { text: "You're a member" })),
      h("p", { class: "muted", text: "Welcome aboard! You can see the member list below." }),
      leaveBtn,
    );
    return panel;
  }

  if (membership?.status === "pending") {
    const cancelBtn = h("button", { class: "btn btn--secondary btn--block", type: "button" }, "Withdraw application");
    cancelBtn.addEventListener("click", async () => {
      const ok = await confirmDialog({
        title: "Withdraw your application?",
        message: "The leader will no longer see it. You can apply again later.",
        confirmText: "Withdraw",
      });
      if (!ok) return;
      await runAction(cancelBtn, "Withdrawing…",
        () => api(`/applications/${membership.id}/cancel`, { method: "POST" }), "Application withdrawn.");
    });
    panel.append(
      h("div", { class: "action-card__status" }, statusBadge("pending"), h("strong", { text: "Application sent" })),
      h("p", { class: "muted", text: "The club leader will review it soon. Track it on the My clubs page." }),
      cancelBtn,
      h("a", { class: "btn btn--ghost btn--block", href: "/my.html" }, "Go to My clubs"),
    );
    return panel;
  }

  if (viewer.can_manage) return panel; // admin who is not a member: nothing more to show

  if (!club.is_recruiting) {
    panel.append(
      h("h2", { text: "Applications closed" }),
      h("p", { class: "muted", text: "This club is not accepting new members right now. Check back later." }),
    );
    return panel;
  }

  panel.append(applyForm(club));
  return panel;
}

function applyForm(club) {
  const counter = h("span", { class: "field__hint", id: "message-count", text: "0 / 500" });
  const textarea = h("textarea", {
    id: "message", name: "message", rows: "4", maxlength: "500",
    placeholder: "Tell the leader why you want to join (optional)",
    "aria-describedby": "message-count message-error",
  });
  textarea.addEventListener("input", () => (counter.textContent = `${textarea.value.length} / 500`));
  const submit = h("button", { class: "btn btn--primary btn--block", type: "submit" }, "Apply to join");
  const form = h("form", { class: "form", novalidate: true },
    h("h2", { text: "Join this club" }),
    h("div", { class: "field" },
      h("label", { for: "message", text: "Message to the leader" }),
      textarea,
      counter,
      h("p", { class: "field__error", id: "message-error" }),
    ),
    submit,
  );
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    await runAction(submit, "Sending…",
      () => api(`/clubs/${club.id}/applications`, { method: "POST", body: { message: textarea.value.trim() || null } }),
      "Application sent! The leader will review it.");
  });
  return form;
}

async function runAction(button, busyLabel, request, successMessage) {
  try {
    await withBusy(button, busyLabel, request);
    toast(successMessage);
  } catch (error) {
    toast(error.message, "error");
  }
  await load(); // always re-read the real state from the server
}

async function loadMembers(club, box) {
  if (!club.viewer.authenticated) {
    box.replaceChildren(
      h("p", { class: "muted" }, "The member list is visible to logged-in students. ",
        h("a", { href: loginUrl(), text: "Log in" })),
    );
    return;
  }
  renderLoading(box, { label: "Loading members…" });
  try {
    const members = await api(`/clubs/${club.id}/members`);
    const LIMIT = club.showAllMembers ? Infinity : 24;
    const list = h("ul", { class: "member-list" },
        members.slice(0, LIMIT).map((m) =>
          h("li", { class: "member" },
            avatar(m.full_name),
            h("div", { class: "member__info" },
              h("strong", { text: m.full_name }),
              h("span", { class: "muted small", text: m.role === "leader" ? `Since ${formatDate(m.joined_at)}` : `Joined ${formatDate(m.joined_at)}` }),
            ),
            m.role === "leader" ? h("span", { class: "badge badge--leader", text: "Leader" }) : null,
          ),
        ),
    );
    box.replaceChildren(list);
    if (members.length > LIMIT) {
      const more = h("button", { class: "btn btn--ghost btn--sm members__more", type: "button" },
        `Show all ${members.length} members`);
      more.addEventListener("click", () => {
        club.showAllMembers = true;
        loadMembers(club, box);
      });
      if (!club.showAllMembers) box.append(more);
    }
    doneLoading(box);
  } catch (error) {
    renderError(box, error, () => loadMembers(club, box));
  }
}

load();
