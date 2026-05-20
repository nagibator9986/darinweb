import os

from flask import Flask, render_template
from flask_login import current_user

from config import Config, BASE_DIR
from .extensions import db, login_manager, csrf
from .models import User
from .utils.pricing import fmt_money
from .utils.eco import eco_class_color


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__, instance_relative_config=False)
    app.config.from_object(config_class)

    # Гарантируем наличие папки instance/ для файла SQLite (важно при деплое)
    os.makedirs(BASE_DIR / "instance", exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    @login_manager.user_loader
    def load_user(uid):
        return User.query.get(int(uid))

    # Blueprints
    from .auth import bp as auth_bp
    from .main import bp as main_bp
    from .admin import bp as admin_bp
    from .api import bp as api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)

    # Jinja filters & globals
    app.jinja_env.filters["money"] = fmt_money
    app.jinja_env.globals["eco_color"] = eco_class_color

    @app.context_processor
    def inject_globals():
        return {
            "APP_NAME": app.config["APP_NAME"],
            "APP_TAGLINE": app.config["APP_TAGLINE"],
            "DEFAULT_CITY": app.config["DEFAULT_CITY"],
            "FUEL_LABELS": {k: v["label"] for k, v in app.config["CO2_BY_FUEL"].items()},
        }

    # Error handlers
    @app.errorhandler(404)
    def not_found(_):
        return render_template("errors/404.html"), 404

    @app.errorhandler(403)
    def forbidden(_):
        return render_template("errors/403.html"), 403

    @app.errorhandler(500)
    def server_error(_):
        return render_template("errors/500.html"), 500

    # Auto-create tables on first run
    with app.app_context():
        db.create_all()

    return app
