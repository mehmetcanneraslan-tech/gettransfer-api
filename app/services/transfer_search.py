from decimal import Decimal
from typing import Any, Optional

import anyio
from fastapi import HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.models.distance_price_tier import DistancePriceTier
from app.models.booking import BookingServiceType
from app.models.vehicle_type import VehicleType
from app.schemas.transfer import TransferResult, TransferSearchResponse
from app.services.google_routes import compute_google_route

TWOPLACES = Decimal("0.01")
KM_DIVISOR = Decimal("1000")
DEFAULT_CURRENCY = "EUR"
MIN_HOURLY_DURATION_HOURS = 3


def _quantize_money(value: Decimal) -> Decimal:
    return value.quantize(TWOPLACES)


def _distance_km(distance_meters: int) -> Decimal:
    return Decimal(distance_meters) / KM_DIVISOR


def _vehicle_price_delta(vehicle: VehicleType) -> Decimal:
    return _quantize_money(Decimal(vehicle.price_delta or 0))


def _vehicle_has_hourly_price(vehicle: VehicleType) -> bool:
    return (
        vehicle.hourly_minimum_price is not None
        and vehicle.hourly_extra_hour_price is not None
    )


def _normalise_currency(currency: Optional[str]) -> str | None:
    if not currency:
        return None
    value = currency.strip().upper()
    return value or None


def _normalise_service_type(service_type: BookingServiceType | str | None) -> BookingServiceType:
    if isinstance(service_type, BookingServiceType):
        return service_type

    value = (service_type or BookingServiceType.TRANSFER.value).strip().upper()
    try:
        return BookingServiceType(value)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid service_type value",
        ) from exc


def _validate_duration_hours(
    *,
    service_type: BookingServiceType,
    duration_hours: Optional[int],
) -> int | None:
    if service_type != BookingServiceType.HOURLY:
        return None

    if duration_hours is None or duration_hours < MIN_HOURLY_DURATION_HOURS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"duration_hours must be at least {MIN_HOURLY_DURATION_HOURS} for hourly rentals",
        )
    return duration_hours


def _vehicle_hourly_price(vehicle: VehicleType, duration_hours: int) -> Decimal:
    if not _vehicle_has_hourly_price(vehicle):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hourly pricing is not configured for this vehicle type",
        )

    minimum_price = _quantize_money(Decimal(vehicle.hourly_minimum_price))
    extra_hour_price = _quantize_money(Decimal(vehicle.hourly_extra_hour_price))
    vehicle_delta = _vehicle_price_delta(vehicle)
    extra_hours = max(duration_hours - MIN_HOURLY_DURATION_HOURS, 0)
    return _quantize_money(minimum_price + (Decimal(extra_hours) * extra_hour_price) + vehicle_delta)


async def _run_scalars(
    session: AsyncSession | Session, stmt
) -> list[Any]:
    if isinstance(session, AsyncSession):
        result = await session.execute(stmt)
        return list(result.scalars().all())

    def _run() -> list[Any]:
        result = session.execute(stmt)
        return list(result.scalars().all())

    return await anyio.to_thread.run_sync(_run)


async def _run_scalar_one_or_none(
    session: AsyncSession | Session, stmt
) -> Any | None:
    if isinstance(session, AsyncSession):
        result = await session.execute(stmt)
        return result.scalars().first()

    def _run() -> Any | None:
        result = session.execute(stmt)
        return result.scalars().first()

    return await anyio.to_thread.run_sync(_run)


async def _fetch_vehicle_types(
    session: AsyncSession | Session,
    pax: int,
) -> list[VehicleType]:
    stmt = (
        select(VehicleType)
        .where(
            VehicleType.is_active.is_(True),
        )
        .order_by(VehicleType.sort_order.asc(), VehicleType.name.asc())
    )
    if pax > 0:
        stmt = stmt.where(
            or_(VehicleType.default_seats.is_(None), VehicleType.default_seats >= pax)
        )

    return await _run_scalars(session, stmt)  # type: ignore[return-value]


async def _fetch_vehicle_type(
    session: AsyncSession | Session,
    vehicle_type_id: int,
) -> VehicleType | None:
    stmt = select(VehicleType).where(
        VehicleType.id == vehicle_type_id,
        VehicleType.is_active.is_(True),
    )
    return await _run_scalar_one_or_none(session, stmt)


async def _fetch_price_tier(
    session: AsyncSession | Session,
    *,
    distance_km: Decimal,
    currency: Optional[str],
) -> DistancePriceTier | None:
    stmt = select(DistancePriceTier).where(
        DistancePriceTier.is_active.is_(True),
        DistancePriceTier.min_km <= distance_km,
        DistancePriceTier.max_km >= distance_km,
    )
    if currency:
        stmt = stmt.where(DistancePriceTier.currency == currency)
    stmt = stmt.order_by(DistancePriceTier.max_km.asc())
    return await _run_scalar_one_or_none(session, stmt)


async def _compute_route_metrics(
    *,
    from_placeid: str,
    to_placeid: str,
) -> tuple[dict, int, Decimal]:
    route = await compute_google_route(from_placeid=from_placeid, to_placeid=to_placeid)
    distance_meters = route.get("distance_meters")
    if not isinstance(distance_meters, int):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Route distance is unavailable",
        )
    return route, distance_meters, _distance_km(distance_meters)


