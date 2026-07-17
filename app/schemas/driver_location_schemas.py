from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class DriverLocationUpsert(BaseModel):
    opportunity_id: int
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    accuracy: Optional[float] = Field(default=None, ge=0)


class DriverLocationRead(BaseModel):
    opportunity_id: int
    driver_id: int
    latitude: float
    longitude: float
    accuracy: Optional[float]
    active: bool
    started_at: Optional[datetime]
    ended_at: Optional[datetime]
    updated_at: datetime


class OpportunityTrackingRead(BaseModel):
    opportunity_id: int
    driver_id: Optional[int]
    status_name: Optional[str]
    pickup_lat: Optional[float]
    pickup_lng: Optional[float]
    drop_lat: Optional[float]
    drop_lng: Optional[float]
    pickup_location: Optional[str]
    drop_location: Optional[str]
    location: Optional[DriverLocationRead]
    live_tracking_enabled: bool
