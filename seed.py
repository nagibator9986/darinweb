"""Заполнение базы демо-данными.

Использование:
    python seed.py            # стандартный набор
    python seed.py --reset    # удалить и пересоздать таблицы
"""
import json
import random
import sys
from datetime import datetime, timedelta, date

from app import create_app
from app.extensions import db
from app.models import (
    User, CarCategory, Car, Booking, GPSPoint, Expense, Payment, Review, utcnow
)
from app.utils.eco import co2_per_km, eco_class
from app.utils.pricing import calc_base_cost
from app.utils.gps import polyline_distance_km


CATEGORIES = [
    ("Эконом",     "Малолитражные авто для города"),
    ("Комфорт",    "Седаны и хэтчбеки среднего класса"),
    ("Бизнес",     "Премиальные автомобили"),
    ("Внедорожник","SUV и кроссоверы для путешествий"),
    ("Электро",    "Полностью электрические автомобили"),
    ("Минивэн",    "Большие авто для семьи или групп"),
]

FLEET = [
    # brand, model, year, plate, vin, category, fuel, vol, cons, transm, seats, color, ph, pd, image, lat, lng
    ("Hyundai",   "Accent",     2021, "A123ABC02", "VIN0001", "Эконом",      "petrol",   1.4, 6.5, "automatic", 5, "Белый",     1100,  9000,  "https://images.unsplash.com/photo-1612825173281-9a193378527e?w=900", 43.2370, 76.9450),
    ("Kia",       "Rio",        2022, "B221BCC02", "VIN0002", "Эконом",      "petrol",   1.4, 6.8, "automatic", 5, "Серебро",   1200,  9500,  "https://images.unsplash.com/photo-1605559424843-9e4c228bf1c2?w=900", 43.2530, 76.9000),
    ("Toyota",    "Camry",      2023, "C333CCC02", "VIN0003", "Комфорт",     "hybrid",   2.5, 5.2, "automatic", 5, "Чёрный",    2200, 17500,  "https://images.unsplash.com/photo-1621007947382-bb3c3994e3fb?w=900", 43.2415, 76.8820),
    ("BMW",       "5 Series",   2023, "D444DDD02", "VIN0004", "Бизнес",      "petrol",   3.0, 9.8, "automatic", 5, "Графит",    4500, 35000,  "https://images.unsplash.com/photo-1555215695-3004980ad54e?w=900", 43.2200, 76.8500),
    ("Mercedes",  "E-Class",    2023, "E555EEE02", "VIN0005", "Бизнес",      "diesel",   2.0, 6.5, "automatic", 5, "Серебро",   4800, 38000,  "https://images.unsplash.com/photo-1618843479313-40f8afb4b4d8?w=900", 43.2480, 76.9100),
    ("Toyota",    "Land Cruiser",2022,"F666FFF02", "VIN0006", "Внедорожник", "diesel",   3.3, 9.5, "automatic", 7, "Белый",     5500, 45000,  "https://images.unsplash.com/photo-1606664515524-ed2f786a0bd6?w=900", 43.2300, 76.9300),
    ("Hyundai",   "Tucson",     2023, "G777GGG02", "VIN0007", "Внедорожник", "petrol",   2.0, 8.5, "automatic", 5, "Синий",     2500, 19500,  "https://images.unsplash.com/photo-1606664515524-ed2f786a0bd6?w=900", 43.2390, 76.8990),
    ("Tesla",     "Model 3",    2023, "H888HHH02", "VIN0008", "Электро",     "electric", 0.0, 16.0,"automatic", 5, "Чёрный",    2800, 22000,  "https://images.unsplash.com/photo-1560958089-b8a1929cea89?w=900", 43.2390, 76.8897),
    ("BYD",       "Atto 3",     2024, "I999III02", "VIN0009", "Электро",     "electric", 0.0, 14.5,"automatic", 5, "Белый",     2500, 19000,  "https://images.unsplash.com/photo-1593941707882-a5bba14938c7?w=900", 43.2620, 76.9450),
    ("Volkswagen","Multivan",   2022, "J100JJJ02", "VIN0010", "Минивэн",     "diesel",   2.0, 7.8, "automatic", 7, "Серый",     3500, 28000,  "https://images.unsplash.com/photo-1494976388531-d1058494cdd8?w=900", 43.2520, 76.8700),
    ("Toyota",    "Corolla",    2022, "K200KKK02", "VIN0011", "Комфорт",     "petrol",   1.6, 6.3, "automatic", 5, "Белый",     1500, 12000,  "https://images.unsplash.com/photo-1542362567-b07e54358753?w=900", 43.2410, 76.8950),
    ("Mitsubishi","Outlander",  2023, "L300LLL02", "VIN0012", "Внедорожник", "petrol",   2.4, 8.0, "automatic", 7, "Синий",     2700, 21000,  "https://images.unsplash.com/photo-1606664515524-ed2f786a0bd6?w=900", 43.2480, 76.9000),
]

