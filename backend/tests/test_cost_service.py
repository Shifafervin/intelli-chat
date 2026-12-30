from decimal import Decimal
import pytest

from app.core.config import settings
from app.services.cost_service import cost_service
from unittest.mock import Mock
from uuid import uuid4

def test_free_tier_cost_is_zero(monkeypatch):
    monkeypatch.setattr(
        settings,
        "GEMINI_BILLING_TIER",
        "free"
    )

    cost = cost_service.calculate_estimated_cost(
        prompt_tokens=10000,
        completion_tokens=2000
    )

    assert cost == Decimal("0")


def test_paid_tier_cost_calculation(monkeypatch):
    monkeypatch.setattr(
        settings,
        "GEMINI_BILLING_TIER",
        "paid"
    )

    monkeypatch.setattr(
        settings,
        "GEMINI_INPUT_PRICE_PER_MILLION",
        1.0
    )

    monkeypatch.setattr(
        settings,
        "GEMINI_OUTPUT_PRICE_PER_MILLION",
        2.0
    )

    cost = cost_service.calculate_estimated_cost(
        prompt_tokens=10000,
        completion_tokens=2000
    )

    assert cost == Decimal("0.01400000")


def test_paid_tier_without_pricing_raises_error(monkeypatch):
    monkeypatch.setattr(
        settings,
        "GEMINI_BILLING_TIER",
        "paid"
    )

    monkeypatch.setattr(
        settings,
        "GEMINI_INPUT_PRICE_PER_MILLION",
        0.0
    )

    monkeypatch.setattr(
        settings,
        "GEMINI_OUTPUT_PRICE_PER_MILLION",
        0.0
    )

    with pytest.raises(ValueError):
        cost_service.calculate_estimated_cost(
            prompt_tokens=1000,
            completion_tokens=500
        )

def test_get_monthly_spend():
    db = Mock()
    db.scalar.return_value = Decimal("3.50")

    user_id = uuid4()

    spend = cost_service.get_monthly_spend(
        db=db,
        user_id=user_id
    )

    assert spend == Decimal("3.50")
    db.scalar.assert_called_once()  


def test_monthly_limit_exceeded(monkeypatch):
    monkeypatch.setattr(
        settings,
        "MAX_MONTHLY_SPEND_USD",
        5.0
    )

    monkeypatch.setattr(
        cost_service,
        "get_monthly_spend",
        lambda db, user_id: Decimal("5.50")
    )

    assert cost_service.is_monthly_limit_exceeded(
        db=Mock(),
        user_id=uuid4()
    ) is True     

def test_monthly_limit_not_exceeded(monkeypatch):
    monkeypatch.setattr(
        settings,
        "MAX_MONTHLY_SPEND_USD",
        5.0
    )

    monkeypatch.setattr(
        cost_service,
        "get_monthly_spend",
        lambda db, user_id: Decimal("3.00")
    )

    assert cost_service.is_monthly_limit_exceeded(
        db=Mock(),
        user_id=uuid4()
    ) is False
    
def test_request_would_exceed_monthly_limit(monkeypatch):
    monkeypatch.setattr(
        settings,
        "MAX_MONTHLY_SPEND_USD",
        5.0
    )

    monkeypatch.setattr(
        cost_service,
        "get_monthly_spend",
        lambda db, user_id: Decimal("4.80")
    )

    result = cost_service.would_exceed_monthly_limit(
        db=Mock(),
        user_id=uuid4(),
        estimated_request_cost=Decimal("0.50")
    )

    assert result is True


def test_request_within_monthly_limit(monkeypatch):
    monkeypatch.setattr(
        settings,
        "MAX_MONTHLY_SPEND_USD",
        5.0
    )

    monkeypatch.setattr(
        cost_service,
        "get_monthly_spend",
        lambda db, user_id: Decimal("3.00")
    )

    result = cost_service.would_exceed_monthly_limit(
        db=Mock(),
        user_id=uuid4(),
        estimated_request_cost=Decimal("0.50")
    )

    assert result is False