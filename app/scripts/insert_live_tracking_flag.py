import asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import engine
from app.models.feature_flag_models import FeatureFlag


async def insert_live_tracking_flag(enabled: bool = False) -> None:
    """Insert the live_tracking feature flag if it does not already exist."""
    async with AsyncSession(engine) as db:
        schema = FeatureFlag.__table_args__["schema"]

        result = await db.execute(
            text(
                f"SELECT id FROM {schema}.feature_flags WHERE feature_flag_name = :name"
            ),
            {"name": "live_tracking"},
        )
        existing = result.scalar_one_or_none()

        if existing:
            print("Feature flag already exists: live_tracking")
            return

        db.add(FeatureFlag(feature_flag_name="live_tracking", enabled=enabled))
        await db.commit()
        print(f"Inserted feature flag: live_tracking (enabled={enabled})")


if __name__ == "__main__":
    asyncio.run(insert_live_tracking_flag(enabled=False))
