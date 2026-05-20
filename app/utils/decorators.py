from functools import wraps
from flask import abort, redirect, url_for, flash
from flask_login import current_user


def admin_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("auth.login"))
        if not current_user.is_admin:
            flash("Доступ только для администратора.", "danger")
            return abort(403)
        return view(*args, **kwargs)
    return wrapper
