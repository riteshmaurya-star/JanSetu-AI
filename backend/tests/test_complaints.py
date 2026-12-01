from __future__ import annotations

from tests.conftest import csrf_headers, login_user, register_citizen


def test_create_complaint_with_ai_and_hazard(client):
    register_citizen(client, "c1@example.com", "Citizen One")

    res = client.post(
        "/api/v1/complaints/",
        data={
            "title": "Exposed live wire near school",
            "description": "There is an exposed live wire hanging over the school gate.",
            "location_text": "Sector 10",
        },
        headers=csrf_headers(client),
    )
    assert res.status_code == 201, res.text
    data = res.json()
    assert data["reference_id"].startswith("JS-")
    assert data["status"] == "submitted"
    assert data["priority"] == "critical"
    assert data["ai_assessment"] is not None
    assert data["ai_assessment"]["suggested_priority"] == "critical"
    assert data["ai_assessment"]["manual_review_required"] is True


def test_low_confidence_ai_triggers_manual_review(client):
    register_citizen(client, "c_low@example.com", "Citizen LowConf")

    res = client.post(
        "/api/v1/complaints/",
        data={
            "title": "General inquiry",
            "description": "Need assistance regarding something unspecified here today.",
        },
        headers=csrf_headers(client),
    )
    assert res.status_code == 201, res.text
    ai = res.json()["ai_assessment"]
    assert ai is not None
    assert ai["confidence"] < 0.60
    assert ai["manual_review_required"] is True


def test_citizen_idor_prevention_on_complaint_and_attachment(client):
    # Citizen A registers and creates a complaint with a valid PNG image
    register_citizen(client, "citizena@example.com", "Citizen A")
    valid_png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32

    create_res = client.post(
        "/api/v1/complaints/",
        data={
            "title": "Water leak on street",
            "description": "Main water supply pipeline leaking near block A.",
        },
        files={"file": ("evidence.png", valid_png, "image/png")},
        headers=csrf_headers(client),
    )
    assert create_res.status_code == 201, create_res.text
    complaint = create_res.json()
    complaint_id = complaint["id"]
    attachment_id = complaint["attachments"][0]["id"]

    # Citizen B registers (switches session cookie)
    register_citizen(client, "citizenb@example.com", "Citizen B")

    # Citizen B tries to read Citizen A's complaint -> 403
    res_detail = client.get(f"/api/v1/complaints/{complaint_id}")
    assert res_detail.status_code in (403, 404)

    # Citizen B tries to download Citizen A's attachment -> 403
    res_att = client.get(f"/api/v1/complaints/{complaint_id}/attachments/{attachment_id}")
    assert res_att.status_code in (403, 404)

    # Citizen B list should not contain Citizen A's complaint
    res_list = client.get("/api/v1/complaints/")
    assert res_list.status_code == 200
    assert all(c["id"] != complaint_id for c in res_list.json())


def test_invalid_status_transitions_rejected_and_valid_workflow(client):
    register_citizen(client, "cit@example.com", "Citizen Flow")
    create_res = client.post(
        "/api/v1/complaints/",
        data={
            "title": "Pothole on Main Road",
            "description": "Large pothole on MG Road near bus stop causing accidents.",
        },
        headers=csrf_headers(client),
    )
    complaint_id = create_res.json()["id"]

    # Login as admin to assign
    login_user(client, "admin@jansetu.ai", "Admin@123456")
    depts = client.get("/api/v1/admin/departments").json()
    roads_dept = next(d for d in depts if d["name"] == "Roads & Transport")

    # Non-admin cannot assign (check citizen rejected earlier or test later)
    assign_res = client.post(
        f"/api/v1/complaints/{complaint_id}/assign",
        json={"department_id": roads_dept["id"]},
        headers=csrf_headers(client),
    )
    assert assign_res.status_code == 200
    assert assign_res.json()["status"] == "assigned"

    # Login as officer in Roads & Transport
    login_user(client, "officer@jansetu.ai", "Officer@123456")

    # Invalid jump: assigned -> resolved directly must fail!
    bad_jump = client.patch(
        f"/api/v1/complaints/{complaint_id}/status",
        json={"status": "resolved", "note": "Skipping steps"},
        headers=csrf_headers(client),
    )
    assert bad_jump.status_code == 400

    # Valid transitions: assigned -> under_review -> in_progress -> resolved
    r1 = client.patch(
        f"/api/v1/complaints/{complaint_id}/status",
        json={"status": "under_review", "note": "Reviewing report"},
        headers=csrf_headers(client),
    )
    assert r1.status_code == 200
    assert r1.json()["status"] == "under_review"

    r2 = client.patch(
        f"/api/v1/complaints/{complaint_id}/status",
        json={"status": "in_progress", "note": "Crew dispatched"},
        headers=csrf_headers(client),
    )
    assert r2.status_code == 200

    r3 = client.patch(
        f"/api/v1/complaints/{complaint_id}/status",
        json={"status": "resolved", "note": "Pothole repaired"},
        headers=csrf_headers(client),
    )
    assert r3.status_code == 200
    assert r3.json()["status"] == "resolved"
