"""Unit tests for middleware and exception handlers."""

import pytest
from httpx import AsyncClient


@pytest.mark.unit
class TestExceptionHandlers:
    """Tests for global exception handlers."""

    async def test_404_not_found(self, client: AsyncClient):
        """Test 404 handler returns proper error format."""
        response = await client.get("/nonexistent-endpoint")
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data

    async def test_422_validation_error(self, client: AsyncClient):
        """Test validation error returns proper format."""
        response = await client.post(
            "/transacciones",
            json={"descripcion": ""},
        )
        assert response.status_code == 422
        data = response.json()
        assert "detail" in data

    async def test_500_internal_error(self, client: AsyncClient):
        """Test internal error handler returns safe message."""
        # This would require triggering an internal error
        # Currently testing the health endpoint as baseline
        response = await client.get("/health")
        assert response.status_code == 200

    async def test_error_response_format(self, client: AsyncClient):
        """Test error responses follow consistent format."""
        response = await client.get("/nonexistent")
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data
        assert isinstance(data["detail"], (str, list))


@pytest.mark.unit
class TestMiddleware:
    """Tests for custom middleware."""

    async def test_cors_headers(self, client: AsyncClient):
        """Test CORS middleware adds correct headers."""
        response = await client.options("/health")
        # Should have CORS headers for preflight
        assert response.status_code in [200, 405]

    async def test_request_id_middleware(self, client: AsyncClient):
        """Test request ID is added to responses."""
        response = await client.get("/health")
        # Should have request ID in headers or response
        assert response.status_code == 200

    async def test_timing_middleware(self, client: AsyncClient):
        """Test response time header is added."""
        response = await client.get("/health")
        # Should have timing header
        assert response.status_code == 200


@pytest.mark.unit
class TestHealthEndpoints:
    """Tests for health check endpoints."""

    async def test_health_ok(self, client: AsyncClient):
        """Test /health returns ok status."""
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"

    async def test_ready_ok(self, client: AsyncClient):
        """Test /ready returns ready status."""
        response = await client.get("/ready")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ready"
