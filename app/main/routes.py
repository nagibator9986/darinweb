import json
from datetime import datetime, timedelta
from collections import defaultdict

from flask import render_template, redirect, url_for, flash, request, abort, current_app
from flask_login import login_required, current_user
from sqlalchemy import or_, func

from . import bp
from ..extensions import db
from ..models import Car, CarCategory, Booking, GPSPoint, Review, Payment, utcnow
from ..forms import BookingForm, ReviewForm
from ..utils.pricing import calc_base_cost, calc_route_cost
from ..utils.eco import eco_class, eco_class_color, trees_equivalent
from ..utils.gps import fetch_route


@bp.route("/")
def index():
    cats = CarCategory.query.order_by(CarCategory.name).all()
    featured = (
        Car.query.filter_by(status="available")
        .order_by(Car.price_per_day.asc())
        .limit(6)
        .all()
    )
    stats = {
        "cars": Car.query.count(),
        "active_rentals": Booking.query.filter_by(status="active").count(),
        "completed": Booking.query.filter_by(status="completed").count(),
        "co2_saved_kg": round(
            db.session.query(func.coalesce(func.sum(Booking.co2_kg), 0.0))
            .filter(Booking.status == "completed").scalar(), 1
        ),
    }
    return render_template("main/index.html", categories=cats, featured=featured, stats=stats)


@bp.route("/cars")
def cars():
    q = (request.args.get("q") or "").strip()
    cat_id = request.args.get("category", type=int)
    fuel = request.args.get("fuel")
    max_price = request.args.get("max_price", type=float)
    sort = request.args.get("sort", "price_asc")

    query = Car.query.filter(Car.status != "retired")
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Car.brand.ilike(like), Car.model.ilike(like), Car.plate_number.ilike(like)))
    if cat_id:
        query = query.filter(Car.category_id == cat_id)
    if fuel:
        query = query.filter(Car.fuel_type == fuel)
    if max_price:
        query = query.filter(Car.price_per_day <= max_price)

    if sort == "price_desc":
        query = query.order_by(Car.price_per_day.desc())
    elif sort == "eco":
        query = query.order_by(Car.co2_per_km.asc())
    elif sort == "year":
        query = query.order_by(Car.year.desc())
    else:
        query = query.order_by(Car.price_per_day.asc())

    cars_list = query.all()
    categories = CarCategory.query.order_by(CarCategory.name).all()

    return render_template(
        "main/cars.html",
        cars=cars_list,
        categories=categories,
        filters={"q": q, "category": cat_id, "fuel": fuel, "max_price": max_price, "sort": sort},
    )


@bp.route("/cars/<int:car_id>")
def car_detail(car_id):
    car = Car.query.get_or_404(car_id)
    reviews = Review.query.filter_by(car_id=car_id).order_by(Review.created_at.desc()).limit(20).all()

    upcoming = (
        Booking.query.filter_by(car_id=car_id)
        .filter(Booking.status.in_(["pending", "confirmed", "active"]))
        .filter(Booking.end_at >= utcnow())
        .order_by(Booking.start_at.asc()).all()
    )
    busy_intervals = [{"start": b.start_at.isoformat(), "end": b.end_at.isoformat()} for b in upcoming]

    return render_template("main/car_detail.html", car=car, reviews=reviews, busy_intervals=busy_intervals)


@bp.route("/book/<int:car_id>", methods=["GET", "POST"])
@login_required
def book(car_id):
    car = Car.query.get_or_404(car_id)
    if car.status != "available":
        flash("Этот автомобиль сейчас недоступен.", "warning")
        return redirect(url_for("main.car_detail", car_id=car_id))

    form = BookingForm()
    if request.method == "GET":
        form.car_id.data = str(car.id)
        form.start_at.data = datetime.now().replace(minute=0, second=0, microsecond=0) + timedelta(hours=2)
        form.end_at.data = form.start_at.data + timedelta(days=1)
        form.pickup_lat.data = str(car.base_lat)
        form.pickup_lng.data = str(car.base_lng)
        form.dropoff_lat.data = str(car.base_lat)
        form.dropoff_lng.data = str(car.base_lng)

    if form.validate_on_submit():
        # Проверяем конфликты броней
        conflict = Booking.query.filter(
            Booking.car_id == car.id,
            Booking.status.in_(["pending", "confirmed", "active"]),
            Booking.start_at < form.end_at.data,
            Booking.end_at > form.start_at.data,
        ).first()
        if conflict:
            flash("На выбранные даты уже есть бронь. Подберите другой период.", "danger")
            return render_template("main/book.html", form=form, car=car)

        try:
            p_lat = float(form.pickup_lat.data) if form.pickup_lat.data else car.base_lat
            p_lng = float(form.pickup_lng.data) if form.pickup_lng.data else car.base_lng
            d_lat = float(form.dropoff_lat.data) if form.dropoff_lat.data else car.base_lat
            d_lng = float(form.dropoff_lng.data) if form.dropoff_lng.data else car.base_lng
        except (TypeError, ValueError):
            p_lat, p_lng = car.base_lat, car.base_lng
            d_lat, d_lng = car.base_lat, car.base_lng

        route = fetch_route((p_lat, p_lng), (d_lat, d_lng))
        coords = route["coords"] if route else []
        distance_km = route["distance_km"] if route else 0.0
        duration_min = route["duration_min"] if route else 0.0

        base = calc_base_cost(form.start_at.data, form.end_at.data, car.price_per_hour, car.price_per_day)
        co2 = round(distance_km * (car.co2_per_km or 0.18), 2)

        booking = Booking(
            user_id=current_user.id,
            car_id=car.id,
            start_at=form.start_at.data,
            end_at=form.end_at.data,
            pickup_address=form.pickup_address.data,
            pickup_lat=p_lat, pickup_lng=p_lng,
            dropoff_address=form.dropoff_address.data,
            dropoff_lat=d_lat, dropoff_lng=d_lng,
            planned_route=json.dumps(coords),
            distance_km=distance_km,
            duration_min=duration_min,
            co2_kg=co2,
            base_cost=base,
            total_cost=base,
            status="pending",
            notes=form.notes.data,
        )
        db.session.add(booking)
        db.session.commit()
        flash("Бронирование создано. Дождитесь подтверждения администратором.", "success")
        return redirect(url_for("main.booking_detail", booking_id=booking.id))

    return render_template("main/book.html", form=form, car=car)


