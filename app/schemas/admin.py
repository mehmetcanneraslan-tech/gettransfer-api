from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.admin_user import AdminRole
from app.models.booking import BookingServiceType, BookingStatus, PaymentMethod, PaymentStatus


class AdminUserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    username: str
    email: str
    role: AdminRole
    is_active: bool
    created_at: datetime
    last_login_at: datetime | None


class AdminLoginRequest(BaseModel):
    username: str
    password: str


class AdminLoginResponse(BaseModel):
    access_token: str
    token_type: Literal["Bearer"] = "Bearer"
    admin: AdminUserRead


class AdminBookingExtraRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    title: str
    price: Decimal
    currency: str


class AdminBookingListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    pnr_code: str
    voucher_no: str
    status: BookingStatus
    payment_status: PaymentStatus
    first_name: str
    last_name: str
    email: str
    phone: str
    pickup_datetime: datetime
    service_type: BookingServiceType
    duration_hours: int | None
    vehicle_name_snapshot: str
    total_price: Decimal
    currency: str
    created_at: datetime


class AdminBookingDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    pnr_code: str
    voucher_no: str
    status: BookingStatus
    from_placeid: str
    to_placeid: str
    from_text: str
    to_text: str
    route_url: str | None
    pickup_datetime: datetime
    service_type: BookingServiceType
    duration_hours: int | None
    roundtrip: bool
    pax: int
    vehicle_type_id: int
    vehicle_name_snapshot: str
    seats_snapshot: int
    bags_snapshot: int
    currency: str
    base_price_one_way: Decimal
    base_price_total: Decimal
    extras_total: Decimal
    total_price: Decimal
    payment_method: PaymentMethod
    payment_status: PaymentStatus
    first_name: str
    last_name: str
    email: str
    phone: str
    flight_code: str | None
    note: str | None
    confirm_expires_at: datetime
    created_at: datetime
    confirmed_at: datetime | None
    canceled_at: datetime | None
    extras: list[AdminBookingExtraRead]
    voucher_pdf_url: str


class AdminBookingListResponse(BaseModel):
    items: list[AdminBookingListItem]
    total: int
    limit: int
    offset: int


class AdminBookingUpdate(BaseModel):
    status: BookingStatus | None = None
    payment_status: PaymentStatus | None = None
    note: str | None = Field(default=None)


class AdminDashboardStats(BaseModel):
    total: int = 0
    pending: int = 0
    confirmed: int = 0
    canceled: int = 0
    expired: int = 0
    unpaid: int = 0
    paid: int = 0
    partial: int = 0


class AdminRevenueTotal(BaseModel):
    currency: str
    amount: Decimal = Decimal("0")


class AdminRevenueWindow(BaseModel):
    period: Literal["day", "week", "month"]
    label: str
    timezone: str
    start_at: datetime
    end_at: datetime
    confirmed_bookings: int = 0
    totals: list[AdminRevenueTotal] = Field(default_factory=list)


class AdminDashboardResponse(BaseModel):
    stats: AdminDashboardStats
    revenue: list[AdminRevenueWindow]
    recent_bookings: list[AdminBookingListItem]


class AdminOpsCheck(BaseModel):
    key: str
    label: str
    status: str
    message: str | None = None


class AdminOpsServiceStatus(BaseModel):
    name: str
    label: str
    active: bool
    status: str


class AdminOpsDiskStatus(BaseModel):
    mount: str
    used_pct: int | None = None
    total_bytes: int | None = None
    used_bytes: int | None = None
    available_bytes: int | None = None
    status: str


class AdminOpsBackupStatus(BaseModel):
    latest_at: str | None = None
    latest_name: str | None = None
    age_hours: int | None = None
    restore_smoke_passed: bool
    status: str


class AdminOpsSslStatus(BaseModel):
    domain: str
    issuer: str | None = None
    subject: str | None = None
    not_after: str | None = None
    days_remaining: int | None = None
    status: str


class AdminOpsDatabaseStatus(BaseModel):
    name: str
    cluster: str | None = None
    port: int | None = None
    cluster_status: str | None = None
    size: str | None = None
    connections: int | None = None
    alembic_revision: str | None = None
    status: str


class AdminOpsFail2banStatus(BaseModel):
    jail: str
    currently_failed: int
    total_failed: int
    currently_banned: int
    total_banned: int
    banned_ips: list[str] = Field(default_factory=list)
    status: str


class AdminOpsNginxStatus(BaseModel):
    config_ok: bool
    docs_status: int | None = None
    openapi_status: int | None = None
    api_health_status: int | None = None
    status: str


class AdminOpsStatusResponse(BaseModel):
    schema_version: int = 1
    generated_at: str | None = None
    host: str | None = None
    status: str
    checks: list[AdminOpsCheck] = Field(default_factory=list)
    services: list[AdminOpsServiceStatus] = Field(default_factory=list)
    disk: AdminOpsDiskStatus
    backup: AdminOpsBackupStatus
    ssl: AdminOpsSslStatus
    database: AdminOpsDatabaseStatus
    fail2ban: AdminOpsFail2banStatus
    nginx: AdminOpsNginxStatus
    log_paths: list[str] = Field(default_factory=list)


class AdminDistancePriceTierRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    min_km: Decimal
    max_km: Decimal
    price: Decimal
    currency: str
    is_active: bool


class AdminDistancePriceTierListResponse(BaseModel):
    items: list[AdminDistancePriceTierRead]


class AdminVehiclePricingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    default_seats: int | None
    default_bags: int | None
    is_active: bool
    sort_order: int
    price_delta: Decimal
    hourly_minimum_price: Decimal | None
    hourly_extra_hour_price: Decimal | None


class AdminVehiclePricingListResponse(BaseModel):
    items: list[AdminVehiclePricingRead]


class AdminVehiclePricingUpdate(BaseModel):
    price_delta: Decimal | None = None
    hourly_minimum_price: Decimal | None = None
    hourly_extra_hour_price: Decimal | None = None
    is_active: bool | None = None


class AdminDistancePriceTierCreate(BaseModel):
    min_km: Decimal
    max_km: Decimal
    price: Decimal
    currency: str = Field(..., min_length=1, max_length=8)
    is_active: bool = True


class AdminDistancePriceTierUpdate(BaseModel):
    min_km: Decimal | None = None
    max_km: Decimal | None = None
    price: Decimal | None = None
    currency: str | None = Field(default=None, min_length=1, max_length=8)
    is_active: bool | None = None
