from httpx import AsyncClient

from tests.conftest import signup


async def test_create_is_idempotent(client: AsyncClient) -> None:
    await signup(client)
    first = await client.post("/api/applications", json={"jobId": "fe-stripe-003"})
    assert first.status_code == 201
    assert first.json()["stage"] == "applied"
    assert [event["label"] for event in first.json()["timeline"]] == ["Applied"]

    again = await client.post("/api/applications", json={"jobId": "fe-stripe-003"})
    assert again.status_code == 200
    assert again.json()["id"] == first.json()["id"]


async def test_create_for_unknown_job(client: AsyncClient) -> None:
    await signup(client)
    response = await client.post("/api/applications", json={"jobId": "nope"})
    assert response.status_code == 404


async def test_stage_change_bumps_version_and_logs_event(client: AsyncClient) -> None:
    await signup(client)
    created = (await client.post("/api/applications", json={"jobId": "fe-stripe-003"})).json()

    moved = await client.patch(
        f"/api/applications/{created['id']}", json={"version": 1, "stage": "interview"}
    )
    assert moved.status_code == 200
    body = moved.json()
    assert body["stage"] == "interview"
    assert body["version"] == 2
    assert [event["kind"] for event in body["timeline"]] == ["applied", "interview"]


async def test_stale_version_returns_409_with_current(client: AsyncClient) -> None:
    await signup(client)
    created = (await client.post("/api/applications", json={"jobId": "fe-stripe-003"})).json()
    url = f"/api/applications/{created['id']}"
    await client.patch(url, json={"version": 1, "notes": "first tab"})

    stale = await client.patch(url, json={"version": 1, "stage": "offer"})
    assert stale.status_code == 409
    current = stale.json()["current"]
    assert current["version"] == 2
    assert current["notes"] == "first tab"
    assert current["stage"] == "applied"


async def test_users_cannot_touch_each_others_applications(client: AsyncClient) -> None:
    await signup(client, "owner@example.com")
    created = (await client.post("/api/applications", json={"jobId": "fe-stripe-003"})).json()
    await client.post("/api/auth/logout")
    await signup(client, "intruder@example.com")

    url = f"/api/applications/{created['id']}"
    assert (await client.patch(url, json={"version": 1, "stage": "offer"})).status_code == 404
    assert (await client.delete(url)).status_code == 404


async def test_delete(client: AsyncClient) -> None:
    await signup(client)
    created = (await client.post("/api/applications", json={"jobId": "fe-stripe-003"})).json()
    assert (await client.delete(f"/api/applications/{created['id']}")).status_code == 204
    assert (await client.get("/api/applications")).json()["meta"]["total"] == 0


async def test_analytics_for_demo_user(demo_client: AsyncClient) -> None:
    body = (await demo_client.get("/api/analytics/summary")).json()
    assert body["totals"] == {"applications": 8, "interviews": 3, "offers": 1, "rejected": 2}
    assert body["interviewRate"] == 38
    assert len(body["weekly"]) == 8
    assert sum(point["applications"] for point in body["weekly"]) == 8
    assert sum(point["interviews"] for point in body["weekly"]) > 0
    assert [step["stage"] for step in body["funnel"]] == [
        "Applied",
        "Responded",
        "Interview",
        "Offer",
    ]
    assert sum(item["value"] for item in body["byWorkMode"]) == 8
    tracked = {
        app["job"]["id"] for app in (await demo_client.get("/api/applications")).json()["data"]
    }
    assert len(body["topMatches"]) == 2
    assert not tracked & {match["id"] for match in body["topMatches"]}


async def test_profile_update(client: AsyncClient) -> None:
    await signup(client)
    response = await client.patch(
        "/api/users/me", json={"skills": ["React", " React ", "FastAPI", ""], "title": "Engineer"}
    )
    assert response.status_code == 200
    assert response.json()["skills"] == ["React", "FastAPI"]
    assert response.json()["profileStrength"] > 20
