"""Тарификация аренды."""
from __future__ import annotations
from datetime import datetime


def calc_base_cost(start_at: datetime, end_at: datetime, price_per_hour: float, price_per_day: float) -> float:
    """Считает стоимость аренды по часам/дням, выбирая выгодный вариант для клиента."""
    delta = end_at - start_at
    total_hours = max(delta.total_seconds() / 3600.0, 1.0)
    full_days = int(total_hours // 24)
    remainder_hours = total_hours - full_days * 24

    by_hours = total_hours * price_per_hour
    by_days = full_days * price_per_day + min(remainder_hours * price_per_hour, price_per_day)

    return round(min(by_hours, by_days), 2)


def calc_extra_cost(distance_km: float, included_km_per_day: float, days: int, extra_per_km: float = 80.0) -> float:
    """Доплата за пробег сверх включённого лимита (по умолчанию 80 ₸/км)."""
    included = included_km_per_day * max(days, 1)
    over = max(distance_km - included, 0)
    return round(over * extra_per_km, 2)


def calc_route_cost(distance_km: float, fuel_consumption_l_100: float, fuel_price_per_l: float = 280.0) -> float:
    """Оценочная стоимость топлива на маршрут (для отображения клиенту)."""
    if fuel_consumption_l_100 <= 0 or distance_km <= 0:
        return 0.0
    liters = (fuel_consumption_l_100 / 100.0) * distance_km
    return round(liters * fuel_price_per_l, 2)


def fmt_money(value: float | int | None) -> str:
    if value is None:
        return "0 ₸"
    return f"{value:,.0f} ₸".replace(",", " ")