KZ_NAMES = ["Адильбек Серикулы", "Айгерим Бекенова", "Данияр Ергалиев", "Жанна Жумабаева", "Самат Касенов", "Карина Алимова", "Тимур Нурланов", "Алиса Петрова"]


def seed(reset: bool = False):
    app = create_app()
    with app.app_context():
        if reset:
            db.drop_all()
            db.create_all()
            print("DB reset.")
        else:
            db.create_all()

        # Admin
        admin = User.query.filter_by(email="admin@autolease.kz").first()
        if not admin:
            admin = User(
                full_name="Системный Администратор",
                email="admin@autolease.kz",
                phone="+7 700 000 0000",
                license_number="AAA000000",
                role="admin", balance=0,
            )
            admin.set_password("admin123")
            db.session.add(admin)

        # Demo client
        client = User.query.filter_by(email="user@autolease.kz").first()
        if not client:
            client = User(
                full_name="Дарина Алиханова",
                email="user@autolease.kz",
                phone="+7 701 234 5678",
                license_number="ABC123456",
                role="client", balance=50000,
            )
            client.set_password("user1234")
            db.session.add(client)

        # Дополнительные клиенты для аналитики
        clients = [client]
        for n in KZ_NAMES:
            email = f"{n.split()[0].lower()}{random.randint(10,99)}@example.com"
            u = User.query.filter_by(email=email).first()
            if not u:
                u = User(full_name=n, email=email, role="client",
                         phone=f"+7 70{random.randint(0,9)} {random.randint(100,999)} {random.randint(1000,9999)}",
                         license_number=f"K{random.randint(100000,999999)}")
                u.set_password("user1234")
                db.session.add(u)
            clients.append(u)

        db.session.commit()

        # Categories
        cats = {}
        for name, desc in CATEGORIES:
            c = CarCategory.query.filter_by(name=name).first()
            if not c:
                c = CarCategory(name=name, description=desc)
                db.session.add(c)
            cats[name] = c
        db.session.commit()

        # Cars
        for row in FLEET:
            (brand, model, year, plate, vin, cat_name, fuel, vol, cons,
             transm, seats, color, ph, pd, image, lat, lng) = row
            if Car.query.filter_by(plate_number=plate).first():
                continue
            car = Car(
                brand=brand, model=model, year=year,
                plate_number=plate, vin=vin,
                category_id=cats[cat_name].id,
                fuel_type=fuel, engine_volume=vol, fuel_consumption=cons,
                transmission=transm, seats=seats, color=color,
                price_per_hour=ph, price_per_day=pd,
                deposit=pd * 3, status="available",
                mileage_km=random.randint(15000, 80000),
                image_url=image,
                base_lat=lat, base_lng=lng,
                current_lat=lat, current_lng=lng,
                fuel_level=random.randint(50, 100),
                description=f"Надёжный {brand} {model} в отличном техническом состоянии. Регулярное ТО.",
            )
            car.co2_per_km = co2_per_km(fuel, cons)
            car.eco_class = eco_class(car.co2_per_km)
            db.session.add(car)

        db.session.commit()

        # Расходы по парку (последние 6 месяцев)
        if Expense.query.count() == 0:
            cars = Car.query.all()
            today = date.today()
            categories = ["fuel", "maintenance", "repair", "insurance", "tax", "wash"]
            for car in cars:
                for d in range(0, 180, random.randint(7, 14)):
                    cat = random.choice(categories)
                    amount = {
                        "fuel":         random.randint(8000, 25000),
                        "maintenance":  random.randint(15000, 60000),
                        "repair":       random.randint(20000, 120000),
                        "insurance":    random.randint(35000, 80000),
                        "tax":          random.randint(10000, 30000),
                        "wash":         random.randint(2000, 5000),
                    }[cat]
                    db.session.add(Expense(
                        car_id=car.id, category=cat, amount=amount,
                        description=f"Авто {car.plate_number}",
                        incurred_on=today - timedelta(days=d),
                    ))
            db.session.commit()

        # Демо-бронирования (часть завершённые с GPS-треками)
        if Booking.query.count() == 0:
            cars = Car.query.all()
            now = utcnow()
            for i in range(28):
                car = random.choice(cars)
                user = random.choice(clients)
                start = now - timedelta(days=random.randint(1, 150), hours=random.randint(0, 12))
                duration = random.choice([6, 12, 24, 48, 72])
                end = start + timedelta(hours=duration)

                # маршрут — псевдослучайный около парковки
                p = (car.base_lat + random.uniform(-0.01, 0.01),
                     car.base_lng + random.uniform(-0.01, 0.01))
                d_lat = car.base_lat + random.uniform(-0.05, 0.05)
                d_lng = car.base_lng + random.uniform(-0.05, 0.05)
                # маленький полигон чтобы был похож на реальный путь
                steps = 6
                coords = []
                for s in range(steps + 1):
                    t = s / steps
                    coords.append([
                        p[0] + (d_lat - p[0]) * t + random.uniform(-0.002, 0.002),
                        p[1] + (d_lng - p[1]) * t + random.uniform(-0.002, 0.002),
                    ])
                dist = polyline_distance_km(coords) or random.uniform(8, 35)
                base = calc_base_cost(start, end, car.price_per_hour, car.price_per_day)
                co2 = round(dist * (car.co2_per_km or 0.18), 2)

                status = random.choices(
                    ["completed", "completed", "completed", "completed", "cancelled", "active", "pending"],
                    k=1
                )[0]

                b = Booking(
                    user_id=user.id, car_id=car.id,
                    start_at=start, end_at=end,
                    pickup_address="Алматы, ул. Демо", pickup_lat=p[0], pickup_lng=p[1],
                    dropoff_address="Алматы, ул. Демо-2", dropoff_lat=d_lat, dropoff_lng=d_lng,
                    planned_route=json.dumps(coords),
                    distance_km=round(dist, 2), duration_min=round(dist / 50 * 60, 1),
                    co2_kg=co2, base_cost=base, total_cost=base, paid=(status == "completed"),
                    status=status,
                )
                if status == "completed":
                    b.actual_start = start
                    b.actual_end = end
                    db.session.add(Payment(booking=b, amount=base, method="card", status="success"))
                if status == "active":
                    b.actual_start = utcnow() - timedelta(minutes=random.randint(5, 120))
                    car.status = "rented"

                db.session.add(b)
                db.session.flush()

                # GPS-точки для завершённых
                if status in ("completed", "active"):
                    n_points = max(int(dist * 4), 8)
                    for k in range(n_points):
                        t = k / max(n_points - 1, 1)
                        idx = min(int(t * (len(coords) - 1)), len(coords) - 2)
                        a, c2 = coords[idx], coords[idx + 1]
                        sub = (t * (len(coords) - 1)) - idx
                        gp = GPSPoint(
                            booking_id=b.id,
                            lat=a[0] + (c2[0] - a[0]) * sub + random.uniform(-0.0002, 0.0002),
                            lng=a[1] + (c2[1] - a[1]) * sub + random.uniform(-0.0002, 0.0002),
                            speed_kmh=round(random.uniform(20, 70), 1),
                            heading=round(random.uniform(0, 359), 1),
                            recorded_at=start + timedelta(minutes=k * 3),
                        )
                        db.session.add(gp)

                # Отзыв с шансом 40%
                if status == "completed" and random.random() < 0.4:
                    db.session.add(Review(
                        booking_id=b.id, user_id=user.id, car_id=car.id,
                        rating=random.choice([4, 5, 5, 5, 3]),
                        comment=random.choice([
                            "Отличный автомобиль, всё прошло гладко.",
                            "Чисто, заправлено, всё работает.",
                            "Удобный сервис, рекомендую.",
                            "Понравилась поддержка и состояние авто.",
                        ]),
                    ))

            db.session.commit()

        print("Готово. Демо-аккаунты:")
        print("  Админ:   admin@autolease.kz / admin123")
        print("  Клиент:  user@autolease.kz  / user1234")


if __name__ == "__main__":
    seed(reset="--reset" in sys.argv)
