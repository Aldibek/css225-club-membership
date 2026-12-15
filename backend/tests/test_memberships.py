import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models import Membership, MembershipStatus


def apply(client, club, headers, message="I would like to join!"):
    return client.post(
        f"/api/clubs/{club['id']}/applications", json={"message": message}, headers=headers
    )


def test_apply_success(client, club, student):
    response = apply(client, club, student)
    assert response.status_code == 201
    assert response.json()["status"] == "pending"
    assert response.json()["message"] == "I would like to join!"


def test_duplicate_active_application_rejected(client, club, student):
    assert apply(client, club, student).status_code == 201
    second = apply(client, club, student)
    assert second.status_code == 409
    assert "pending" in second.json()["detail"]


def test_database_blocks_second_active_row(db, client, club, student):
    """Even if the service check were bypassed (race), the partial unique index refuses it."""
    apply(client, club, student)
    first = db.scalar(select(Membership))
    db.add(Membership(user_id=first.user_id, club_id=first.club_id))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_leader_cannot_apply_to_own_club(client, club, leader):
    response = apply(client, club, leader)
    assert response.status_code == 400


def test_cannot_apply_when_not_recruiting(client, leader, student, make_club):
    closed = make_club(leader, name="Closed Club", is_recruiting=False)
    assert apply(client, closed, student).status_code == 400


def test_leader_approves_and_member_listed(client, club, leader, student):
    application = apply(client, club, student).json()
    response = client.post(f"/api/applications/{application['id']}/approve", headers=leader)
    assert response.status_code == 200
    assert response.json()["status"] == "approved"

    members = client.get(f"/api/clubs/{club['id']}/members", headers=leader).json()
    assert [m["role"] for m in members] == ["leader", "member"]
    assert members[1]["email"] == "student@example.com"  # leader sees e-mails
    assert client.get(f"/api/clubs/{club['id']}").json()["member_count"] == 2

    as_member = client.get(f"/api/clubs/{club['id']}/members", headers=student).json()
    assert all(m["email"] is None for m in as_member)  # other members do not


def test_another_clubs_leader_cannot_decide(client, club, student, user_factory, make_club):
    other_leader = user_factory("OtherLeader")
    make_club(other_leader, name="Other Club")
    application = apply(client, club, student).json()

    for action in ("approve", "reject"):
        response = client.post(
            f"/api/applications/{application['id']}/{action}", headers=other_leader
        )
        assert response.status_code == 403
    listing = client.get(f"/api/clubs/{club['id']}/applications", headers=other_leader)
    assert listing.status_code == 403
    # The applicant also cannot approve their own application.
    selfie = client.post(f"/api/applications/{application['id']}/approve", headers=student)
    assert selfie.status_code == 403


def test_decision_only_on_pending(client, club, leader, student):
    application = apply(client, club, student).json()
    assert (
        client.post(f"/api/applications/{application['id']}/reject", headers=leader).status_code
        == 200
    )
    again = client.post(f"/api/applications/{application['id']}/approve", headers=leader)
    assert again.status_code == 409


def test_rejected_user_can_reapply(client, club, leader, student):
    application = apply(client, club, student).json()
    client.post(f"/api/applications/{application['id']}/reject", headers=leader)
    assert apply(client, club, student).status_code == 201


def test_cancel_own_pending_only(client, club, student, user_factory):
    application = apply(client, club, student).json()
    stranger = user_factory("Stranger")
    assert (
        client.post(f"/api/applications/{application['id']}/cancel", headers=stranger).status_code
        == 403
    )
    response = client.post(f"/api/applications/{application['id']}/cancel", headers=student)
    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
    again = client.post(f"/api/applications/{application['id']}/cancel", headers=student)
    assert again.status_code == 409


def test_leave_and_rejoin(client, club, leader, student):
    application = apply(client, club, student).json()
    client.post(f"/api/applications/{application['id']}/approve", headers=leader)
    assert apply(client, club, student).status_code == 409  # already a member

    left = client.post(f"/api/clubs/{club['id']}/leave", headers=student)
    assert left.status_code == 200 and left.json()["status"] == "left"
    assert client.post(f"/api/clubs/{club['id']}/leave", headers=student).status_code == 409
    assert apply(client, club, student).status_code == 201  # may apply again


def test_leader_cannot_leave_own_club(client, club, leader):
    assert client.post(f"/api/clubs/{club['id']}/leave", headers=leader).status_code == 400


def test_leader_removes_member_others_cannot(client, club, leader, student, user_factory):
    application = apply(client, club, student).json()
    client.post(f"/api/applications/{application['id']}/approve", headers=leader)
    student_id = client.get("/api/me", headers=student).json()["id"]

    outsider = user_factory("Outsider")
    url = f"/api/clubs/{club['id']}/members/{student_id}"
    assert client.delete(url, headers=outsider).status_code == 403
    removed = client.delete(url, headers=leader)
    assert removed.status_code == 200 and removed.json()["status"] == "removed"
    assert client.delete(url, headers=leader).status_code == 404


def test_leader_lists_applications_with_filter(client, club, leader, student, user_factory):
    apply(client, club, student)
    bob_app = apply(client, club, user_factory("Bob")).json()
    client.post(f"/api/applications/{bob_app['id']}/reject", headers=leader)

    everything = client.get(f"/api/clubs/{club['id']}/applications", headers=leader).json()
    assert len(everything) == 2
    pending = client.get(
        f"/api/clubs/{club['id']}/applications", params={"status": "pending"}, headers=leader
    ).json()
    assert [a["applicant"]["email"] for a in pending] == ["student@example.com"]


def test_my_memberships_history(client, club, leader, student, make_club):
    second = make_club(leader, name="Art Club", category="creative")
    first_app = apply(client, club, student).json()
    client.post(f"/api/applications/{first_app['id']}/approve", headers=leader)
    apply(client, second, student)

    mine = client.get("/api/me/memberships", headers=student).json()
    statuses = {m["club"]["name"]: m["status"] for m in mine}
    assert statuses == {"Chess Club": "approved", "Art Club": "pending"}


def test_deleting_club_removes_its_memberships(client, club, leader, student, db):
    apply(client, club, student)
    client.delete(f"/api/clubs/{club['id']}", headers=leader)
    assert (
        db.scalar(select(Membership).where(Membership.status == MembershipStatus.PENDING)) is None
    )