async def compute_vehicle_dynamic_price(
    session: AsyncSession | Session,
    *,
    from_placeid: str,
    to_placeid: str,
    pax: int,
    currency: Optional[str],
    roundtrip: bool,
    vehicle_type_id: int,
    service_type: BookingServiceType | str | None = BookingServiceType.TRANSFER,
    duration_hours: Optional[int] = None,
) -> tuple[Decimal, Decimal, VehicleType, dict, int, Decimal, str]:
    if pax < 1:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid pax value",
        )

    service_type_value = _normalise_service_type(service_type)
    hourly_duration = _validate_duration_hours(
        service_type=service_type_value,
        duration_hours=duration_hours,
    )
    currency_code = _normalise_currency(currency)

    route, distance_meters, distance_km_raw = await _compute_route_metrics(
        from_placeid=from_placeid,
        to_placeid=to_placeid,
    )

    vehicle = await _fetch_vehicle_type(session, vehicle_type_id)
    if not vehicle:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle type not found")

    if vehicle.default_seats is not None and vehicle.default_seats < pax:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Vehicle does not support the requested passenger count",
        )

    if service_type_value == BookingServiceType.HOURLY:
        price_total = _vehicle_hourly_price(vehicle, hourly_duration or MIN_HOURLY_DURATION_HOURS)
        return (
            price_total,
            price_total,
            vehicle,
            route,
            distance_meters,
            distance_km_raw,
            currency_code or DEFAULT_CURRENCY,
        )

    tier = await _fetch_price_tier(session, distance_km=distance_km_raw, currency=currency_code)
    if not tier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No pricing tier found for the route distance",
        )

    vehicle_delta = _vehicle_price_delta(vehicle)
    price_one_way = _quantize_money(Decimal(tier.price) + vehicle_delta)
    multiplier = Decimal(2) if roundtrip else Decimal(1)
    price_total = _quantize_money(price_one_way * multiplier)

    return (
        price_one_way,
        price_total,
        vehicle,
        route,
        distance_meters,
        distance_km_raw,
        tier.currency,
    )


async def search_transfers(
    session: AsyncSession | Session,
    *,
    from_placeid: str,
    to_placeid: str,
    pax: int,
    currency: Optional[str],
    roundtrip: bool,
    service_type: BookingServiceType | str | None = BookingServiceType.TRANSFER,
    duration_hours: Optional[int] = None,
) -> TransferSearchResponse:
    if pax < 1:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid pax value")

    service_type_value = _normalise_service_type(service_type)
    hourly_duration = _validate_duration_hours(
        service_type=service_type_value,
        duration_hours=duration_hours,
    )
    currency_code = _normalise_currency(currency)

    route, distance_meters, distance_km_raw = await _compute_route_metrics(
        from_placeid=from_placeid,
        to_placeid=to_placeid,
    )

    vehicle_types = await _fetch_vehicle_types(session, pax)
    if not vehicle_types:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active vehicle types found",
        )

    results: list[TransferResult] = []
    tier: DistancePriceTier | None = None
    multiplier = Decimal(2) if roundtrip and service_type_value == BookingServiceType.TRANSFER else Decimal(1)
    pricing_currency = currency_code or DEFAULT_CURRENCY

    if service_type_value == BookingServiceType.TRANSFER:
        tier = await _fetch_price_tier(session, distance_km=distance_km_raw, currency=currency_code)
        if not tier:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No pricing tier found for the route distance",
            )
        pricing_currency = tier.currency

    for vehicle in vehicle_types:
        if service_type_value == BookingServiceType.HOURLY:
            if not _vehicle_has_hourly_price(vehicle):
                continue

            price_one_way = _vehicle_hourly_price(
                vehicle,
                hourly_duration or MIN_HOURLY_DURATION_HOURS,
            )
            price_total = price_one_way
        else:
            vehicle_delta = _vehicle_price_delta(vehicle)
            price_one_way = _quantize_money(Decimal(tier.price) + vehicle_delta)  # type: ignore[union-attr]
            price_total = _quantize_money(price_one_way * multiplier)

        results.append(
            TransferResult(
                vehicle_type_id=vehicle.id,
                vehicle_type=vehicle.name,
                image_url=vehicle.image_url,
                seats=vehicle.default_seats or 0,
                bags=vehicle.default_bags or 0,
                currency=pricing_currency,
                price_one_way=price_one_way,
                price_total=price_total,
                route_url=route.get("route_url"),
                service_type=service_type_value.value,  # type: ignore[arg-type]
                duration_hours=hourly_duration,
            )
        )

    if service_type_value == BookingServiceType.HOURLY and not results:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hourly pricing is not configured",
        )

    distance_km = distance_km_raw.quantize(Decimal("0.01"))

    return TransferSearchResponse(
        from_placeid=from_placeid,
        to_placeid=to_placeid,
        pax=pax,
        roundtrip=roundtrip if service_type_value == BookingServiceType.TRANSFER else False,
        service_type=service_type_value.value,  # type: ignore[arg-type]
        duration_hours=hourly_duration,
        matched_direction="forward",  # type: ignore[arg-type]
        results=results,
        distance_meters=distance_meters,
        distance_km=distance_km,
        duration_seconds=route.get("duration_seconds"),
        route_url=route.get("route_url"),
    )
