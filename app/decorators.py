from functools import wraps

from flask import abort, flash, redirect, url_for
from flask_login import current_user, login_required

from app.models import User


def customer_required(view_func):
    """Restrict access to authenticated users with the customer role."""

    @wraps(view_func)
    @login_required
    def wrapped(*args, **kwargs):
        if not current_user.is_active:
            flash("Your account is currently inactive.", "danger")
            return redirect(url_for("auth.login"))
        if current_user.role != User.ROLE_CUSTOMER:
            abort(403)
        return view_func(*args, **kwargs)

    return wrapped


def admin_required(view_func):
    """Restrict access to authenticated users with the administrator role."""

    @wraps(view_func)
    @login_required
    def wrapped(*args, **kwargs):
        if not current_user.is_active:
            flash("Your account is currently inactive.", "danger")
            return redirect(url_for("auth.login"))
        if not current_user.is_admin:
            abort(403)
        return view_func(*args, **kwargs)

    return wrapped
