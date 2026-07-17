from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.dependencies.auth import require_roles
from app.schemas.driver_location_schemas import (
    DriverLocationRead,
    DriverLocationUpsert,
    OpportunityTrackingRead,
)
from app.services.driver_location_service import DriverLocationService

router = APIRouter(prefix="/driver-tracking", tags=["Driver Tracking"])


def _get_caller_user_id(caller: dict) -> int:
    user_id = caller.get("user_id")
    if user_id is None:
        raise ValueError("Missing caller user_id")
    return int(user_id)


@router.post("/location", response_model=DriverLocationRead)
async def upsert_driver_location(
    payload: DriverLocationUpsert,
    db: AsyncSession = Depends(get_db),
    caller: dict = Depends(require_roles(["DRIVER"])),
):
    service = DriverLocationService(db)
    caller_user_id = _get_caller_user_id(caller)
    location = await service.upsert_driver_location(
        caller_user_id=caller_user_id,
        opportunity_id=payload.opportunity_id,
        latitude=payload.latitude,
        longitude=payload.longitude,
        accuracy=payload.accuracy,
    )
    return {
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


@router.post("/stop/{opportunity_id}")
async def stop_tracking(
    opportunity_id: int,
    db: AsyncSession = Depends(get_db),
    caller: dict = Depends(require_roles(["DRIVER"])),
):
    return await DriverLocationService(db).stop_tracking(
        caller_user_id=_get_caller_user_id(caller),
        opportunity_id=opportunity_id,
    )


@router.get(
    "/opportunity/{opportunity_id}",
    response_model=OpportunityTrackingRead,
    dependencies=[Depends(require_roles(["ADMIN", "COORDINATOR", "DRIVER"]))],
)
async def get_tracking_by_opportunity(
    opportunity_id: int,
    db: AsyncSession = Depends(get_db),
):
    return await DriverLocationService(db).get_tracking_by_opportunity(opportunity_id)
