from datetime import timedelta, date
from collections import defaultdict

from flask import render_template, redirect, url_for, flash, request, abort
from sqlalchemy import func

from . import bp
from ..extensions import db
from ..models import (
    User, Car, CarCategory, Booking, Expense, Payment, GPSPoint, Review, utcnow
)
from ..forms import CarForm, CategoryForm, ExpenseForm, UserAdminForm
from ..utils.decorators import admin_required
from ..utils.eco import co2_per_km, eco_class, trees_equivalent


@bp.before_request
@admin_required
def _guard():
    pass


@bp.route("/")
def dashboard():
    today = utcnow()
    last_30 = today - timedelta(days=30)

    revenue_30 = db.session.query(func.coalesce(func.sum(Booking.total_cost), 0.0))\
        .filter(Booking.status == "completed", Booking.actual_end >= last_30).scalar()
    expenses_30 = db.session.query(func.coalesce(func.sum(Expense.amount), 0.0))\
        .filter(Expense.incurred_on >= last_30.date()).scalar()
    co2_30 = db.session.query(func.coalesce(func.sum(Booking.co2_kg), 0.0))\
        .filter(Booking.status == "completed", Booking.actual_end >= last_30).scalar()

    kpis = {
        "cars_total": Car.query.count(),
        "cars_available": Car.query.filter_by(status="available").count(),
        "cars_rented": Car.query.filter_by(status="rented").count(),
        "cars_maintenance": Car.query.filter_by(status="maintenance").count(),
        "users": User.query.filter_by(role="client").count(),
        "active_bookings": Booking.query.filter(Booking.status.in_(["confirmed", "active"])).count(),
        "pending_bookings": Booking.query.filter_by(status="pending").count(),
        "revenue_30": round(revenue_30 or 0, 2),
        "expenses_30": round(expenses_30 or 0, 2),
        "profit_30": round((revenue_30 or 0) - (expenses_30 or 0), 2),
        "co2_30": round(co2_30 or 0, 2),
        "trees_30": trees_equivalent(co2_30 or 0),
    }

    # 12-недельная выручка
    weeks = []
    revenue_series = []
    expense_series = []
    for i in range(11, -1, -1):
        start = (today - timedelta(weeks=i + 1)).date()
        end = (today - timedelta(weeks=i)).date()
        rev = db.session.query(func.coalesce(func.sum(Booking.total_cost), 0.0))\
            .filter(Booking.status == "completed", Booking.actual_end >= start, Booking.actual_end < end).scalar()
        exp = db.session.query(func.coalesce(func.sum(Expense.amount), 0.0))\
            .filter(Expense.incurred_on >= start, Expense.incurred_on < end).scalar()
        weeks.append(end.strftime("%d.%m"))
        revenue_series.append(round(rev or 0, 2))
        expense_series.append(round(exp or 0, 2))

    # Топ-5 авто по выручке
    top_cars = db.session.query(
        Car.id, Car.brand, Car.model, Car.plate_number,
        func.coalesce(func.sum(Booking.total_cost), 0.0).label("revenue"),
        func.count(Booking.id).label("trips"),
    ).join(Booking).filter(Booking.status == "completed")\
     .group_by(Car.id).order_by(func.sum(Booking.total_cost).desc()).limit(5).all()

    recent_bookings = Booking.query.order_by(Booking.created_at.desc()).limit(8).all()

    return render_template(
        "admin/dashboard.html",
        kpis=kpis,
        chart={"weeks": weeks, "revenue": revenue_series, "expenses": expense_series},
        top_cars=top_cars,
        recent_bookings=recent_bookings,
    )


# ---------- Cars ----------
@bp.route("/cars")
def cars():
    items = Car.query.order_by(Car.created_at.desc()).all()
    return render_template("admin/cars.html", cars=items)


def _populate_car_choices(form: CarForm):
    form.category_id.choices = [(c.id, c.name) for c in CarCategory.query.order_by(CarCategory.name).all()]


@bp.route("/cars/new", methods=["GET", "POST"])
def car_new():
    form = CarForm()
    _populate_car_choices(form)
    if form.validate_on_submit():
        car = Car()
        form.populate_obj(car)
        car.current_lat = car.base_lat
        car.current_lng = car.base_lng
        car.co2_per_km = co2_per_km(car.fuel_type, car.fuel_consumption)
        car.eco_class = eco_class(car.co2_per_km)
        db.session.add(car)
        db.session.commit()
        flash("Автомобиль добавлен.", "success")
        return redirect(url_for("admin.cars"))
    return render_template("admin/car_form.html", form=form, mode="new")


