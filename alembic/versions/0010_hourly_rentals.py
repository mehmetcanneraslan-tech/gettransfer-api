"""add hourly rental pricing and booking fields

Revision ID: 0010_hourly_rentals
Revises: 0009_vehicle_price_delta
Create Date: 2026-05-28
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "0010_hourly_rentals"
down_revision = "0009_vehicle_price_delta"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    vehicle_columns = {column["name"] for column in inspector.get_columns("vehicle_types")}
    if "hourly_minimum_price" not in vehicle_columns:
        op.add_column(
            "vehicle_types",
            sa.Column(
                "hourly_minimum_price",
                sa.Numeric(12, 2),
                nullable=True,
            ),
        )
    if "hourly_extra_hour_price" not in vehicle_columns:
        op.add_column(
            "vehicle_types",
            sa.Column(
                "hourly_extra_hour_price",
                sa.Numeric(12, 2),
                nullable=True,
            ),
        )

    booking_columns = {column["name"] for column in inspector.get_columns("bookings")}
    if "service_type" not in booking_columns:
        op.add_column(
            "bookings",
            sa.Column(
                "service_type",
                sa.Enum("TRANSFER", "HOURLY", name="booking_service_type", native_enum=False),
                nullable=False,
                server_default="TRANSFER",
            ),
        )
    if "duration_hours" not in booking_columns:
        op.add_column("bookings", sa.Column("duration_hours", sa.Integer(), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    booking_columns = {column["name"] for column in inspector.get_columns("bookings")}
    if "duration_hours" in booking_columns:
        op.drop_column("bookings", "duration_hours")
    if "service_type" in booking_columns:
        op.drop_column("bookings", "service_type")

    vehicle_columns = {column["name"] for column in inspector.get_columns("vehicle_types")}
    if "hourly_extra_hour_price" in vehicle_columns:
        op.drop_column("vehicle_types", "hourly_extra_hour_price")
    if "hourly_minimum_price" in vehicle_columns:
        op.drop_column("vehicle_types", "hourly_minimum_price")
