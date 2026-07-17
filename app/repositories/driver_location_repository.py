from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from app.models.driver_location_models import DriverLocation
from app.models.opportunity_models import Opportunity
from app.models.opportunity_event_models import OpportunityEvent
from app.models.status_models import Status


class DriverLocationRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_opportunity_id(self, opportunity_id: int) -> DriverLocation | None:
        result = await self.db.execute(
            select(DriverLocation).where(DriverLocation.opportunity_id == opportunity_id)
        )
        return result.scalar_one_or_none()

    async def upsert_location(
        self,
        *,
        opportunity_id: int,
        driver_id: int,
        latitude: float,
        longitude: float,
        accuracy: float | None,
    ) -> DriverLocation:
        record = await self.get_by_opportunity_id(opportunity_id)
        now = datetime.now(timezone.utc)
        if record:
            setattr(record, "driver_id", driver_id)
            setattr(record, "latitude", latitude)
            setattr(record, "longitude", longitude)
            setattr(record, "accuracy", accuracy)
            setattr(record, "active", True)
            setattr(record, "ended_at", None)
            setattr(record, "updated_at", now)
            await self.db.flush()
            return record

        record = DriverLocation(
            opportunity_id=opportunity_id,
            driver_id=driver_id,
            latitude=latitude,
            longitude=longitude,
            accuracy=accuracy,
            active=True,
            started_at=now,
            updated_at=now,
        )
        self.db.add(record)
        await self.db.flush()
        return record

    async def stop_tracking(self, opportunity_id: int) -> DriverLocation | None:
        record = await self.get_by_opportunity_id(opportunity_id)
        if record:
            now = datetime.now(timezone.utc)
            setattr(record, "active", False)
            setattr(record, "ended_at", now)
            setattr(record, "updated_at", now)
            await self.db.flush()
        return record

    async def get_opportunity_tracking_context(self, opportunity_id: int):
        latest_event_subq = (
            select(
                OpportunityEvent.opportunity_id,
                OpportunityEvent.new_status_id,
            )
            .where(OpportunityEvent.opportunity_id == opportunity_id)
            .order_by(desc(OpportunityEvent.opportunity_event_id))
            .limit(1)
            .subquery()
        )

        result = await self.db.execute(
            select(
                Opportunity.opportunity_id,
                Opportunity.driver_id,
                Opportunity.status_id,
                Opportunity.donor_id,
                Opportunity.hunger_spot_id,
                latest_event_subq.c.new_status_id,
                Status.status_name,
            )
            .outerjoin(latest_event_subq, Opportunity.opportunity_id == latest_event_subq.c.opportunity_id)
            .outerjoin(Status, Status.status_id == latest_event_subq.c.new_status_id)
            .where(Opportunity.opportunity_id == opportunity_id)
        )
        return result.first()
