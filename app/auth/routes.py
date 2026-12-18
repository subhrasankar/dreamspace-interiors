from urllib.parse import urlparse

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.auth.forms import LoginForm, RegistrationForm
from app.extensions import db
from app.models import User

auth_bp = Blueprint("auth", __name__)


def _is_safe_next_url(target: str | None) -> bool:
    """Validate that a post-login redirect target stays within this application."""
    if not target:
        return False
    parsed = urlparse(target)
    return not parsed.scheme and not parsed.netloc and target.startswith("/") and not target.startswith("//")


def _dashboard_redirect_for(user: User):
    """Return the role-appropriate dashboard redirect response."""
    if user.is_admin:
        return redirect(url_for("admin.dashboard"))
    return redirect(url_for("customer.dashboard"))


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new customer account with hashed password storage."""
    if current_user.is_authenticated:
        return _dashboard_redirect_for(current_user)

    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(
            full_name=form.full_name.data.strip(),
            email=form.email.data.strip().lower(),
            phone=form.phone.data.strip(),
            role=User.ROLE_CUSTOMER,
            is_active=True,
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()

        flash("Your DreamSpace account has been created. Please sign in to continue.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate customer or administrator and redirect by role."""
    if current_user.is_authenticated:
        return _dashboard_redirect_for(current_user)

    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter_by(email=email).first()

        if user is None or not user.check_password(form.password.data):
            flash("Invalid email address or password. Please try again.", "danger")
            return render_template("auth/login.html", form=form), 401

        if not user.is_active:
            flash("This account is currently inactive. Please contact the studio.", "warning")
            return render_template("auth/login.html", form=form), 403

        login_user(user, remember=form.remember_me.data)
        flash(f"Welcome back, {user.full_name}.", "success")

        next_page = request.args.get("next")
        if _is_safe_next_url(next_page):
            return redirect(next_page)
        return _dashboard_redirect_for(user)

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """Terminate the authenticated user's session securely."""
    logout_user()
    flash("You have been signed out securely.", "info")
    return redirect(url_for("public.index"))