@bp.route("/cars/<int:car_id>/edit", methods=["GET", "POST"])
def car_edit(car_id):
    car = Car.query.get_or_404(car_id)
    form = CarForm(obj=car)
    _populate_car_choices(form)
    if form.validate_on_submit():
        form.populate_obj(car)
        car.co2_per_km = co2_per_km(car.fuel_type, car.fuel_consumption)
        car.eco_class = eco_class(car.co2_per_km)
        db.session.commit()
        flash("Изменения сохранены.", "success")
        return redirect(url_for("admin.cars"))
    return render_template("admin/car_form.html", form=form, mode="edit", car=car)


@bp.route("/cars/<int:car_id>/delete", methods=["POST"])
def car_delete(car_id):
    car = Car.query.get_or_404(car_id)
    db.session.delete(car)
    db.session.commit()
    flash("Автомобиль удалён.", "info")
    return redirect(url_for("admin.cars"))


# ---------- Categories ----------
@bp.route("/categories", methods=["GET", "POST"])
def categories():
    form = CategoryForm()
    if form.validate_on_submit():
        db.session.add(CarCategory(name=form.name.data, description=form.description.data))
        db.session.commit()
        flash("Категория добавлена.", "success")
        return redirect(url_for("admin.categories"))
    items = CarCategory.query.order_by(CarCategory.name).all()
    return render_template("admin/categories.html", form=form, categories=items)


@bp.route("/categories/<int:cat_id>/delete", methods=["POST"])
def category_delete(cat_id):
    cat = CarCategory.query.get_or_404(cat_id)
    if cat.cars:
        flash("Нельзя удалить: к категории привязаны автомобили.", "warning")
        return redirect(url_for("admin.categories"))
    db.session.delete(cat)
    db.session.commit()
    flash("Категория удалена.", "info")
    return redirect(url_for("admin.categories"))


# ---------- Bookings ----------
@bp.route("/bookings")
def bookings():
    status = request.args.get("status")
    q = Booking.query.order_by(Booking.created_at.desc())
    if status:
        q = q.filter_by(status=status)
    items = q.all()
    return render_template("admin/bookings.html", bookings=items, status=status)


@bp.route("/bookings/<int:booking_id>")
def booking_view(booking_id):
    b = Booking.query.get_or_404(booking_id)
    import json
    coords = json.loads(b.planned_route) if b.planned_route else []
    gps = [{"lat": p.lat, "lng": p.lng, "speed": p.speed_kmh, "time": p.recorded_at.isoformat()} for p in b.gps_points]
    return render_template("admin/booking_view.html", b=b, route_coords=coords, gps=gps)


@bp.route("/bookings/<int:booking_id>/<action>", methods=["POST"])
def booking_action(booking_id, action):
    b = Booking.query.get_or_404(booking_id)
    if action == "confirm" and b.status == "pending":
        b.status = "confirmed"
        flash("Бронь подтверждена.", "success")
    elif action == "start" and b.status in ("pending", "confirmed"):
        b.status = "active"
        b.actual_start = utcnow()
        b.car.status = "rented"
        flash("Поездка начата, GPS активирован.", "success")
    elif action == "complete" and b.status == "active":
        b.status = "completed"
        b.actual_end = utcnow()
        b.car.status = "available"
        # Финальный пробег: реальная сумма GPS-трекинга, иначе плановая
        from ..utils.gps import polyline_distance_km
        if b.gps_points:
            track = [[p.lat, p.lng] for p in b.gps_points]
            real_km = polyline_distance_km(track)
            if real_km > 0:
                b.distance_km = real_km
        b.co2_kg = round((b.distance_km or 0) * (b.car.co2_per_km or 0.18), 2)
        b.car.mileage_km = (b.car.mileage_km or 0) + (b.distance_km or 0)
        flash("Поездка завершена.", "success")
    elif action == "cancel" and b.status in ("pending", "confirmed"):
        b.status = "cancelled"
        flash("Бронь отменена.", "info")
    elif action == "pay" and not b.paid:
        db.session.add(Payment(booking_id=b.id, amount=b.total_cost or 0, method="card", status="success"))
        b.paid = True
        flash("Оплата проведена.", "success")
    else:
        flash("Действие недоступно.", "warning")
    db.session.commit()
    return redirect(request.referrer or url_for("admin.bookings"))


# ---------- Users ----------
@bp.route("/users")
def users():
    items = User.query.order_by(User.created_at.desc()).all()
    return render_template("admin/users.html", users=items)


@bp.route("/users/<int:user_id>/edit", methods=["GET", "POST"])
def user_edit(user_id):
    u = User.query.get_or_404(user_id)
    form = UserAdminForm(obj=u)
    if form.validate_on_submit():
        u.full_name = form.full_name.data
        u.email = form.email.data.lower().strip()
        u.phone = form.phone.data
        u.license_number = form.license_number.data
        u.role = form.role.data
        u.balance = form.balance.data or 0
        u.is_active_flag = form.is_active_flag.data
        if form.new_password.data:
            u.set_password(form.new_password.data)
        db.session.commit()
        flash("Пользователь обновлён.", "success")
        return redirect(url_for("admin.users"))
    return render_template("admin/user_form.html", form=form, user=u)


