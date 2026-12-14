import pytest
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from jarvis.api.main import app
from jarvis.db import get_session


@pytest.fixture(autouse=True)
def isolated_database():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(test_engine)

    def override_session():
        with Session(test_engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    try:
        yield test_engine
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()
