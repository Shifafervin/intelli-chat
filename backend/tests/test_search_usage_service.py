import pytest

from unittest.mock import Mock
from uuid import uuid4

from app.core.config import settings
from app.services.search_usage_service import search_usage_service
from app.repositories.search_usage_repository import (
    search_usage_repository
)


def test_record_usage_successfully():
    db = Mock()
    user_id = uuid4()

    search_data = {
        "usage": {"credits": 1},
        "request_id": "test-request-123"
    }

    usage = search_usage_service.record_usage(
        db=db,
        user_id=user_id,
        search_data=search_data
    )

    assert usage is not None
    assert usage.user_id == user_id
    assert usage.provider == "tavily"
    assert usage.credits_used == 1
    assert usage.request_id == "test-request-123"

    db.add.assert_called_once_with(usage)
    db.flush.assert_called_once()
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(usage)


def test_record_usage_without_credit_data():
    db = Mock()

    result = search_usage_service.record_usage(
        db=db,
        user_id=uuid4(),
        search_data={"usage": None}
    )

    assert result is None
    db.commit.assert_not_called()


def test_record_usage_rolls_back_on_error(monkeypatch):
    db = Mock()

    def raise_error(db, usage):
        raise Exception("Database error")

    monkeypatch.setattr(
        search_usage_repository,
        "create",
        raise_error
    )

    with pytest.raises(Exception, match="Database error"):
        search_usage_service.record_usage(
            db=db,
            user_id=uuid4(),
            search_data={"usage": {"credits": 1}}
        )

    db.rollback.assert_called_once()


def test_get_monthly_credits():
    db = Mock()
    db.scalar.return_value = 25

    credits = search_usage_service.get_monthly_credits(db)

    assert credits == 25
    db.scalar.assert_called_once()


def test_get_monthly_credits_by_user():
    db = Mock()
    db.scalar.return_value = 5

    user_id = uuid4()

    credits = search_usage_service.get_monthly_credits_by_user(
        db=db,
        user_id=user_id
    )

    assert credits == 5
    db.scalar.assert_called_once()


def test_monthly_limit_exceeded(monkeypatch):
    monkeypatch.setattr(
        settings,
        "TAVILY_MONTHLY_CREDIT_LIMIT",
        1400
    )

    monkeypatch.setattr(
        search_usage_service,
        "get_monthly_credits",
        lambda db: 1400
    )

    assert search_usage_service.is_monthly_limit_exceeded(
        db=Mock()
    ) is True


def test_monthly_limit_not_exceeded(monkeypatch):
    monkeypatch.setattr(
        settings,
        "TAVILY_MONTHLY_CREDIT_LIMIT",
        1400
    )

    monkeypatch.setattr(
        search_usage_service,
        "get_monthly_credits",
        lambda db: 100
    )

    assert search_usage_service.is_monthly_limit_exceeded(
        db=Mock()
    ) is False