# ---------- Expenses ----------
@bp.route("/expenses", methods=["GET", "POST"])
def expenses():
    form = ExpenseForm()
    form.car_id.choices = [(c.id, f"{c.brand} {c.model} ({c.plate_number})") for c in Car.query.order_by(Car.brand).all()]
    if not form.incurred_on.data:
        form.incurred_on.data = date.today()
    if form.validate_on_submit():
        e = Expense(
            car_id=form.car_id.data,
            category=form.category.data,
            amount=form.amount.data,
            description=form.description.data,
            incurred_on=form.incurred_on.data,
        )
        db.session.add(e)
        db.session.commit()
        flash("Расход добавлен.", "success")
        return redirect(url_for("admin.expenses"))
    items = Expense.query.order_by(Expense.incurred_on.desc()).limit(200).all()
    return render_template("admin/expenses.html", form=form, expenses=items)


@bp.route("/expenses/<int:exp_id>/delete", methods=["POST"])
def expense_delete(exp_id):
    e = Expense.query.get_or_404(exp_id)
    db.session.delete(e)
    db.session.commit()
    flash("Запись удалена.", "info")
    return redirect(url_for("admin.expenses"))


# ---------- Analytics ----------
@bp.route("/analytics")
def analytics():
    today = utcnow().date()

    # 12 месяцев
    months = []
    rev = []
    exp = []
    co2 = []
    km = []
    for i in range(11, -1, -1):
        m_start = (today.replace(day=1) - timedelta(days=30 * i)).replace(day=1)
        if i > 0:
            next_month = (m_start.replace(day=28) + timedelta(days=4)).replace(day=1)
        else:
            next_month = (today + timedelta(days=1))
        months.append(m_start.strftime("%m.%Y"))
        rev.append(round(db.session.query(func.coalesce(func.sum(Booking.total_cost), 0.0))
            .filter(Booking.status == "completed", Booking.actual_end >= m_start, Booking.actual_end < next_month).scalar() or 0, 2))
        exp.append(round(db.session.query(func.coalesce(func.sum(Expense.amount), 0.0))
            .filter(Expense.incurred_on >= m_start, Expense.incurred_on < next_month).scalar() or 0, 2))
        co2.append(round(db.session.query(func.coalesce(func.sum(Booking.co2_kg), 0.0))
            .filter(Booking.status == "completed", Booking.actual_end >= m_start, Booking.actual_end < next_month).scalar() or 0, 2))
        km.append(round(db.session.query(func.coalesce(func.sum(Booking.distance_km), 0.0))
            .filter(Booking.status == "completed", Booking.actual_end >= m_start, Booking.actual_end < next_month).scalar() or 0, 2))

    by_category = db.session.query(
        Expense.category, func.coalesce(func.sum(Expense.amount), 0.0)
    ).group_by(Expense.category).all()

    by_fuel = db.session.query(
        Car.fuel_type, func.count(Car.id), func.coalesce(func.sum(Booking.co2_kg), 0.0)
    ).outerjoin(Booking, Booking.car_id == Car.id).group_by(Car.fuel_type).all()

    car_perf = db.session.query(
        Car.id, Car.brand, Car.model, Car.plate_number,
        func.coalesce(func.sum(Booking.total_cost), 0.0).label("revenue"),
        func.coalesce(func.sum(Booking.distance_km), 0.0).label("km"),
        func.coalesce(func.sum(Booking.co2_kg), 0.0).label("co2"),
        func.count(Booking.id).label("trips"),
    ).outerjoin(Booking, (Booking.car_id == Car.id) & (Booking.status == "completed"))\
     .group_by(Car.id).order_by(func.sum(Booking.total_cost).desc()).all()

    return render_template(
        "admin/analytics.html",
        chart={"months": months, "rev": rev, "exp": exp, "co2": co2, "km": km},
        by_category=[{"category": c or "other", "amount": a} for c, a in by_category],
        by_fuel=[{"fuel": f, "cars": cnt, "co2": co} for f, cnt, co in by_fuel],
        car_perf=car_perf,
    )


@bp.route("/fleet-map")
def fleet_map():
    cars = Car.query.filter(Car.status != "retired").all()
    payload = [
        {
            "id": c.id, "title": c.title, "plate": c.plate_number,
            "lat": c.current_lat or c.base_lat, "lng": c.current_lng or c.base_lng,
            "status": c.status, "fuel": c.fuel_type, "eco": c.eco_class,
        } for c in cars
    ]
    return render_template("admin/fleet_map.html", cars=payload)
