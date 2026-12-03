import asyncio

import httpx

from app.main import app


CREDENTIALS = {"username": "test-user", "password": "test-password"}


def client() -> httpx.AsyncClient:
    transport = httpx.ASGITransport(app=app)
    return httpx.AsyncClient(transport=transport, base_url="https://testserver")


def test_health_is_public() -> None:
    async def flow() -> None:
        async with client() as http:
            response = await http.get("/api/health")
            assert response.status_code == 200

    asyncio.run(flow())


def test_protected_api_requires_authentication() -> None:
    async def flow() -> None:
        async with client() as http:
            for path in ("/api/companies", "/api/vacancies", "/docs", "/openapi.json"):
                response = await http.get(path)
                assert response.status_code == 401, path

    asyncio.run(flow())


def test_login_rejects_wrong_password() -> None:
    async def flow() -> None:
        async with client() as http:
            response = await http.post("/api/auth/login", json={"username": "test-user", "password": "wrong-password"})
            assert response.status_code == 401
            assert "set-cookie" not in response.headers

    asyncio.run(flow())


def test_login_grants_access_and_logout_clears_cookie() -> None:
    async def flow() -> None:
        async with client() as http:
            login = await http.post("/api/auth/login", json=CREDENTIALS)
            assert login.status_code == 200
            assert http.cookies.get("career_assistant_session")

            assert (await http.get("/api/auth/me")).status_code == 200
            assert (await http.get("/api/companies")).status_code == 200

            logout = await http.post("/api/auth/logout")
            assert logout.status_code == 200
            assert (await http.get("/api/auth/me")).status_code == 401
            assert (await http.get("/api/companies")).status_code == 401

    asyncio.run(flow())
