"""configure hourly vehicle pricing defaults

Revision ID: 0014_hourly_pricing
Revises: 0013_sync_vehicle_types
Create Date: 2026-05-29
"""

from alembic import op


# revision identifiers, used by Alembic.
revision = "0014_hourly_pricing"
down_revision = "0013_sync_vehicle_types"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        UPDATE vehicle_types
        SET hourly_minimum_price = 135.00,
            hourly_extra_hour_price = 35.00
        WHERE is_active = true
        """
    )


def downgrade() -> None:
    op.execute(
        """
        UPDATE vehicle_types
        SET hourly_minimum_price = NULL,
            hourly_extra_hour_price = NULL
        WHERE hourly_minimum_price = 135.00
          AND hourly_extra_hour_price = 35.00
        """
    )
