import pytest

from app import create_app, db
from config import TestConfig


@pytest.fixture
def client():
    app = create_app(TestConfig)
    with app.app_context():
        db.drop_all()
        db.create_all()
        yield app.test_client()
        db.session.remove()


def token(client):
    client.get("/login")
    with client.session_transaction() as s:
        return s["_csrf"]


def register(client, email="a@example.com", password="password123"):
    return client.post("/register", data={"email": email, "password": password, "_csrf": token(client)},
                       follow_redirects=True)


def add(client, **over):
    data = {"company": "Acme", "role": "Engineer", "status": "Applied", "_csrf": token(client)}
    data.update(over)
    return client.post("/applications/new", data=data, follow_redirects=True)


def test_requires_login(client):
    assert client.get("/").status_code == 302


def test_register_validation(client):
    r = register(client, password="short")
    assert b"at least 8 characters" in r.data
    r = register(client, email="not-an-email")
    assert b"valid email" in r.data


def test_register_login_logout(client):
    assert b"Add application" in register(client).data
    client.post("/logout", data={"_csrf": token(client)})
    bad = client.post("/login", data={"email": "a@example.com", "password": "wrong", "_csrf": token(client)})
    assert b"Invalid email or password" in bad.data
    ok = client.post("/login", data={"email": "a@example.com", "password": "password123",
                                     "_csrf": token(client)}, follow_redirects=True)
    assert b"Add application" in ok.data


def test_csrf_blocks_forged_post(client):
    register(client)
    r = client.post("/applications/new", data={"company": "X", "role": "Y"})
    assert r.status_code == 400


def test_create_edit_delete(client):
    register(client)
    assert b"Acme" in add(client).data
    assert b"Initech" in client.post("/applications/1/edit", data={
        "company": "Initech", "role": "Dev", "status": "Interview", "_csrf": token(client)},
        follow_redirects=True).data
    assert b"deleted" in client.post("/applications/1/delete", data={"_csrf": token(client)},
                                     follow_redirects=True).data


def test_validation_errors(client):
    register(client)
    assert b"Salary must be a whole number" in add(client, salary="abc").data
    assert b"Invalid status" in add(client, status="Hacked").data
    assert b"YYYY-MM-DD" in add(client, applied_on="31/12/2025").data


def test_user_isolation(client):
    register(client, "a@example.com")
    add(client, company="SecretCorp")
    client.post("/logout", data={"_csrf": token(client)})
    register(client, "b@example.com")
    assert b"SecretCorp" not in client.get("/").data
    assert client.get("/applications/1/edit").status_code == 404
    assert client.post("/applications/1/delete", data={"_csrf": token(client)}).status_code == 404


def test_stats_and_api(client):
    register(client)
    add(client, status="Applied")
    add(client, status="Interview")
    add(client, status="Offer")
    add(client, status="Wishlist")
    stats = client.get("/api/stats").get_json()
    assert stats["total"] == 4
    assert stats["by_status"]["Offer"] == 1
    assert stats["interview_rate"] == 66.7   # 2 of 3 submitted
    assert len(client.get("/api/applications?status=Offer").get_json()) == 1


def test_search_and_csv(client):
    register(client)
    add(client, company="Google")
    add(client, company="Amazon")
    page = client.get("/?q=goog").data
    assert b"Google" in page and b"Amazon" not in page
    csv_resp = client.get("/export.csv")
    assert csv_resp.mimetype == "text/csv" and b"Amazon" in csv_resp.data
