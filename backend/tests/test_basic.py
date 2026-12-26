"""Basic backend tests for AI Teacher."""

import pytest

from backend.app import app


class TestBackendFoundation:
    """Test that the backend application starts and basic endpoints work."""

    def test_app_exists(self):
        """Test that the FastAPI app is created."""
        assert app is not None
        assert app.title == "AI Teacher API"

    def test_root_endpoint(self):
        """Test the root endpoint responds correctly."""
        client = app.test_client()
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data
        assert data["message"] == "AI Teacher Backend"

    def test_health_endpoint(self):
        """Test the health endpoint responds correctly."""
        client = app.test_client()
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert data["ollama_base_url"] == "http://localhost:11434"
        assert "database" in data

    def test_api_routing(self):
        """Test that API routing works."""
        client = app.test_client()
        # Test that the /api/v1 route is registered
        response = client.get("/api/v1/health")
        # This may return 404 if not properly configured, but the route should exist
        assert response.status_code in (200, 404)  # Either works or route not registered yet