"""Database connectivity tests for AI Teacher Backend."""

import pytest
from sqlalchemy import create_engine, text
from backend.config import DATABASE_URL, POOL_SIZE, MAX_OVERFLOW, POOL_TIMEOUT, DB_ECHO


class TestDatabaseConfiguration:
    """Test that database configuration loads correctly."""
    
    def test_database_url_configured(self):
        """DATABASE_URL must be set."""
        assert DATABASE_URL is not None
        assert "postgresql://" in DATABASE_URL
    
    def test_pool_size_configured(self):
        """Pool size must be configured."""
        assert POOL_SIZE > 0
    
    def test_pool_timeout_configured(self):
        """Pool timeout must be configured."""
        assert POOL_TIMEOUT > 0


class TestDatabaseEngine:
    """Test SQLAlchemy engine creation and basic connectivity."""
    
    def test_engine_creation(self):
        """SQLAlchemy engine must create successfully from DATABASE_URL."""
        from sqlalchemy import create_engine
        engine = create_engine(DATABASE_URL)
        assert engine is not None
        assert engine.dialect.name == "postgresql"
    
    def test_engine_connection(self):
        """Must be able to obtain a connection from the engine."""
        from sqlalchemy import create_engine
        engine = create_engine(DATABASE_URL)
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1")).scalar()
            assert result == 1


class TestSessionLifecycle:
    """Test SQLAlchemy session creation and proper closure."""
    
    def test_session_create_close(self):
        """Session must create and close properly."""
        from backend.db import SessionLocal
        db = SessionLocal()
        assert db is not None
        db.close()
    
    def test_session_close_always_executes(self):
        """Session close must always execute even on exception."""
        from backend.db import SessionLocal, engine
        db = SessionLocal()
        try:
            # Use the session
            result = db.execute(text("SELECT 1")).scalar()
            assert result == 1
            # No explicit close - should be executed in finally block
        finally:
            db.close()


class TestPoolConfiguration:
    """Test connection pool configuration."""
    
    def test_pool_size_positive(self):
        """Pool size must be positive."""
        assert POOL_SIZE > 0
    
    def test_max_overflow_positive(self):
        """Max overflow must be positive."""
        assert MAX_OVERFLOW > 0
    
    def test_pool_timeout_positive(self):
        """Pool timeout must be positive."""
        assert POOL_TIMEOUT > 0