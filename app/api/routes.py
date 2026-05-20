import json
from flask import request, jsonify, abort
from flask_login import current_user, login_required

from . import bp
from ..extensions import csrf
from ..models import Booking, Car, GPSPoint
from ..utils.gps import fetch_route, simulate_step, polyline_distance_km
from ..utils.eco import co2_per_km, eco_class
from ..utils.pricing import calc_base_cost, calc_route_cost
from ..utils.eco import trees_equivalent


# Все API-эндпоинты исключаем из CSRF (они для AJAX/JSON)
csrf.exempt(bp)


@bp.route("/route", methods=["GET", "POST"])
def api_route():
    """Прокси к OSRM. Параметры: from_lat, from_lng, to_lat, to_lng."""
    payload = request.get_json(silent=True) or request.values
    try:
        f_lat = float(payload.get("from_lat"))
        f_lng = float(payload.get("from_lng"))
        t_lat = float(payload.get("to_lat"))
        t_lng = float(payload.get("to_lng"))
    except (TypeError, ValueError):
        return jsonify({"error": "invalid coordinates"}), 400

    route = fetch_route((f_lat, f_lng), (t_lat, t_lng))
    if not route:
        return jsonify({"error": "route not found"}), 404
    return jsonify(route)


@bp.route("/eco/estimate")
def api_eco_estimate():
    """Прикинуть выбросы для маршрута и авто."""
    try:
        distance_km = float(request.args.get("distance_km", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "invalid distance"}), 400

    car_id = request.args.get("car_id", type=int)
    fuel = request.args.get("fuel", "petrol")
    consumption = request.args.get("consumption", type=float)

    if car_id:
        car = Car.query.get(car_id)
        if car:
            fuel = car.fuel_type
            consumption = car.fuel_consumption

    factor = co2_per_km(fuel, consumption)
    co2 = round(distance_km * factor, 3)
    return jsonify({
        "distance_km": distance_km,
        "fuel": fuel,
        "co2_per_km": factor,
        "co2_total_kg": co2,
        "eco_class": eco_class(factor),
        "trees_year_equivalent": trees_equivalent(co2),
        "fuel_cost_estimate": calc_route_cost(distance_km, consumption or 0),
    })


@bp.route("/cars/<int:car_id>/quote")
def api_car_quote(car_id):
    """Расчёт стоимости аренды без сохранения."""
    from datetime import datetime
    car = Car.query.get_or_404(car_id)
    try:
        s = datetime.fromisoformat(request.args["start_at"])
        e = datetime.fromisoformat(request.args["end_at"])
    except (KeyError, ValueError):
        return jsonify({"error": "invalid dates"}), 400
    cost = calc_base_cost(s, e, car.price_per_hour, car.price_per_day)
    return jsonify({"cost": cost, "currency": "KZT"})


@bp.route("/booking/<int:booking_id>/gps")
@login_required
def api_booking_gps(booking_id):
    b = Booking.query.get_or_404(booking_id)
    if b.user_id != current_user.id and not current_user.is_admin:
        abort(403)
    pts = [
        {"lat": p.lat, "lng": p.lng, "speed": p.speed_kmh, "time": p.recorded_at.isoformat()}
        for p in b.gps_points
    ]
    car = b.car
    return jsonify({
        "status": b.status,
        "car": {"lat": car.current_lat, "lng": car.current_lng, "title": car.title},
        "points": pts,
        "planned_route": json.loads(b.planned_route) if b.planned_route else [],
    })


@bp.route("/booking/<int:booking_id>/gps/tick", methods=["POST"])
@login_required
def api_booking_gps_tick(booking_id):
    """Симулирует следующий шаг трека (вызывается фронтом каждые N секунд)."""
    b = Booking.query.get_or_404(booking_id)
    if b.user_id != current_user.id and not current_user.is_admin:
        abort(403)
    p = simulate_step(b)
    if not p:
        return jsonify({"ok": False, "reason": "not active"}), 200
    return jsonify({
        "ok": True,
        "point": {"lat": p.lat, "lng": p.lng, "speed": p.speed_kmh, "time": p.recorded_at.isoformat()},
    })


@bp.route("/fleet/locations")
@login_required
def api_fleet_locations():
    if not current_user.is_admin:
        abort(403)
    cars = Car.query.filter(Car.status != "retired").all()
    return jsonify([
        {
            "id": c.id, "title": c.title, "plate": c.plate_number,
            "lat": c.current_lat or c.base_lat, "lng": c.current_lng or c.base_lng,
            "status": c.status, "eco": c.eco_class, "fuel_level": c.fuel_level,
        } for c in cars
    ])
