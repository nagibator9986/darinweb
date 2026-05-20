# AutoLease — система аренды автомобилей

Профессиональный учебно-демонстрационный проект (Flask + SQLite) с полной
функциональностью каршеринга/аренды:

- Кабинет клиента с бронированием, аналитикой расходов и эко-следа.
- Админ-панель с управлением парком, пользователями, бронями, расходами
  и сводной аналитикой (выручка, расходы, прибыль, CO₂, пробег).
- Планировщик маршрутов с реальной маршрутизацией через **OSRM**.
- Интеграция **GPS-трекинга**: симулятор положения авто на маршруте
  + хранение точек, история и live-карта парка.
- Расчёт экологического следа (CO₂/км и CO₂ за поездку, эко-класс A+…F,
  эквивалент в деревьях для компенсации).

## Стек

- **Backend:** Flask 3, Flask-SQLAlchemy, Flask-Login, Flask-WTF, WTForms
- **DB:** SQLite (файл `instance/app.db`)
- **Frontend:** Bootstrap 5, Bootstrap Icons, Leaflet, Chart.js
- **Карты/маршруты:** OpenStreetMap + OSRM (`router.project-osrm.org`)

## Запуск

```bash
cd darinalihan
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python seed.py --reset             # создать БД и наполнить демо-данными
python run.py                      # http://localhost:5050
```

### Демо-аккаунты

| Роль          | E-mail                  | Пароль    |
|---------------|-------------------------|-----------|
| Администратор | `admin@autolease.kz`    | `admin123`|
| Клиент        | `user@autolease.kz`     | `user1234`|

## Архитектура

```
darinalihan/
├── run.py                     # точка входа
├── seed.py                    # генератор демо-данных
├── config.py                  # настройки приложения
├── requirements.txt
├── instance/                  # SQLite-база и runtime-файлы
└── app/
    ├── __init__.py            # фабрика приложения, blueprints, error-handlers
    ├── extensions.py          # db, login_manager, csrf
    ├── models.py              # User, Car, CarCategory, Booking,
    │                          # GPSPoint, Expense, Payment, Review
    ├── forms.py               # WTForms (логин, регистрация, авто, бронь, расход)
    ├── auth/                  # blueprint /auth (login/register/profile)
    ├── main/                  # клиентский UI (каталог, бронь, аналитика, маршруты)
    ├── admin/                 # админ-панель
    ├── api/                   # REST API: /api/route, /api/eco/estimate,
    │                          # /api/booking/<id>/gps, /api/fleet/locations
    ├── utils/
    │   ├── eco.py             # CO₂ и эко-класс
    │   ├── pricing.py         # тарификация час/сутки + сравнение
    │   ├── gps.py             # OSRM-прокси, симуляция трека, haversine
    │   └── decorators.py      # admin_required
    ├── templates/             # Jinja2 (base + auth/main/admin/errors)
    └── static/css|js          # стили и фронтенд-логика
```

## Ключевые модули

### CO₂ и эко-класс — `app/utils/eco.py`
```python
co2_per_km(fuel_type, fuel_consumption_l_100)  # кг/км
eco_class(co2_per_km_kg)                       # A+ … F
trees_equivalent(co2_kg)                       # деревьев/год
```
Источник коэффициентов — `Config.CO2_BY_FUEL` (≈2.31 кг CO₂/л бензина,
≈2.68 кг/л дизеля и т.д.).

### Тарификация — `app/utils/pricing.py`
Стоимость аренды считается одновременно по часам и по суткам, клиенту
выдаётся минимальная сумма. Учитывается остаточный «хвост» по часам внутри
дополнительных суток.

### GPS / маршруты — `app/utils/gps.py`
- `fetch_route(start, end)` — обращается к OSRM, возвращает координаты,
  расстояние и время; при сбое — fallback в прямую линию.
- `simulate_step(booking)` — каждые 5 секунд, пока бронь активна, фронт
  вызывает `/api/booking/<id>/gps/tick`, который интерполирует положение
  авто по плановому маршруту, добавляет шум и записывает `GPSPoint` в БД.
  При завершении поездки фактический пробег пересчитывается из суммарной
  длины записанных GPS-точек, и итоговый CO₂ — из реального километража.

## Маршруты (URL-карта)

### Клиент
- `/` — лендинг с метриками парка
- `/cars`, `/cars/<id>` — каталог и карточка авто
- `/book/<car_id>` — оформление брони (Leaflet + автоматический маршрут)
- `/my/bookings`, `/my/booking/<id>` — мои поездки и live-трек
- `/my/analytics` — личная аналитика (расходы, км, CO₂, деревья)
- `/route-planner` — открытый планировщик с эко-расчётом

### Админ
- `/admin/` — KPI-дашборд + 12-недельный график выручки/расходов
- `/admin/cars`, `/admin/cars/new|<id>/edit` — CRUD парка
- `/admin/categories` — категории
- `/admin/bookings` — все брони, фильтры по статусам, переходы:
  `pending → confirmed → active → completed`
- `/admin/users`, `/admin/users/<id>/edit` — пользователи
- `/admin/expenses` — учёт расходов по авто
- `/admin/analytics` — выручка/расходы/прибыль, эко-след по топливу,
  доходность каждого автомобиля
- `/admin/fleet-map` — live-карта позиций всего парка

### API (JSON)
- `POST /api/route` — `{from_lat, from_lng, to_lat, to_lng}` → полилиния, км, мин
- `GET /api/eco/estimate?distance_km=&fuel=&consumption=` — CO₂, эко-класс, деревья
- `GET /api/cars/<id>/quote?start_at=&end_at=` — стоимость аренды
- `GET /api/booking/<id>/gps` — точки трека + плановый маршрут
- `POST /api/booking/<id>/gps/tick` — добавить очередную точку (симулятор)
- `GET /api/fleet/locations` — позиции всех авто (для админ-карты)

## Безопасность

- CSRF включён глобально (Flask-WTF). API-эндпоинты помечены как exempt,
  потому что вызываются из аутентифицированной AJAX-сессии без форм.
- Пароли хранятся через `werkzeug.security.generate_password_hash`.
- Доступ в админку — декоратор `admin_required` + `before_request`.
- Любые персональные ресурсы (бронь, GPS) проверяют `user_id == current_user.id`
  либо роль `admin`.

## Конфигурация

Через переменные окружения (или `.env`):

| Переменная       | По умолчанию                                  |
|------------------|-----------------------------------------------|
| `SECRET_KEY`     | dev-значение в `config.py` — поменяйте в prod |
| `DATABASE_URL`   | `sqlite:///instance/app.db`                   |
| `OSRM_BASE_URL`  | `https://router.project-osrm.org`             |
| `NOMINATIM_URL`  | `https://nominatim.openstreetmap.org`         |

## Что можно расширить

- Платёжный шлюз (Kaspi/Stripe) вместо ручного «Принять оплату».
- Реальный приём GPS-данных от трекеров через MQTT/HTTP-вебхуки.
- Уведомления e-mail (Flask-Mail) о подтверждении/начале/завершении.
- Push в Telegram-бот для админа о новых бронированиях.
- Перенос с SQLite на PostgreSQL — поменять `DATABASE_URL`.
