import re

import pytest

from app import create_app
from app.extensions import db
from app.models import User
from app.seed import seed_services

CSRF_RE = re.compile(r'name="csrf_token"[^>]*value="([^"]+)"')


def extract_csrf_token(response_or_html) -> str:
    """Extract the Flask-WTF CSRF token from an HTML response or string."""
    html = (
        response_or_html.get_data(as_text=True)
        if hasattr(response_or_html, "get_data")
        else response_or_html
    )
    match = CSRF_RE.search(html)
    assert match is not None, "Expected CSRF token in HTML response"
    return match.group(1)


@pytest.fixture()
def app():
    """Create an isolated Flask application configured for testing."""
    application = create_app("testing")
    with application.app_context():
        db.create_all()
        seed_services()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    """Provide a Flask test client."""
    return app.test_client()


@pytest.fixture()
def customer_user(app):
    """Create and persist a verified customer user for testing."""
    user = User(
        full_name="Ananya Sen",
        email="ananya@example.com",
        phone="+91 98300 11111",
        role=User.ROLE_CUSTOMER,
        is_active=True,
    )
    user.set_password("CustomerPass123!")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture()
def second_customer_user(app):
    """Create a second customer user to verify ownership isolation."""
    user = User(
        full_name="Rohan Das",
        email="rohan@example.com",
        phone="+91 98300 22222",
        role=User.ROLE_CUSTOMER,
        is_active=True,
    )
    user.set_password("SecondPass123!")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture()
def admin_user(app):
    """Create a verified administrator user for testing."""
    admin = User(
        full_name="Studio Admin",
        email="admin@dreamspaceinteriors.in",
        phone="+91 33 4012 8890",
        role=User.ROLE_ADMIN,
        is_active=True,
    )
    admin.set_password("AdminStrongPass123!")
    db.session.add(admin)
    db.session.commit()
    return admin


def login_as(client, email: str, password: str):
    """Helper to sign in through the real login form with CSRF protection."""
    get_resp = client.get("/auth/login")
    token = extract_csrf_token(get_resp)
    return client.post(
        "/auth/login",
        data={
            "csrf_token": token,
            "email": email,
            "password": password,
        },
        follow_redirects=True,
    )
