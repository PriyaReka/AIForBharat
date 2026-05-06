"""
End-to-end API tests: auth, tender workspace creation, and public list.
Requires seeded demo users (empty DB bootstrap) and default password ChangeMe!123
unless TENDERSHIELD_BOOTSTRAP_PASSWORD is set before first app import.
"""
import os

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("TENDERSHIELD_BOOTSTRAP_PASSWORD", "ChangeMe!123")

from app.main import app  # noqa: E402


@pytest.fixture
def client():
    return TestClient(app)


def test_root(client):
    r = client.get("/")
    assert r.status_code == 200


def test_public_lists_tenders(client):
    r = client.get("/api/v1/tenders")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_officer_login_and_create_tender(client):
    tok = client.post(
        "/api/v1/auth/token",
        data={"username": "officer", "password": "ChangeMe!123"},
    )
    if tok.status_code != 200:
        pytest.skip("Bootstrap users missing or password differs")
    token = tok.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    r = client.post(
        "/api/v1/tenders",
        json={"title": "E2E Test Tender", "reference_no": "E2E-001"},
        headers=headers,
    )
    assert r.status_code == 200
    body = r.json()
    assert body["title"] == "E2E Test Tender"
    assert "id" in body


def test_auth_me(client):
    tok = client.post(
        "/api/v1/auth/token",
        data={"username": "officer", "password": "ChangeMe!123"},
    )
    if tok.status_code != 200:
        pytest.skip("Bootstrap users missing or password differs")
    token = tok.json()["access_token"]
    r = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    assert r.json()["role"] == "officer"
