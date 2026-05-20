"""Расчёт CO₂ и присвоение эко-класса автомобилю."""
from __future__ import annotations
from flask import current_app


def co2_per_km(fuel_type: str, fuel_consumption_l_100: float | None) -> float:
    """Возвращает кг CO₂ на 1 км."""
    cfg = current_app.config["CO2_BY_FUEL"].get(fuel_type)
    if not cfg:
        return 0.180
    if fuel_type == "electric":
        # Для электро берём фактор по сети (~0.5 кг/кВтч), потребление в кВтч/100км
        if fuel_consumption_l_100 and fuel_consumption_l_100 > 0:
            return round((fuel_consumption_l_100 / 100.0) * 0.5, 4)
        return cfg["fallback_per_km"]
    if fuel_consumption_l_100 and fuel_consumption_l_100 > 0:
        return round((fuel_consumption_l_100 / 100.0) * cfg["factor_kg_per_liter"], 4)
    return cfg["fallback_per_km"]


def eco_class(co2_per_km_kg: float) -> str:
    """Эко-класс A..F по выбросам CO₂ на километр (грамм)."""
    g = co2_per_km_kg * 1000.0
    if g < 50:   return "A+"
    if g < 95:   return "A"
    if g < 120:  return "B"
    if g < 150:  return "C"
    if g < 185:  return "D"
    if g < 225:  return "E"
    return "F"


def eco_class_color(grade: str) -> str:
    return {
        "A+": "success",
        "A":  "success",
        "B":  "info",
        "C":  "primary",
        "D":  "warning",
        "E":  "warning",
        "F":  "danger",
    }.get(grade, "secondary")


def trees_equivalent(co2_kg: float) -> float:
    """Сколько деревьев нужно на год, чтобы поглотить столько CO₂ (~22 кг/год на дерево)."""
    return round(co2_kg / 22.0, 2)
