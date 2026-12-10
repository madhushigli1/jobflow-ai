from httpx import AsyncClient

from tests.conftest import signup


async def test_signup_sets_session_cookie(client: AsyncClient) -> None:
    user = await signup(client)
    assert user["email"] == "madhu@example.com"
    assert "password" not in str(user).lower()

    me = await client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["name"] == "Madhu"


async def test_duplicate_email_is_rejected(client: AsyncClient) -> None:
    await signup(client)
    response = await client.post(
        "/api/auth/signup",
        json={"email": "MADHU@example.com", "password": "another-pass", "name": "Again"},
    )
    assert response.status_code == 409


async def test_login_and_logout(client: AsyncClient) -> None:
    await signup(client)
    await client.post("/api/auth/logout")
    assert (await client.get("/api/auth/me")).status_code == 401

    wrong = await client.post(
        "/api/auth/login", json={"email": "madhu@example.com", "password": "nope-nope"}
    )
    assert wrong.status_code == 401

    ok = await client.post(
        "/api/auth/login", json={"email": "madhu@example.com", "password": "correct-horse-1"}
    )
    assert ok.status_code == 200
    assert (await client.get("/api/auth/me")).status_code == 200


async def test_tampered_cookie_is_rejected(client: AsyncClient) -> None:
    client.cookies.set("jobflow_session", "not-a-jwt")
    assert (await client.get("/api/auth/me")).status_code == 401


async def test_weak_password_is_rejected(client: AsyncClient) -> None:
    response = await client.post(
        "/api/auth/signup", json={"email": "a@example.com", "password": "short", "name": "A"}
    )
    assert response.status_code == 422


async def test_demo_account_is_seeded(demo_client: AsyncClient) -> None:
    me = (await demo_client.get("/api/auth/me")).json()
    assert me["isDemo"] is True
    assert me["skills"]
    applications = (await demo_client.get("/api/applications")).json()
    assert applications["meta"]["total"] == 10


async def test_login_is_rate_limited(client: AsyncClient) -> None:
    payload = {"email": "nobody@example.com", "password": "whatever-1"}
    statuses = [(await client.post("/api/auth/login", json=payload)).status_code for _ in range(11)]
    assert statuses[:10] == [401] * 10
    assert statuses[10] == 429
