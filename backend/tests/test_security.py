from __future__ import annotations

from tests.conftest import csrf_headers, login_user, register_citizen


def test_upload_fake_executable_disguised_as_jpg_rejected(client):
    register_citizen(client, "sec1@example.com", "Security Tester")

    # Windows PE executable header ("MZ...") or ELF header ("\x7fELF") disguised as .jpg
    fake_exe = b"MZ\x90\x00\x03\x00\x00\x00\x04\x00\x00\x00\xff\xff"

    res = client.post(
        "/api/v1/complaints/",
        data={
            "title": "Street light broken",
            "description": "Street light not working on main road.",
        },
        files={"file": ("payload.jpg", fake_exe, "image/jpeg")},
        headers=csrf_headers(client),
    )
    assert res.status_code == 400
    assert "signature" in res.json()["detail"].lower()


def test_upload_valid_jpeg_accepted_and_authorized_download(client):
    register_citizen(client, "sec2@example.com", "Image Tester")
    valid_jpeg = b"\xff\xd8\xff\xe0\x00\x10JFIF" + b"\x00" * 24

    res = client.post(
        "/api/v1/complaints/",
        data={
            "title": "Broken streetlight",
            "description": "Street light not working near park entrance.",
        },
        files={"file": ("photo.jpg", valid_jpeg, "image/jpeg")},
        headers=csrf_headers(client),
    )
    assert res.status_code == 201, res.text
    data = res.json()
    assert len(data["attachments"]) == 1
    att_id = data["attachments"][0]["id"]

    dl = client.get(f"/api/v1/complaints/{data['id']}/attachments/{att_id}")
    assert dl.status_code == 200
    assert dl.content == valid_jpeg
    assert dl.headers.get("x-content-type-options") == "nosniff"


def test_officer_cannot_see_other_department_complaint(client):
    # Citizen creates a complaint
    register_citizen(client, "sec3@example.com", "Dept Isolation")
    c_res = client.post(
        "/api/v1/complaints/",
        data={
            "title": "Broken water pipe",
            "description": "Water pipeline burst on main road.",
        },
        headers=csrf_headers(client),
    )
    complaint_id = c_res.json()["id"]

    # Admin assigns it strictly to Water Supply department
    login_user(client, "admin@jansetu.ai", "Admin@123456")
    depts = client.get("/api/v1/admin/departments").json()
    water_dept = next(d for d in depts if d["name"] == "Water Supply")

    client.post(
        f"/api/v1/complaints/{complaint_id}/assign",
        json={"department_id": water_dept["id"]},
        headers=csrf_headers(client),
    )

    # Roads officer tries to access Water Supply complaint -> 403
    login_user(client, "officer@jansetu.ai", "Officer@123456")
    denied = client.get(f"/api/v1/complaints/{complaint_id}")
    assert denied.status_code == 403

    # Water officer CAN access Water Supply complaint -> 200
    login_user(client, "water_officer@jansetu.ai", "Officer@123456")
    allowed = client.get(f"/api/v1/complaints/{complaint_id}")
    assert allowed.status_code == 200


def test_csrf_required_for_state_changing_authenticated_requests(client):
    register_citizen(client, "csrf@example.com", "CSRF Tester")
    res = client.post(
        "/api/v1/complaints/",
        data={
            "title": "Blocked drain",
            "description": "Drain clogged with waste in sector 4.",
        },
        # Intentionally omit X-CSRF-Token header
    )
    assert res.status_code == 403
    assert "csrf" in res.json()["detail"].lower()


def test_citizen_cannot_access_admin_endpoints(client):
    register_citizen(client, "nonadmin@example.com", "Regular Citizen")
    assert client.get("/api/v1/admin/metrics").status_code == 403
    assert client.get("/api/v1/admin/audit-logs").status_code == 403


def test_vercel_entrypoint_and_config_normalization(monkeypatch):
    import sys
    from pathlib import Path

    repo_root = Path(__file__).resolve().parents[2]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    from api.index import app as vercel_app
    from app.core.config import Settings

    assert vercel_app is not None

    monkeypatch.setenv("VERCEL", "1")
    s = Settings(DATABASE_URL="sqlite:///./jansetu.db", UPLOAD_DIR="private_uploads")
    assert s.is_vercel is True
    assert s.effective_database_url == "sqlite:////tmp/jansetu.db"
    assert s.effective_upload_dir.as_posix() == "/tmp/private_uploads"

    pg = Settings(DATABASE_URL="postgres://user:pass@ep-demo.neon.tech/neondb")
    assert pg.effective_database_url == "postgresql+psycopg://user:pass@ep-demo.neon.tech/neondb"
