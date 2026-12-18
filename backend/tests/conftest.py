import pytest

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from fastapi.testclient import TestClient

from app.core.config import settings
from app.database.connection import Base, get_db
from app.main import app

from app import models as app_models

@pytest.fixture(scope="session")
def test_engine():

    database_url = make_url(settings.DATABASE_URL)

    test_url = database_url.set(
        database="intelli_chat_test"
    )

    if test_url.database != "intelli_chat_test":
        raise RuntimeError("Incorrect test database!")

    engine = create_engine(test_url)

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    yield engine

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def db_session(test_engine):

    connection = test_engine.connect()
    transaction = connection.begin()

    TestingSessionLocal = sessionmaker(
        bind=connection,
        autoflush=False,
        autocommit=False,
        join_transaction_mode="create_savepoint"
    )

    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(db_session):

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()