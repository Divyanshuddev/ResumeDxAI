"""Authentication, authorization ownership, resume CRUD, undo/redo, and version restore tests."""

import pytest
from httpx import AsyncClient

from tests.conftest import register_and_login


@pytest.mark.asyncio
async def test_health_and_readiness(client: AsyncClient):
    h = await client.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    r = await client.get("/ready")
    assert r.status_code == 200
    assert r.json()["database"] == "connected"


@pytest.mark.asyncio
async def test_auth_flow_and_ownership_isolation(client: AsyncClient):
    user_a, token_a = await register_and_login(client, email="usera@example.com", full_name="User A")
    _, token_b = await register_and_login(client, email="userb@example.com", full_name="User B")

    # Wrong password rejected
    bad_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "usera@example.com", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    # Create resume as User A
    create_resp = await client.post(
        "/api/v1/resumes",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"title": "A Backend Resume", "template_id": "modern"},
    )
    assert create_resp.status_code == 201
    resume_id = create_resp.json()["id"]
    assert create_resp.json()["user_id"] == user_a["id"]

    # User B cannot read, edit, or delete User A's resume
    headers_b = {"Authorization": f"Bearer {token_b}"}
    assert (await client.get(f"/api/v1/resumes/{resume_id}", headers=headers_b)).status_code == 404
    assert (
        await client.patch(
            f"/api/v1/resumes/{resume_id}",
            headers=headers_b,
            json={"title": "Hijacked"},
        )
    ).status_code == 404
    assert (await client.delete(f"/api/v1/resumes/{resume_id}", headers=headers_b)).status_code == 404

    # Logout clears cookie cleanly
    logout_resp = await client.post("/api/v1/auth/logout")
    assert logout_resp.status_code == 200


@pytest.mark.asyncio
async def test_version_history_undo_redo_and_restore(client: AsyncClient):
    _, token = await register_and_login(client)
    headers = {"Authorization": f"Bearer {token}"}

    created = (
        await client.post("/api/v1/resumes", headers=headers, json={"title": "Versioned Resume"})
    ).json()
    resume_id = created["id"]
    assert created["current_version_number"] == 1

    # Update title & summary -> v2
    v2 = (
        await client.patch(
            f"/api/v1/resumes/{resume_id}",
            headers=headers,
            json={"section_patch": {"summary": "Senior Python engineer building FastAPI services."}},
        )
    ).json()
    assert v2["current_version_number"] == 2
    assert "Senior Python engineer" in v2["data"]["summary"]

    # Save manual checkpoint -> v3
    cp = await client.post(
        f"/api/v1/resumes/{resume_id}/checkpoints",
        headers=headers,
        json={"label": "Before design change", "change_summary": "Checkpoint before layout switch"},
    )
    assert cp.status_code == 201
    assert cp.json()["version_number"] == 3

    # Update layout -> v4
    v4 = (
        await client.patch(
            f"/api/v1/resumes/{resume_id}",
            headers=headers,
            json={"layout_patch": {"columns": 2, "primaryColor": "#EA580C"}},
        )
    ).json()
    assert v4["current_version_number"] == 4
    assert v4["data"]["layout"]["columns"] == 2

    # Undo -> back to v3
    undone = (await client.post(f"/api/v1/resumes/{resume_id}/undo", headers=headers)).json()
    assert undone["current_version_number"] == 3
    assert undone["data"]["layout"]["columns"] == 1

    # Redo -> forward to v4
    redone = (await client.post(f"/api/v1/resumes/{resume_id}/redo", headers=headers)).json()
    assert redone["current_version_number"] == 4
    assert redone["data"]["layout"]["columns"] == 2

    # Restore to v1 -> creates v5 matching v1 summary
    restored = (
        await client.post(f"/api/v1/resumes/{resume_id}/versions/1/restore", headers=headers)
    ).json()
    assert restored["current_version_number"] == 5
    assert restored["data"]["summary"] == ""

    versions = (await client.get(f"/api/v1/resumes/{resume_id}/versions", headers=headers)).json()
    assert len(versions) == 5