@bp.route("/my/bookings")
@login_required
def my_bookings():
    items = (
        Booking.query.filter_by(user_id=current_user.id)
        .order_by(Booking.created_at.desc()).all()
    )
    return render_template("main/my_bookings.html", bookings=items)


@bp.route("/my/booking/<int:booking_id>")
@login_required
def booking_detail(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if booking.user_id != current_user.id and not current_user.is_admin:
        abort(403)

    coords = json.loads(booking.planned_route) if booking.planned_route else []
    gps = [
        {"lat": p.lat, "lng": p.lng, "speed": p.speed_kmh, "time": p.recorded_at.isoformat()}
        for p in booking.gps_points
    ]
    eco = {
        "co2_kg": booking.co2_kg or 0.0,
        "grade": eco_class(booking.car.co2_per_km or 0.18),
        "color": eco_class_color(eco_class(booking.car.co2_per_km or 0.18)),
        "trees": trees_equivalent(booking.co2_kg or 0.0),
    }
    fuel_cost_estimate = calc_route_cost(
        booking.distance_km or 0.0, booking.car.fuel_consumption or 0.0
    )

    return render_template(
        "main/booking_detail.html",
        booking=booking, route_coords=coords, gps=gps, eco=eco,
        fuel_cost_estimate=fuel_cost_estimate,
    )


@bp.route("/my/booking/<int:booking_id>/cancel", methods=["POST"])
@login_required
def cancel_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if booking.user_id != current_user.id:
        abort(403)
    if booking.status not in ("pending", "confirmed"):
        flash("Бронь уже невозможно отменить.", "warning")
        return redirect(url_for("main.booking_detail", booking_id=booking_id))
    booking.status = "cancelled"
    db.session.commit()
    flash("Бронирование отменено.", "info")
    return redirect(url_for("main.my_bookings"))


@bp.route("/my/booking/<int:booking_id>/review", methods=["POST"])
@login_required
def add_review(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if booking.user_id != current_user.id:
        abort(403)
    if booking.status != "completed":
        flash("Отзыв можно оставить только после завершения поездки.", "warning")
        return redirect(url_for("main.booking_detail", booking_id=booking_id))
    if booking.review:
        flash("Отзыв уже оставлен.", "info")
        return redirect(url_for("main.booking_detail", booking_id=booking_id))

    form = ReviewForm()
    if form.validate_on_submit():
        review = Review(
            booking_id=booking.id,
            user_id=current_user.id,
            car_id=booking.car_id,
            rating=int(form.rating.data),
            comment=form.comment.data,
        )
        db.session.add(review)
        db.session.commit()
        flash("Спасибо за отзыв!", "success")
    return redirect(url_for("main.booking_detail", booking_id=booking_id))


@bp.route("/my/analytics")
@login_required
def analytics():
    bookings = (
        Booking.query.filter_by(user_id=current_user.id)
        .filter(Booking.status.in_(["completed", "active"]))
        .order_by(Booking.start_at.asc()).all()
    )

    by_month_cost = defaultdict(float)
    by_month_co2 = defaultdict(float)
    by_month_km = defaultdict(float)
    by_car = defaultdict(lambda: {"cost": 0.0, "trips": 0, "km": 0.0, "co2": 0.0, "title": ""})

    for b in bookings:
        key = b.start_at.strftime("%Y-%m")
        by_month_cost[key] += b.total_cost or 0
        by_month_co2[key] += b.co2_kg or 0
        by_month_km[key] += b.distance_km or 0

        c = by_car[b.car_id]
        c["title"] = b.car.title
        c["cost"] += b.total_cost or 0
        c["trips"] += 1
        c["km"] += b.distance_km or 0
        c["co2"] += b.co2_kg or 0

    months = sorted(set(by_month_cost.keys()))
    chart = {
        "months": months,
        "cost": [round(by_month_cost[m], 2) for m in months],
        "co2": [round(by_month_co2[m], 2) for m in months],
        "km": [round(by_month_km[m], 2) for m in months],
    }

    totals = {
        "trips": len(bookings),
        "spent": round(sum(b.total_cost or 0 for b in bookings), 2),
        "km": round(sum(b.distance_km or 0 for b in bookings), 2),
        "co2": round(sum(b.co2_kg or 0 for b in bookings), 2),
        "trees": trees_equivalent(sum(b.co2_kg or 0 for b in bookings)),
    }

    return render_template(
        "main/analytics.html",
        chart=chart, totals=totals, by_car=by_car,
    )


@bp.route("/route-planner")
def route_planner():
    """Открытая страница планировщика маршрутов."""
    return render_template("main/route_planner.html")
