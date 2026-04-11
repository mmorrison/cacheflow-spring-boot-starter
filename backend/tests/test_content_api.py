# ABOUTME: Basic test for content submission API

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import pytest_asyncio

from main import app
from app.core.database import get_db, Base
from app.models.database import ContentSubmission, UserReputation

# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# Override database dependency for testing
def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest_asyncio.fixture(scope="function")
async def test_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client(test_db):
    return TestClient(app)


@pytest.fixture
def sample_auth_headers():
    # Mock JWT token for testing
    return {"Authorization": "Bearer mock-token-for-testing"}


def test_health_endpoint(client):
    """Test that the health endpoint works"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_root_endpoint(client):
    """Test that the root endpoint works"""
    response = client.get("/")
    assert response.status_code == 200
    assert "RiftBound Content API" in response.json()["message"]


def test_submit_content_without_auth(client, test_db):
    """Test that content submission fails without authentication"""
    payload = {
        "url": "https://example.com/article",
        "title": "Test Article",
        "description": "A test article for testing",
        "content_type": "article",
        "tags": ["test", "example"],
    }
    response = client.post("/api/v1/content/submit", json=payload)
    assert response.status_code == 401  # Should be unauthorized without auth


def test_submit_content_with_invalid_url(client, test_db, sample_auth_headers):
    """Test that content submission fails with invalid URL"""
    payload = {
        "url": "not-a-valid-url",
        "title": "Test Article",
        "description": "A test article for testing",
        "content_type": "article",
        "tags": ["test", "example"],
    }
    response = client.post(
        "/api/v1/content/submit", json=payload, headers=sample_auth_headers
    )
    assert response.status_code == 422  # Should be validation error


def test_submit_content_with_disallowed_domain(client, test_db, sample_auth_headers):
    """Test that content submission fails with disallowed domain"""
    payload = {
        "url": "https://disallowed-domain.com/article",
        "title": "Test Article",
        "description": "A test article for testing",
        "content_type": "article",
        "tags": ["test", "example"],
    }
    response = client.post(
        "/api/v1/content/submit", json=payload, headers=sample_auth_headers
    )
    assert response.status_code == 400  # Should be bad request due to disallowed domain


# Note: Full integration tests will require:
# 1. A running Kratos instance for authentication
# 2. Proper database setup with PostgreSQL
# 3. Mocking external HTTP calls for URL validation

if __name__ == "__main__":
    pytest.main([__file__])
