def test_create_club_success(client, leader):
    response = client.post(
        "/api/clubs",
        json={
            "name": "  Robotics Club ",
            "description": "Build robots and compete in contests.",
            "category": "special_interest",
        },
        headers=leader,
    )
    assert response.status_code == 201
    club = response.json()
    assert club["name"] == "Robotics Club"  # trimmed
    assert club["leader"]["full_name"] == "Leader"
    assert club["member_count"] == 1  # the leader
    assert club["is_recruiting"] is True

    listed = client.get("/api/clubs").json()
    assert listed["total"] == 1
    assert listed["items"][0]["id"] == club["id"]


def test_create_club_invalid_input_rejected(client, leader):
    response = client.post(
        "/api/clubs",
        json={"name": "AB", "description": "short", "category": "not-a-category"},
        headers=leader,
    )
    assert response.status_code == 422
    fields = {e["field"] for e in response.json()["errors"]}
    assert {"name", "description", "category"} <= fields


def test_club_name_unique_case_insensitive(client, leader, make_club):
    make_club(leader, name="Chess Club")
    response = client.post(
        "/api/clubs",
        json={
            "name": "chess club",
            "description": "Another chess club here.",
            "category": "creative",
        },
        headers=leader,
    )
    assert response.status_code == 409


def test_other_user_cannot_update_or_delete_club(client, club, student):
    update = client.patch(f"/api/clubs/{club['id']}", json={"name": "Hacked"}, headers=student)
    assert update.status_code == 403
    delete = client.delete(f"/api/clubs/{club['id']}", headers=student)
    assert delete.status_code == 403
    assert client.get(f"/api/clubs/{club['id']}").json()["name"] == "Chess Club"


def test_leader_updates_and_deletes_club(client, club, leader):
    response = client.patch(
        f"/api/clubs/{club['id']}",
        json={"description": "Updated description text.", "is_recruiting": False},
        headers=leader,
    )
    assert response.status_code == 200
    assert response.json()["is_recruiting"] is False
    assert response.json()["name"] == "Chess Club"  # untouched

    assert client.delete(f"/api/clubs/{club['id']}", headers=leader).status_code == 204
    assert client.get(f"/api/clubs/{club['id']}").status_code == 404


def test_update_with_null_or_empty_body_rejected(client, club, leader):
    assert client.patch(f"/api/clubs/{club['id']}", json={}, headers=leader).status_code == 422
    null_name = client.patch(f"/api/clubs/{club['id']}", json={"name": None}, headers=leader)
    assert null_name.status_code == 422


def test_admin_can_manage_any_club(client, club, user_factory, db):
    from sqlalchemy import update

    from app.models import User, UserRole

    admin_headers = user_factory("Admin")
    db.execute(update(User).where(User.email == "admin@example.com").values(role=UserRole.ADMIN))
    db.commit()
    response = client.patch(
        f"/api/clubs/{club['id']}", json={"category": "charity"}, headers=admin_headers
    )
    assert response.status_code == 200


def test_directory_search_and_filters(client, leader, make_club):
    make_club(leader, name="Chess Club", category="research")
    make_club(leader, name="Football Team", category="sports", description="Weekly 5v5 games.")
    make_club(
        leader,
        name="Drama Studio",
        category="creative",
        description="Theatre rehearsals and shows.",
        is_recruiting=False,
    )

    assert client.get("/api/clubs", params={"category": "sports"}).json()["total"] == 1
    assert client.get("/api/clubs", params={"search": "chess"}).json()["total"] == 1
    assert client.get("/api/clubs", params={"search": "5v5"}).json()["total"] == 1  # description
    assert client.get("/api/clubs", params={"search": "%"}).json()["total"] == 0  # escaped
    assert client.get("/api/clubs", params={"recruiting": "true"}).json()["total"] == 2

    page = client.get("/api/clubs", params={"size": 2, "page": 2}).json()
    assert page["pages"] == 2 and len(page["items"]) == 1


def test_club_detail_viewer_info(client, club, leader, student):
    anonymous = client.get(f"/api/clubs/{club['id']}").json()["viewer"]
    assert anonymous == {
        "authenticated": False,
        "is_leader": False,
        "can_manage": False,
        "membership": None,
    }
    as_leader = client.get(f"/api/clubs/{club['id']}", headers=leader).json()["viewer"]
    assert as_leader["is_leader"] and as_leader["can_manage"]

    client.post(f"/api/clubs/{club['id']}/applications", json={}, headers=student)
    as_student = client.get(f"/api/clubs/{club['id']}", headers=student).json()["viewer"]
    assert as_student["membership"]["status"] == "pending"
    assert not as_student["can_manage"]


def test_my_led_clubs_counts(client, club, leader, student, user_factory):
    client.post(f"/api/clubs/{club['id']}/applications", json={}, headers=student)
    client.post(f"/api/clubs/{club['id']}/applications", json={}, headers=user_factory("Bob"))
    mine = client.get("/api/me/clubs", headers=leader).json()
    assert len(mine) == 1
    assert mine[0]["pending_count"] == 2
    assert mine[0]["member_count"] == 1
    assert client.get("/api/me/clubs", headers=student).json() == []


def test_founded_year_saved_and_future_year_rejected(client, leader):
    ok = client.post(
        "/api/clubs",
        json={
            "name": "Qazaq Debate Club",
            "description": "Kazakh-language debate club.",
            "category": "debate",
            "founded_year": 2011,
        },
        headers=leader,
    )
    assert ok.status_code == 201
    assert ok.json()["founded_year"] == 2011
    future = client.post(
        "/api/clubs",
        json={
            "name": "Time Travellers",
            "description": "A club from the future.",
            "category": "other",
            "founded_year": 2999,
        },
        headers=leader,
    )
    assert future.status_code == 422
    assert future.json()["errors"][0]["field"] == "founded_year"
