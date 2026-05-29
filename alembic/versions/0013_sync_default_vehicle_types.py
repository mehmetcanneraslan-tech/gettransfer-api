"""sync default vehicle types

Revision ID: 0013_sync_vehicle_types
Revises: 0012_clear_hourly_prices
Create Date: 2026-05-28
"""

from alembic import op


# revision identifiers, used by Alembic.
revision = "0013_sync_vehicle_types"
down_revision = "0012_clear_hourly_prices"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        WITH seed (
            name,
            default_seats,
            default_bags,
            is_active,
            sort_order,
            price_delta
        ) AS (
            VALUES
                ('Private Mercedes EQS or BMW 7 Series', 3, 2, false, 308, 0.00),
                ('Sedan Private', 2, 3, true, 312, 0.00),
                ('Wheelchair Accessible Vans', 5, 4, false, 312, 0.00),
                ('Mercedes Vito & VW Private', 8, 6, true, 320, 0.00),
                ('Private Mercedes EQE', 3, 2, false, 392, 0.00),
                ('Mercedes Vito Black', 5, 5, true, 392, 0.00),
                ('Sprinter & VW Private', 16, 10, true, 408, 20.00),
                ('Midibus Private', 26, 26, false, 408, 0.00),
                ('VIP V CLASS LUXURY VANS BLACK PRIVATE (with internet television and car partition)', 6, 6, false, 408, 0.00),
                ('Private Mercedes S Series', 3, 3, false, 408, 0.00),
                ('Bus Private', 46, 100, false, 408, 0.00),
                ('VIP Mercedes Sprinter Black Private', 12, 12, true, 408, 40.00),
                ('VIP Mercedes Maybach Private', 4, 5, true, 408, 15.00)
        ),
        updated AS (
            UPDATE vehicle_types AS vehicle
            SET
                default_seats = seed.default_seats,
                default_bags = seed.default_bags,
                is_active = seed.is_active,
                sort_order = seed.sort_order,
                price_delta = seed.price_delta
            FROM seed
            WHERE vehicle.name = seed.name
            RETURNING vehicle.name
        )
        INSERT INTO vehicle_types (
            name,
            default_seats,
            default_bags,
            is_active,
            sort_order,
            price_delta
        )
        SELECT
            seed.name,
            seed.default_seats,
            seed.default_bags,
            seed.is_active,
            seed.sort_order,
            seed.price_delta
        FROM seed
        LEFT JOIN updated ON updated.name = seed.name
        WHERE updated.name IS NULL
        """
    )


def downgrade() -> None:
    pass
