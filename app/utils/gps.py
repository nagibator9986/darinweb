"""Симуляция GPS-трекинга и работа с геокоординатами."""
from __future__ import annotations
import math
import json
import random
from datetime import timedelta

import requests
from flask import current_app

from ..extensions import db
from ..models import GPSPoint, Booking, Car, utcnow


EARTH_R = 6371.0088  # km


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    rlat1, rlat2 = math.radians(lat1), math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = math.sin(dlat / 2) ** 2 + math.cos(rlat1) * math.cos(rlat2) * math.sin(dlng / 2) ** 2
    return 2 * EARTH_R * math.asin(math.sqrt(a))


def polyline_distance_km(coords: list[list[float]]) -> float:
    total = 0.0
    for i in range(1, len(coords)):
        a, b = coords[i - 1], coords[i]
        total += haversine_km(a[0], a[1], b[0], b[1])
    return round(total, 3)


def fetch_route(start: tuple[float, float], end: tuple[float, float]) -> dict | None:
    """Получает маршрут из публичного OSRM. Возвращает {coords, distance_km, duration_min}."""
    base = current_app.config["OSRM_BASE_URL"].rstrip("/")
    url = f"{base}/route/v1/driving/{start[1]},{start[0]};{end[1]},{end[0]}?overview=full&geometries=geojson"
    try:
        r = requests.get(url, timeout=8)
        r.raise_for_status()
        data = r.json()
        if not data.get("routes"):
            return None
        route = data["routes"][0]
        geom = route["geometry"]["coordinates"]  # [lng, lat]
        coords = [[lat, lng] for lng, lat in geom]
        return {
            "coords": coords,
            "distance_km": round(route["distance"] / 1000.0, 3),
            "duration_min": round(route["duration"] / 60.0, 1),
        }
    except (requests.RequestException, ValueError, KeyError):
        # fallback: прямая линия
        d = haversine_km(start[0], start[1], end[0], end[1])
        return {
            "coords": [[start[0], start[1]], [end[0], end[1]]],
            "distance_km": round(d, 3),
            "duration_min": round(d / 50.0 * 60.0, 1),
        }


def interpolate(coords: list[list[float]], progress: float) -> list[float]:
    """Возвращает точку на ломаной по прогрессу (0..1)."""
    if not coords:
        return [0.0, 0.0]
    if progress <= 0:
        return coords[0]
    if progress >= 1:
        return coords[-1]

    total = polyline_distance_km(coords)
    if total <= 0:
        return coords[0]
    target = total * progress
    walked = 0.0
    for i in range(1, len(coords)):
        a, b = coords[i - 1], coords[i]
        seg = haversine_km(a[0], a[1], b[0], b[1])
        if walked + seg >= target:
            frac = (target - walked) / seg if seg else 0
            return [a[0] + (b[0] - a[0]) * frac, a[1] + (b[1] - a[1]) * frac]
        walked += seg
    return coords[-1]


def simulate_step(booking: Booking) -> GPSPoint | None:
    """Записывает следующую GPS-точку на маршруте поездки."""
    if booking.status != "active" or not booking.planned_route:
        return None
    coords = json.loads(booking.planned_route)
    if not coords:
        return None

    # progress: сколько уже пройдено vs запланированной длительности
    if booking.actual_start:
        elapsed = (utcnow() - booking.actual_start).total_seconds() / 60.0
    else:
        elapsed = 0
    duration = max(booking.duration_min or 30.0, 1.0)
    progress = min(elapsed / duration, 1.0)

    pos = interpolate(coords, progress)
    speed = random.uniform(35, 65) if progress < 1 else 0

    p = GPSPoint(
        booking_id=booking.id,
        lat=round(pos[0] + random.uniform(-0.0001, 0.0001), 6),
        lng=round(pos[1] + random.uniform(-0.0001, 0.0001), 6),
        speed_kmh=round(speed, 1),
        heading=round(random.uniform(0, 359), 1),
    )
    db.session.add(p)

    car = booking.car
    car.current_lat = p.lat
    car.current_lng = p.lng

    db.session.commit()
    return p


def reverse_geocode(lat: float, lng: float) -> str | None:
    """Опциональное обратное геокодирование через Nominatim."""
    try:
        base = current_app.config["NOMINATIM_URL"].rstrip("/")
        r = requests.get(
            f"{base}/reverse",
            params={"format": "json", "lat": lat, "lon": lng, "zoom": 16},
            headers={"User-Agent": "AutoLease/1.0"},
            timeout=5,
        )
        if r.status_code != 200:
            return None
        return r.json().get("display_name")
    except requests.RequestException:
        return None
