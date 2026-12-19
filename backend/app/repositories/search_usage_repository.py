from uuid import UUID

from datetime import datetime

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models import SearchUsage


class SearchUsageRepository:

    def create(self, db: Session, usage: SearchUsage):
        db.add(usage)
        db.flush()
        return usage

    def get_monthly_credits(
        self,
        db: Session,
        month_start: datetime
    ) -> int:

        total_credits = db.scalar(
            select(func.coalesce(func.sum(SearchUsage.credits_used), 0))
            .where(SearchUsage.created_at >= month_start)
        )

        return int(total_credits)

    def get_monthly_credits_by_user(
        self,
        db: Session,
        user_id: UUID,
        month_start: datetime
    ) -> int:

        total_credits = db.scalar(
            select(func.coalesce(func.sum(SearchUsage.credits_used), 0))
            .where(
                SearchUsage.user_id == user_id,
                SearchUsage.created_at >= month_start
            )
        )

        return int(total_credits)


search_usage_repository = SearchUsageRepository()