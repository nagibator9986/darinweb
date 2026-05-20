from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

from .extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(db.Model, UserMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(40))
    license_number = db.Column(db.String(40))
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="client", nullable=False)  # client | admin
    balance = db.Column(db.Float, default=0.0, nullable=False)
    is_active_flag = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    bookings = db.relationship("Booking", back_populates="user", cascade="all, delete-orphan")
    reviews = db.relationship("Review", back_populates="user", cascade="all, delete-orphan")

    def set_password(self, raw: str) -> None:
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw: str) -> bool:
        return check_password_hash(self.password_hash, raw)

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def is_active(self) -> bool:  # Flask-Login
        return self.is_active_flag

    def __repr__(self):
        return f"<User {self.email}>"


class CarCategory(db.Model):
    __tablename__ = "car_categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    description = db.Column(db.String(255))

    cars = db.relationship("Car", back_populates="category")

    def __repr__(self):
        return f"<Category {self.name}>"


class Car(db.Model):
    __tablename__ = "cars"

    id = db.Column(db.Integer, primary_key=True)
    brand = db.Column(db.String(80), nullable=False)
    model = db.Column(db.String(80), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    plate_number = db.Column(db.String(20), unique=True, nullable=False)
    vin = db.Column(db.String(40), unique=True)

    category_id = db.Column(db.Integer, db.ForeignKey("car_categories.id"))
    category = db.relationship("CarCategory", back_populates="cars")

    fuel_type = db.Column(db.String(20), default="petrol", nullable=False)
    engine_volume = db.Column(db.Float, default=1.6)  # liters; 0 for electric
    fuel_consumption = db.Column(db.Float, default=8.0)  # l/100km or kWh/100km
    transmission = db.Column(db.String(20), default="automatic")
    seats = db.Column(db.Integer, default=5)
    color = db.Column(db.String(40))

    price_per_hour = db.Column(db.Float, default=1500.0)
    price_per_day = db.Column(db.Float, default=18000.0)
    deposit = db.Column(db.Float, default=50000.0)

    status = db.Column(db.String(20), default="available", nullable=False)
    # available | rented | maintenance | retired

    mileage_km = db.Column(db.Float, default=0.0)
    co2_per_km = db.Column(db.Float, default=0.180)  # kg
    eco_class = db.Column(db.String(10), default="C")

    image_url = db.Column(db.String(500))
    description = db.Column(db.Text)

    base_lat = db.Column(db.Float, default=43.2389)
    base_lng = db.Column(db.Float, default=76.8897)
    current_lat = db.Column(db.Float, default=43.2389)
    current_lng = db.Column(db.Float, default=76.8897)
    fuel_level = db.Column(db.Float, default=100.0)  # percent

    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    bookings = db.relationship("Booking", back_populates="car", cascade="all, delete-orphan")
    expenses = db.relationship("Expense", back_populates="car", cascade="all, delete-orphan")
    reviews = db.relationship("Review", back_populates="car", cascade="all, delete-orphan")

    @property
    def title(self) -> str:
        return f"{self.brand} {self.model} ({self.year})"

    @property
    def avg_rating(self) -> float:
        if not self.reviews:
            return 0.0
        return round(sum(r.rating for r in self.reviews) / len(self.reviews), 1)

    def __repr__(self):
        return f"<Car {self.title} {self.plate_number}>"


class Booking(db.Model):
    __tablename__ = "bookings"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    car_id = db.Column(db.Integer, db.ForeignKey("cars.id"), nullable=False)

    user = db.relationship("User", back_populates="bookings")
    car = db.relationship("Car", back_populates="bookings")

    start_at = db.Column(db.DateTime, nullable=False)
    end_at = db.Column(db.DateTime, nullable=False)
    actual_start = db.Column(db.DateTime)
    actual_end = db.Column(db.DateTime)

    pickup_address = db.Column(db.String(255))
    pickup_lat = db.Column(db.Float)
    pickup_lng = db.Column(db.Float)
    dropoff_address = db.Column(db.String(255))
    dropoff_lat = db.Column(db.Float)
    dropoff_lng = db.Column(db.Float)

    planned_route = db.Column(db.Text)  # JSON polyline coords
    distance_km = db.Column(db.Float, default=0.0)
    duration_min = db.Column(db.Float, default=0.0)
    co2_kg = db.Column(db.Float, default=0.0)

    base_cost = db.Column(db.Float, default=0.0)
    extra_cost = db.Column(db.Float, default=0.0)
    total_cost = db.Column(db.Float, default=0.0)
    paid = db.Column(db.Boolean, default=False)

    status = db.Column(db.String(20), default="pending", nullable=False)
    # pending | confirmed | active | completed | cancelled

    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    gps_points = db.relationship("GPSPoint", back_populates="booking", cascade="all, delete-orphan", order_by="GPSPoint.recorded_at")
    payments = db.relationship("Payment", back_populates="booking", cascade="all, delete-orphan")
    review = db.relationship("Review", back_populates="booking", uselist=False, cascade="all, delete-orphan")

    @property
    def hours(self) -> float:
        delta = self.end_at - self.start_at
        return max(round(delta.total_seconds() / 3600, 2), 1)

    @property
    def days(self) -> int:
        delta = self.end_at - self.start_at
        return max(int((delta.total_seconds() + 86399) // 86400), 1)

    @property
    def is_active(self) -> bool:
        return self.status == "active"

    @property
    def status_label(self) -> str:
        return {
            "pending":   "Ожидает подтверждения",
            "confirmed": "Подтверждено",
            "active":    "В пути",
            "completed": "Завершено",
            "cancelled": "Отменено",
        }.get(self.status, self.status)

    @property
    def status_color(self) -> str:
        return {
            "pending":   "secondary",
            "confirmed": "info",
            "active":    "primary",
            "completed": "success",
            "cancelled": "danger",
        }.get(self.status, "secondary")

    def __repr__(self):
        return f"<Booking #{self.id} {self.status}>"


class GPSPoint(db.Model):
    __tablename__ = "gps_points"

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id"), nullable=False, index=True)
    booking = db.relationship("Booking", back_populates="gps_points")

    lat = db.Column(db.Float, nullable=False)
    lng = db.Column(db.Float, nullable=False)
    speed_kmh = db.Column(db.Float, default=0.0)
    heading = db.Column(db.Float, default=0.0)
    recorded_at = db.Column(db.DateTime, default=utcnow, nullable=False)


class Expense(db.Model):
    __tablename__ = "expenses"

    id = db.Column(db.Integer, primary_key=True)
    car_id = db.Column(db.Integer, db.ForeignKey("cars.id"), nullable=False)
    car = db.relationship("Car", back_populates="expenses")

    category = db.Column(db.String(40), nullable=False)
    # fuel | maintenance | repair | insurance | tax | wash | other

    amount = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(255))
    incurred_on = db.Column(db.Date, default=lambda: utcnow().date(), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id"), nullable=False)
    booking = db.relationship("Booking", back_populates="payments")

    amount = db.Column(db.Float, nullable=False)
    method = db.Column(db.String(20), default="card")  # card | cash | balance
    status = db.Column(db.String(20), default="success")  # success | failed | refunded
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)


class Review(db.Model):
    __tablename__ = "reviews"

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id"), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    car_id = db.Column(db.Integer, db.ForeignKey("cars.id"), nullable=False)

    booking = db.relationship("Booking", back_populates="review")
    user = db.relationship("User", back_populates="reviews")
    car = db.relationship("Car", back_populates="reviews")

    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
