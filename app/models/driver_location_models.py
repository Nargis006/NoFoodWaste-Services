from sqlalchemy import (
    Column,
    BigInteger,
    Double,
    Boolean,
    TIMESTAMP,
    ForeignKey,
)
from sqlalchemy.schema import Identity
from sqlalchemy.sql import func
from app.db.session import Base
from app.core.config import settings

SCHEMA = settings.DB_SCHEMA


class DriverLocation(Base):
    __tablename__ = "driver_locations"
    __table_args__ = {"schema": SCHEMA}

    id = Column(BigInteger, Identity(), primary_key=True)
    opportunity_id = Column(
        BigInteger,
        ForeignKey(f"{SCHEMA}.opportunities.opportunity_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    driver_id = Column(
        BigInteger,
        ForeignKey(f"{SCHEMA}.users.user_id", ondelete="CASCADE"),
        nullable=False,
    )
    latitude = Column(Double, nullable=False)
    longitude = Column(Double, nullable=False)
    accuracy = Column(Double)
    active = Column(Boolean, nullable=False, default=True)
    started_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    ended_at = Column(TIMESTAMP(timezone=True))
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
