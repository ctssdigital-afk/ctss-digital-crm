import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        connection.execute("PRAGMA foreign_keys=ON")

    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)
    app.state.testing_session_local = TestingSessionLocal

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    del app.state.testing_session_local
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def authenticated_client(client, monkeypatch):
    from app.auth import SESSION_COOKIE_NAME, create_session_token
    from app.config import get_settings
    from app.models import AdminUser

    settings = get_settings()
    monkeypatch.setattr(settings, "session_jwt_secret", "test-session-signing-secret-with-32-bytes")
    email = "owner@example.com"
    with app.state.testing_session_local() as db:
        db.add(AdminUser(email=email, is_active=True))
        db.commit()
    client.cookies.set(SESSION_COOKIE_NAME, create_session_token(email))
    client.headers.update({"Origin": "http://localhost:5174"})
    return client
