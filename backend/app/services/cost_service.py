from decimal import Decimal
from app.core.config import settings
from datetime import datetime, timezone
from uuid import UUID
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.models.token_usage import TokenUsage

class CostService:

    def calculate_estimated_cost(
        self,
        prompt_tokens: int,
        completion_tokens: int
    ) -> Decimal:

        # Free-tier API usage has no API charge
        if settings.GEMINI_BILLING_TIER.lower() == "free":
            return Decimal("0")

        # Prevent misleading zero-cost calculations
        if (
            settings.GEMINI_INPUT_PRICE_PER_MILLION <= 0
            and settings.GEMINI_OUTPUT_PRICE_PER_MILLION <= 0
        ):
            raise ValueError(
                "Paid-tier API pricing has not been configured."
            )

        input_price = Decimal(
            str(settings.GEMINI_INPUT_PRICE_PER_MILLION)
        )

        output_price = Decimal(
            str(settings.GEMINI_OUTPUT_PRICE_PER_MILLION)
        )

        million = Decimal("1000000")

        total_cost = (
            Decimal(prompt_tokens) * input_price
            + Decimal(completion_tokens) * output_price
        ) / million

        return total_cost.quantize(Decimal("0.00000001"))


    def get_monthly_spend(
        self,
        db: Session,
        user_id: UUID
    ) -> Decimal:

        now = datetime.now(timezone.utc)

        month_start = now.replace(
            day=1,
            hour=0,
            minute=0,
            second=0,
            microsecond=0
        )

        statement = (
            select(func.coalesce(func.sum(TokenUsage.estimated_cost), 0))
            .where(
                TokenUsage.user_id == user_id,
                TokenUsage.created_at >= month_start
            )
        )

        result = db.scalar(statement)

        return Decimal(str(result))

    def is_monthly_limit_exceeded(
        self,
        db: Session,
        user_id: UUID
    ) -> bool:

        monthly_spend = self.get_monthly_spend(
            db=db,
            user_id=user_id
        )

        spending_limit = Decimal(
            str(settings.MAX_MONTHLY_SPEND_USD)
        )

        return monthly_spend >= spending_limit
    
    def would_exceed_monthly_limit(
        self,
        db: Session,
        user_id: UUID,
        estimated_request_cost: Decimal
    ) -> bool:

        monthly_spend = self.get_monthly_spend(
            db=db,
            user_id=user_id
        )

        spending_limit = Decimal(
            str(settings.MAX_MONTHLY_SPEND_USD)
        )

        projected_spend = monthly_spend + estimated_request_cost

        return projected_spend > spending_limit

cost_service = CostService()