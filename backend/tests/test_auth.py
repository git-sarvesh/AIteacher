"""Authentication tests for AI Teacher Backend."""

import pytest
from fastapi.testclient import TestClient

from backend.app import app
from backend.utils.security import get_password_hash, verify_password, create_access_token, decode_token


class TestPasswordHashing:
    """Test password hashing and verification."""

    def test_password_hash_and_verify(self):
        """Password should hash and verify correctly."""
        password = "test_password_123"
        hashed = get_password_hash(password)
        assert hashed != password
        assert verify_password(password, hashed)
        assert not verify_password("wrong_password", hashed)

    def test_different_passwords_different_hashes(self):
        """Same password should produce different hashes (bcrypt salt)."""
        password = "same_password"
        hash1 = get_password_hash(password)
        hash2 = get_password_hash(password)
        assert hash1 != hash2
        assert verify_password(password, hash1)
        assert verify_password(password, hash2)


class TestJWTToken:
    """Test JWT token creation and decoding."""

    def test_create_and_decode_token(self):
        """Token should encode and decode correctly."""
        token = create_access_token(data={"sub": "test@example.com", "user_id": 1})
        payload = decode_token(token)
        assert payload is not None
        assert payload["sub"] == "test@example.com"
        assert payload["user_id"] == 1

    def test_decode_invalid_token(self):
        """Invalid token should return None."""
        payload = decode_token("invalid.token.string")
        assert payload is None


class TestAuthEndpoints:
    """Test authentication API endpoints."""

    def setup_method(self):
        self.client = TestClient(app)

    def test_register_endpoint_exists(self):
        """Register endpoint should be accessible."""
        response = self.client.post("/api/v1/auth/register", json={})
        assert response.status_code in (422, 400)  # Validation error expected

    def test_login_endpoint_exists(self):
        """Login endpoint should be accessible."""
        response = self.client.post("/api/v1/auth/login", json={})
        assert response.status_code in (422, 400)  # Validation error expected

    def test_me_endpoint_requires_auth(self):
        """Me endpoint should require authentication."""
        response = self.client.get("/api/v1/auth/me")
        assert response.status_code == 403  # Not authenticated