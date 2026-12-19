from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import SearchUsage
from app.repositories.search_usage_repository import (
    search_usage_repository
)


class SearchUsageService:

    def _get_month_start(self) -> datetime:
        now = datetime.now(timezone.utc)

        return now.replace(
            day=1,
            hour=0,
            minute=0,
            second=0,
            microsecond=0
        )

    def record_usage(
        self,
        db: Session,
        user_id: UUID,
        search_data: dict
    ):

        usage_data = search_data.get("usage") or {}
        credits_used = usage_data.get("credits")

        if credits_used is None:
            return None

        credits_used = int(credits_used)

        if credits_used <= 0:
            return None

        usage = SearchUsage(
            user_id=user_id,
            provider="tavily",
            credits_used=credits_used,
            request_id=search_data.get("request_id")
        )

        try:
            search_usage_repository.create(db, usage)
            db.commit()
            db.refresh(usage)

            return usage

        except Exception:
            db.rollback()
            raise

    def get_monthly_credits(self, db: Session) -> int:

        month_start = self._get_month_start()

        return search_usage_repository.get_monthly_credits(
            db=db,
            month_start=month_start
        )

    def get_monthly_credits_by_user(
        self,
        db: Session,
        user_id: UUID
    ) -> int:

        month_start = self._get_month_start()

        return search_usage_repository.get_monthly_credits_by_user(
            db=db,
            user_id=user_id,
            month_start=month_start
        )

    def is_monthly_limit_exceeded(self, db: Session) -> bool:

        monthly_credits = self.get_monthly_credits(db)

        return (
            monthly_credits
            >= settings.TAVILY_MONTHLY_CREDIT_LIMIT
        )


search_usage_service = SearchUsageService()