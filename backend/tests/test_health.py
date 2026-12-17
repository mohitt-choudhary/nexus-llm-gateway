from unittest.mock import AsyncMock, patch


async def test_health_endpoint(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert "X-Request-ID" in response.headers


async def test_info_endpoint(client):
    response = await client.get("/api/v1/info")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "NEXUS"
    assert data["version"] == "0.1.0"
    assert data["environment"] == "development"


async def test_ready_endpoint_not_configured(client):
    with patch(
        "app.services.health_service.check_db_connection",
        new=AsyncMock(return_value=(False, "not_configured")),
    ):
        response = await client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "database": "not_configured",
        "redis": "not_configured",
    }


async def test_ready_endpoint_connected(client):
    with patch(
        "app.services.health_service.check_db_connection",
        new=AsyncMock(return_value=(True, "connected")),
    ):
        response = await client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "database": "connected",
        "redis": "not_configured",
    }


async def test_ready_endpoint_unreachable(client):
    with patch(
        "app.services.health_service.check_db_connection",
        new=AsyncMock(return_value=(False, "unreachable")),
    ):
        response = await client.get("/ready")
    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "database": "unreachable",
        "redis": "not_configured",
    }
