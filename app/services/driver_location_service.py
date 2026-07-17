from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.feature_flag_models import FeatureFlag
from app.repositories.driver_location_repository import DriverLocationRepository
from app.repositories.opportunity_repository import OpportunityRepository

LIVE_TRACKING_FLAG = "live_tracking"
IN_PICKUP_STATUS_ID = 3


class DriverLocationService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = DriverLocationRepository(db)
        self.opportunity_repo = OpportunityRepository(db)

    async def _is_live_tracking_enabled(self) -> bool:
        result = await self.db.execute(
            select(FeatureFlag).where(FeatureFlag.feature_flag_name == LIVE_TRACKING_FLAG)
        )
        flag = result.scalar_one_or_none()
        return bool(flag and flag.enabled)

    async def _assert_driver_can_track(self, opportunity_id: int, driver_id: int):
        opportunity = await self.opportunity_repo.get_by_id(opportunity_id)
        if not opportunity:
            raise HTTPException(status_code=404, detail="Opportunity not found")

        assigned_driver_id = int(getattr(opportunity, "driver_id") or 0)
        if assigned_driver_id != driver_id:
            raise HTTPException(status_code=403, detail="Opportunity is not assigned to this driver")

        tracking_context = await self.repo.get_opportunity_tracking_context(opportunity_id)
        effective_status_id = int((
            tracking_context.new_status_id
            if tracking_context and tracking_context.new_status_id is not None
            else opportunity.status_id
        ) or 0) # type: ignore

        if effective_status_id != IN_PICKUP_STATUS_ID:
            raise HTTPException(
                status_code=400,
                detail="Live tracking is only allowed for in-progress opportunities",
            )

        return opportunity

    async def upsert_driver_location(self, *, caller_user_id: int, opportunity_id: int, latitude: float, longitude: float, accuracy: float | None):
        if not await self._is_live_tracking_enabled():
            raise HTTPException(status_code=403, detail="Live tracking feature is disabled")

        await self._assert_driver_can_track(opportunity_id, caller_user_id)
        location = await self.repo.upsert_location(
            opportunity_id=opportunity_id,
            driver_id=caller_user_id,
            latitude=latitude,
            longitude=longitude,
            accuracy=accuracy,
        )
        await self.db.commit()
        return location

    async def stop_tracking(self, *, caller_user_id: int, opportunity_id: int):
        opportunity = await self.opportunity_repo.get_by_id(opportunity_id)
        if not opportunity:
            raise HTTPException(status_code=404, detail="Opportunity not found")

        assigned_driver_id = int(getattr(opportunity, "driver_id") or 0)
        if assigned_driver_id != caller_user_id:
            raise HTTPException(status_code=403, detail="Opportunity is not assigned to this driver")

        location = await self.repo.stop_tracking(opportunity_id)
        await self.db.commit()
        if not location:
            return {"message": "No active tracking record found"}
        return {"message": "Live tracking stopped"}

    async def get_tracking_by_opportunity(self, opportunity_id: int):
        tracking_context = await self.repo.get_opportunity_tracking_context(opportunity_id)
        if not tracking_context:
            raise HTTPException(status_code=404, detail="Opportunity not found")

        live_tracking_enabled = await self._is_live_tracking_enabled()
        tracking_rows = await self.opportunity_repo.get_by_driver_id(tracking_context.driver_id) if tracking_context.driver_id else []
        current_opportunity = next(
            (row for row in tracking_rows if row.get("opportunity_id") == opportunity_id),
            None,
        )

        location = await self.repo.get_by_opportunity_id(opportunity_id)

        return {
            "opportunity_id": opportunity_id,
            "driver_id": tracking_context.driver_id,
            "status_name": tracking_context.status_name,
            "pickup_lat": current_opportunity.get("pickup_lat") if current_opportunity else None,
            "pickup_lng": current_opportunity.get("pickup_lng") if current_opportunity else None,
            "drop_lat": current_opportunity.get("drop_lat") if current_opportunity else None,
            "drop_lng": current_opportunity.get("drop_lng") if current_opportunity else None,
            "pickup_location": current_opportunity.get("pickup_location") if current_opportunity else None,
            "drop_location": current_opportunity.get("drop_location") if current_opportunity else None,
            "location": {
                "opportunity_id": getattr(location, "opportunity_id"),
                "driver_id": getattr(location, "driver_id"),
                "latitude": getattr(location, "latitude"),
                "longitude": getattr(location, "longitude"),
                "accuracy": getattr(location, "accuracy"),
                "active": bool(getattr(location, "active")),
                "started_at": getattr(location, "started_at"),
                "ended_at": getattr(location, "ended_at"),
                "updated_at": getattr(location, "updated_at"),
            }
            if location
            else None,
            "live_tracking_enabled": live_tracking_enabled,
        }
