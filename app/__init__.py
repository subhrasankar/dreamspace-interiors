import os
from datetime import datetime, timezone

import click
from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, url_for
from flask_login import current_user, logout_user
from werkzeug.middleware.proxy_fix import ProxyFix

from app.extensions import csrf, db, login_manager, migrate
from config import config_by_name

load_dotenv()


def create_app(config_name: str | None = None) -> Flask:
    """Application factory for DreamSpace Interiors."""
    app = Flask(__name__, instance_relative_config=True)

    env_config = config_name or os.environ.get("FLASK_CONFIG", "development")
    cfg_class = config_by_name.get(env_config, config_by_name["default"])
    app.config.from_object(cfg_class)
    if hasattr(cfg_class, "apply_and_validate"):
        cfg_class.apply_and_validate(app)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    # Ensure instance and upload directories exist
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Initialize Flask extensions
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    migrate.init_app(app, db)

    # Import models so SQLAlchemy metadata and Flask-Migrate detect all tables
    from app import models  # noqa: F401
    from app.models import User

    # Register Blueprints
    from app.public.routes import public_bp
    from app.auth.routes import auth_bp
    from app.customer.routes import customer_bp
    from app.admin.routes import admin_bp

    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(customer_bp, url_prefix="/customer")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    @app.before_request
    def ensure_active_user():
        """Invalidate session if a logged-in user has been deactivated."""
        if current_user.is_authenticated and not current_user.is_active:
            logout_user()
            flash("Your account has been deactivated. Please contact the studio.", "warning")
            return redirect(url_for("auth.login"))

    @app.after_request
    def apply_security_headers(response):
        """Attach baseline HTTP security headers to all responses."""
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    @app.context_processor
    def inject_global_context():
        """Provide global business info and current year to all templates."""
        return {
            "business_name": app.config["BUSINESS_NAME"],
            "business_location": app.config["BUSINESS_LOCATION"],
            "business_email": app.config["BUSINESS_EMAIL"],
            "business_phone": app.config["BUSINESS_PHONE"],
            "current_year": datetime.now(timezone.utc).year,
        }

    # Error handlers
    @app.errorhandler(403)
    def forbidden_error(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found_error(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    @app.errorhandler(413)
    def payload_too_large(error):
        flash("Uploaded file exceeds the 4 MB size limit.", "danger")
        return redirect(url_for("public.index"))

    # CLI commands for database initialization and secure admin provisioning
    @app.cli.command("init-db")
    def init_db_command():
        """Create/verify tables, seed services, and optionally provision admin from env."""
        from app.seed import seed_services

        db.create_all()
        inserted = seed_services()
        click.echo(f"Database initialized. Seeded {inserted} service(s).")

        admin_email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
        admin_password = os.environ.get("ADMIN_PASSWORD", "")
        if admin_email and admin_password:
            if len(admin_password) < 8:
                raise click.ClickException(
                    "ADMIN_PASSWORD must be at least 8 characters long."
                )
            if not User.query.filter_by(email=admin_email).first():
                admin = User(
                    full_name=os.environ.get(
                        "ADMIN_FULL_NAME", "DreamSpace Administrator"
                    ).strip(),
                    email=admin_email,
                    phone=os.environ.get("ADMIN_PHONE", "+91 33 4012 8890").strip(),
                    role=User.ROLE_ADMIN,
                    is_active=True,
                )
                admin.set_password(admin_password)
                db.session.add(admin)
                db.session.commit()
                click.echo(f"Administrator account provisioned for {admin_email}.")

    @app.cli.command("create-admin")
    @click.option("--name", prompt="Administrator full name", default="DreamSpace Administrator")
    @click.option("--email", prompt="Administrator email")
    @click.option("--phone", prompt="Administrator phone", default="+91 33 4012 8890")
    @click.option(
        "--password",
        prompt=True,
        hide_input=True,
        confirmation_prompt=True,
        help="Strong password for the administrator account.",
    )
    def create_admin_command(name: str, email: str, phone: str, password: str):
        """Create an administrator account securely without hardcoding credentials."""
        normalized_email = email.strip().lower()
        if len(password) < 8:
            raise click.ClickException("Password must be at least 8 characters long.")
        existing = User.query.filter_by(email=normalized_email).first()
        if existing:
            raise click.ClickException(f"A user with email {normalized_email} already exists.")
        admin = User(
            full_name=name.strip(),
            email=normalized_email,
            phone=phone.strip(),
            role=User.ROLE_ADMIN,
            is_active=True,
        )
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        click.echo(f"Administrator account created for {normalized_email}.")

    return app
