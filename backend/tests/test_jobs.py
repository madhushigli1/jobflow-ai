from httpx import AsyncClient


async def test_jobs_require_sign_in(client: AsyncClient) -> None:
    assert (await client.get("/api/jobs")).status_code == 401


async def test_list_sorted_by_match(demo_client: AsyncClient) -> None:
    body = (await demo_client.get("/api/jobs")).json()
    assert body["meta"]["total"] == 12
    scores = [job["matchScore"] for job in body["data"]]
    assert scores == sorted(scores, reverse=True)
    assert all(0 <= score <= 100 for score in scores)


async def test_filters_and_search(demo_client: AsyncClient) -> None:
    remote = (await demo_client.get("/api/jobs", params={"workMode": "Remote"})).json()
    assert remote["data"]
    assert {job["workMode"] for job in remote["data"]} == {"Remote"}

    search = (await demo_client.get("/api/jobs", params={"search": "stripe"})).json()
    assert [job["company"]["name"] for job in search["data"]] == ["Stripe"]

    rich = (await demo_client.get("/api/jobs", params={"minSalary": 230000})).json()
    assert all(job["salaryMax"] >= 230000 for job in rich["data"])


async def test_search_treats_wildcards_literally(demo_client: AsyncClient) -> None:
    body = (await demo_client.get("/api/jobs", params={"search": "%"})).json()
    assert body["meta"]["total"] == 0


async def test_salary_sort_and_pagination(demo_client: AsyncClient) -> None:
    page = (
        await demo_client.get("/api/jobs", params={"sort": "salary", "pageSize": 5, "page": 2})
    ).json()
    assert page["meta"] == {"total": 12, "page": 2, "pageSize": 5}
    salaries = [job["salaryMax"] for job in page["data"]]
    assert salaries == sorted(salaries, reverse=True)


async def test_invalid_filter_is_rejected(demo_client: AsyncClient) -> None:
    assert (await demo_client.get("/api/jobs", params={"workMode": "Moon"})).status_code == 422


async def test_job_detail_includes_application(demo_client: AsyncClient) -> None:
    tracked = (await demo_client.get("/api/jobs/fe-vercel-001")).json()
    assert tracked["application"]["stage"] == "interview"

    missing = await demo_client.get("/api/jobs/does-not-exist")
    assert missing.status_code == 404


async def test_related_jobs_share_level(demo_client: AsyncClient) -> None:
    job = (await demo_client.get("/api/jobs/fe-vercel-001")).json()
    related = (await demo_client.get("/api/jobs/fe-vercel-001/related")).json()
    assert len(related) <= 3
    assert all(item["level"] == job["level"] and item["id"] != job["id"] for item in related)
