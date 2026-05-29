"""clear unconfirmed hourly prices

Revision ID: 0012_clear_hourly_prices
Revises: 0011_seed_default_vehicle_types
Create Date: 2026-05-28
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "0012_clear_hourly_prices"
down_revision = "0011_seed_default_vehicle_types"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "vehicle_types",
        "hourly_minimum_price",
        existing_type=sa.Numeric(12, 2),
        nullable=True,
        server_default=None,
    )
    op.alter_column(
        "vehicle_types",
        "hourly_extra_hour_price",
        existing_type=sa.Numeric(12, 2),
        nullable=True,
        server_default=None,
    )
    op.execute(
        """
        UPDATE vehicle_types
        SET hourly_minimum_price = NULL,
            hourly_extra_hour_price = NULL
        WHERE
            (name = 'Sprinter & VW Private'
                AND hourly_minimum_price = 130.00
                AND hourly_extra_hour_price = 40.00)
            OR (name = 'VIP Mercedes Maybach Private'
                AND hourly_minimum_price = 180.00
                AND hourly_extra_hour_price = 55.00)
            OR (name = 'VIP Mercedes Sprinter Black Private'
                AND hourly_minimum_price = 160.00
                AND hourly_extra_hour_price = 50.00)
            OR (hourly_minimum_price = 90.00
                AND hourly_extra_hour_price = 30.00)
        """
    )


def downgrade() -> None:
    op.alter_column(
        "vehicle_types",
        "hourly_extra_hour_price",
        existing_type=sa.Numeric(12, 2),
        nullable=False,
        server_default=sa.text("30"),
    )
    op.alter_column(
        "vehicle_types",
        "hourly_minimum_price",
        existing_type=sa.Numeric(12, 2),
        nullable=False,
        server_default=sa.text("90"),
    )
