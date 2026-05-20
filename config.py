import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-me-in-production-please-7c9af3")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{BASE_DIR / 'instance' / 'app.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    WTF_CSRF_TIME_LIMIT = 60 * 60 * 4
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 24 * 7

    OSRM_BASE_URL = os.environ.get("OSRM_BASE_URL", "https://router.project-osrm.org")
    NOMINATIM_URL = os.environ.get("NOMINATIM_URL", "https://nominatim.openstreetmap.org")

    APP_NAME = "AutoLease"
    APP_TAGLINE = "Аренда авто с аналитикой и эко-следом"

    DEFAULT_CITY = {"name": "Алматы", "lat": 43.2389, "lng": 76.8897}

    CO2_BY_FUEL = {
        "petrol":   {"label": "Бензин",        "factor_kg_per_liter": 2.31,  "fallback_per_km": 0.180},
        "diesel":   {"label": "Дизель",        "factor_kg_per_liter": 2.68,  "fallback_per_km": 0.165},
        "hybrid":   {"label": "Гибрид",        "factor_kg_per_liter": 2.31,  "fallback_per_km": 0.095},
        "electric": {"label": "Электро",       "factor_kg_per_liter": 0.0,   "fallback_per_km": 0.050},
        "gas":      {"label": "Газ (CNG/LPG)", "factor_kg_per_liter": 1.51,  "fallback_per_km": 0.140},
    }
