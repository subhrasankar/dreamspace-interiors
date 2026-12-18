from datetime import date, timedelta
from decimal import Decimal

from app.extensions import db
from app.models import Appointment, Enquiry, Service, User
from config import _normalize_database_url
from tests.conftest import extract_csrf_token, login_as


# ---------------------------------------------------------------------------
# Database & Configuration Tests (Scenario 28)
# ---------------------------------------------------------------------------


def test_database_connectivity_and_seeded_services(app):
    """Verify relational database connection and the 7 seeded services."""
    services = Service.query.order_by(Service.id.asc()).all()
    assert len(services) == 7
    names = {s.service_name for s in services}
    assert "Residential Interior Design" in names
    assert "Modular Kitchen Design" in names
    assert "Space Planning and Consultation" in names


def test_postgres_url_normalization():
    """Verify Render-style postgres:// and postgresql:// URL normalization."""
    assert _normalize_database_url("postgres://user:pass@host:5432/db").startswith(
        "postgresql+psycopg://"
    )
    assert _normalize_database_url("postgresql://user:pass@host:5432/db").startswith(
        "postgresql+psycopg://"
    )
    assert _normalize_database_url(None).startswith("sqlite:///")


def test_production_config_requires_secret_and_postgres(monkeypatch):
    """Verify ProductionConfig blocks missing SECRET_KEY or ephemeral SQLite."""
    import pytest
    from app import create_app

    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app("production")

    monkeypatch.setenv("SECRET_KEY", "strong-random-production-secret-123")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///ephemeral.db")
    with pytest.raises(RuntimeError, match="PostgreSQL"):
        create_app("production")

    monkeypatch.setenv("DATABASE_URL", "postgres://user:pass@db.example.com:5432/dreamspace")
    prod_app = create_app("production")
    assert prod_app.config["SQLALCHEMY_DATABASE_URI"].startswith("postgresql+psycopg://")
    assert prod_app.config["SESSION_COOKIE_SECURE"] is True

    # Simulate Render boot where SECRET_KEY is already in os.environ before config import
    import importlib
    import config

    importlib.reload(config)
    config.ProductionConfig.apply_and_validate(prod_app)
    assert prod_app.config["SECRET_KEY"] == "strong-random-production-secret-123"


# ---------------------------------------------------------------------------
# Authentication Tests (Scenarios 1 - 5, 15, 29)
# ---------------------------------------------------------------------------


def test_customer_registration_valid_and_duplicate_email(client, app):
    """Scenarios 1 & 2: Valid customer registration succeeds; duplicate email fails."""
    page = client.get("/auth/register")
    assert page.status_code == 200
    token = extract_csrf_token(page)

    resp = client.post(
        "/auth/register",
        data={
            "csrf_token": token,
            "full_name": "Priya Ghosh",
            "email": "Priya.Ghosh@example.com",
            "phone": "+91 98301 55555",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "Your DreamSpace account has been created" in resp.get_data(as_text=True)

    user = User.query.filter_by(email="priya.ghosh@example.com").first()
    assert user is not None
    assert user.role == User.ROLE_CUSTOMER
    assert user.password_hash != "Password123!"
    assert user.check_password("Password123!")

    # Scenario 2: Duplicate email registration rejected
    page2 = client.get("/auth/register")
    token2 = extract_csrf_token(page2)
    dup_resp = client.post(
        "/auth/register",
        data={
            "csrf_token": token2,
            "full_name": "Priya Duplicate",
            "email": "priya.ghosh@example.com",
            "phone": "+91 98301 66666",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
        follow_redirects=True,
    )
    assert "already exists" in dup_resp.get_data(as_text=True)
    assert User.query.filter_by(email="priya.ghosh@example.com").count() == 1


def test_registration_form_validation_and_csrf_protection(client):
    """Scenario 29: Missing CSRF returns 400; mismatched password fails validation."""
    no_csrf = client.post(
        "/auth/register",
        data={
            "full_name": "Test",
            "email": "bad@example.com",
            "phone": "+91 98300 00000",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    assert no_csrf.status_code == 400

    page = client.get("/auth/register")
    token = extract_csrf_token(page)
    mismatch = client.post(
        "/auth/register",
        data={
            "csrf_token": token,
            "full_name": "Mismatch User",
            "email": "mismatch@example.com",
            "phone": "+91 98300 00001",
            "password": "Password123!",
            "confirm_password": "DifferentPassword!",
        },
    )
    assert "Passwords must match" in mismatch.get_data(as_text=True)


def test_customer_login_valid_invalid_and_logout(client, customer_user):
    """Scenarios 3, 4, 5: Valid login, bad password rejection, and secure logout."""
    # Scenario 4: Wrong password
    page = client.get("/auth/login")
    token = extract_csrf_token(page)
    bad_login = client.post(
        "/auth/login",
        data={
            "csrf_token": token,
            "email": customer_user.email,
            "password": "WrongPassword!",
        },
    )
    assert bad_login.status_code == 401
    assert "Invalid email address or password" in bad_login.get_data(as_text=True)

    # Scenario 3: Valid login redirects to customer dashboard
    good_login = login_as(client, customer_user.email, "CustomerPass123!")
    assert good_login.status_code == 200
    assert "Hello, Ananya Sen" in good_login.get_data(as_text=True)

    # Scenario 5: Logout invalidates session
    logout_token = extract_csrf_token(good_login)
    logout_resp = client.post(
        "/auth/logout",
        data={"csrf_token": logout_token},
        follow_redirects=True,
    )
    assert "signed out securely" in logout_resp.get_data(as_text=True)

    # Accessing protected dashboard after logout redirects to login
    protected = client.get("/customer/dashboard", follow_redirects=False)
    assert protected.status_code == 302
    assert "/auth/login" in protected.headers["Location"]


# ---------------------------------------------------------------------------
# Public Website Tests (Scenarios 6, 7, 8, 30)
# ---------------------------------------------------------------------------


def test_public_pages_services_and_responsive_semantics(client):
    """Scenarios 6, 7, 30: Homepage, About, Services, Service Detail, semantic HTML5."""
    home = client.get("/")
    assert home.status_code == 200
    home_html = home.get_data(as_text=True)
    for tag in ("<header", "<nav", "<main", "<section", "<footer", 'name="viewport"'):
        assert tag in home_html
    assert "DreamSpace" in home_html

    about = client.get("/about")
    assert about.status_code == 200
    assert "Our Mission" in about.get_data(as_text=True)

    services_page = client.get("/services")
    assert services_page.status_code == 200
    assert "Modular Kitchen Design" in services_page.get_data(as_text=True)

    kitchen = Service.query.filter_by(service_name="Modular Kitchen Design").first()
    detail = client.get(f"/services/{kitchen.id}")
    assert detail.status_code == 200
    detail_html = detail.get_data(as_text=True)
    assert "Modular Kitchen Design" in detail_html
    assert "What Is Included" in detail_html


def test_public_contact_enquiry_submission(client):
    """Scenario 8: Public contact page submits and stores an enquiry in database."""
    page = client.get("/contact")
    assert page.status_code == 200
    token = extract_csrf_token(page)

    resp = client.post(
        "/contact",
        data={
            "csrf_token": token,
            "name": "Sourav Roy",
            "email": "sourav@example.com",
            "phone": "+91 98302 44444",
            "subject": "Duplex Living Room Consultation",
            "message": "Looking for full living room interior design in Ballygunge.",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "Your enquiry has been recorded" in resp.get_data(as_text=True)

    enquiry = Enquiry.query.filter_by(subject="Duplex Living Room Consultation").first()
    assert enquiry is not None
    assert enquiry.status == Enquiry.STATUS_NEW
    assert enquiry.customer_email == "sourav@example.com"


# ---------------------------------------------------------------------------
# Customer Dashboard, Booking & Isolation Tests (Scenarios 9-14, 26, 27)
# ---------------------------------------------------------------------------


def test_appointment_booking_validation_and_conflict_prevention(
    client, customer_user, second_customer_user
):
    """Scenarios 9, 10, 11, 12: Valid booking, past-date rejection, slot conflict block, history."""
    service = Service.query.first()
    future_date = (date.today() + timedelta(days=5)).isoformat()
    past_date = (date.today() - timedelta(days=2)).isoformat()

    login_as(client, customer_user.email, "CustomerPass123!")

    # Scenario 10: Past appointment date rejected
    book_page = client.get("/customer/book")
    token = extract_csrf_token(book_page)
    past_resp = client.post(
        "/customer/book",
        data={
            "csrf_token": token,
            "customer_name": customer_user.full_name,
            "service_id": service.id,
            "appointment_date": past_date,
            "appointment_time": "10:00 AM",
            "phone": customer_user.phone,
            "requirements": "Test past date",
        },
    )
    assert "cannot be in the past" in past_resp.get_data(as_text=True)
    assert Appointment.query.count() == 0

    # Scenario 9: Valid booking succeeds with PENDING status
    token2 = extract_csrf_token(past_resp)
    ok_resp = client.post(
        "/customer/book",
        data={
            "csrf_token": token2,
            "customer_name": customer_user.full_name,
            "service_id": service.id,
            "appointment_date": future_date,
            "appointment_time": "10:00 AM",
            "phone": customer_user.phone,
            "requirements": "3BHK Salt Lake residential layout review",
        },
        follow_redirects=True,
    )
    assert ok_resp.status_code == 200
    assert "PENDING" in ok_resp.get_data(as_text=True)
    assert Appointment.query.count() == 1

    # Scenario 12: Customer appointment history displays booking
    history = client.get("/customer/appointments")
    assert service.service_name in history.get_data(as_text=True)

    # Logout and login as second customer to test Scenario 11 (slot conflict)
    logout_resp = client.post(
        "/auth/logout",
        data={"csrf_token": extract_csrf_token(history)},
        follow_redirects=True,
    )
    assert logout_resp.status_code == 200

    login_as(client, second_customer_user.email, "SecondPass123!")
    book_page2 = client.get("/customer/book")
    token3 = extract_csrf_token(book_page2)
    conflict_resp = client.post(
        "/customer/book",
        data={
            "csrf_token": token3,
            "customer_name": second_customer_user.full_name,
            "service_id": service.id,
            "appointment_date": future_date,
            "appointment_time": "10:00 AM",
            "phone": second_customer_user.phone,
            "requirements": "Trying same slot",
        },
    )
    assert "already reserved" in conflict_resp.get_data(as_text=True)
    assert Appointment.query.count() == 1


def test_customer_enquiry_history_and_profile_update(client, customer_user):
    """Scenarios 13 & 14: Customer enquiry submission/history & profile/password update."""
    login_as(client, customer_user.email, "CustomerPass123!")

    # Scenario 13: Customer enquiry submission and viewing
    enq_page = client.get("/customer/enquiries")
    token = extract_csrf_token(enq_page)
    enq_resp = client.post(
        "/customer/enquiries",
        data={
            "csrf_token": token,
            "subject": "Wardrobe Finish Options",
            "message": "Do you offer fluted oak veneer wardrobes for humid climates?",
        },
        follow_redirects=True,
    )
    assert "Wardrobe Finish Options" in enq_resp.get_data(as_text=True)

    # Scenario 14: Profile update
    prof_page = client.get("/customer/profile")
    prof_token = extract_csrf_token(prof_page)
    prof_resp = client.post(
        "/customer/profile",
        data={
            "profile-csrf_token": prof_token,
            "profile-full_name": "Ananya Sen Gupta",
            "profile-email": "ananya.gupta@example.com",
            "profile-phone": "+91 98300 99999",
        },
        follow_redirects=True,
    )
    assert "Your profile information has been updated" in prof_resp.get_data(as_text=True)
    updated_user = db.session.get(User, customer_user.id)
    assert updated_user.full_name == "Ananya Sen Gupta"
    assert updated_user.email == "ananya.gupta@example.com"

    # Password change: reject wrong current password, accept valid current password
    bad_pwd_token = extract_csrf_token(prof_resp)
    bad_pwd_resp = client.post(
        "/customer/profile/password",
        data={
            "password-csrf_token": bad_pwd_token,
            "password-current_password": "WrongPassword!",
            "password-new_password": "NewCustomerPass123!",
            "password-confirm_new_password": "NewCustomerPass123!",
        },
        follow_redirects=True,
    )
    assert "current password is incorrect" in bad_pwd_resp.get_data(as_text=True)

    good_pwd_token = extract_csrf_token(bad_pwd_resp)
    good_pwd_resp = client.post(
        "/customer/profile/password",
        data={
            "password-csrf_token": good_pwd_token,
            "password-current_password": "CustomerPass123!",
            "password-new_password": "NewCustomerPass123!",
            "password-confirm_new_password": "NewCustomerPass123!",
        },
        follow_redirects=True,
    )
    assert "password has been updated securely" in good_pwd_resp.get_data(as_text=True)
    assert db.session.get(User, customer_user.id).check_password("NewCustomerPass123!")


def test_customer_cannot_access_admin_or_other_customers_data(
    client, customer_user, second_customer_user
):
    """Scenarios 26 & 27: Strict RBAC & ownership isolation via URL manipulation."""
    service = Service.query.first()
    appt = Appointment(
        user_id=second_customer_user.id,
        service_id=service.id,
        appointment_date=date.today() + timedelta(days=4),
        appointment_time="02:00 PM",
        phone=second_customer_user.phone,
        requirements="Private client details",
        status=Appointment.STATUS_PENDING,
    )
    enq = Enquiry(
        user_id=second_customer_user.id,
        contact_name=second_customer_user.full_name,
        contact_email=second_customer_user.email,
        contact_phone=second_customer_user.phone,
        subject="Private Enquiry",
        message="Confidential budget info",
        status=Enquiry.STATUS_NEW,
    )
    db.session.add_all([appt, enq])
    db.session.commit()

    login_as(client, customer_user.email, "CustomerPass123!")

    # Scenario 26: Customer blocked from admin pages
    for admin_path in ("/admin/dashboard", "/admin/services", "/admin/customers", "/admin/appointments"):
        assert client.get(admin_path).status_code == 403

    # Scenario 27: Customer blocked from another customer's appointment & enquiry
    assert client.get(f"/customer/appointments/{appt.id}").status_code == 403
    assert client.get(f"/customer/enquiries/{enq.id}").status_code == 403

    dash_page = client.get("/customer/dashboard")
    csrf = extract_csrf_token(dash_page)
    cancel_attempt = client.post(
        f"/customer/appointments/{appt.id}/cancel",
        data={"csrf_token": csrf},
    )
    assert cancel_attempt.status_code == 403
    assert db.session.get(Appointment, appt.id).status == Appointment.STATUS_PENDING


# ---------------------------------------------------------------------------
# Administrator Dashboard, RBAC & Full CRUD Tests (Scenarios 15 - 25)
# ---------------------------------------------------------------------------


def test_admin_access_control_and_service_crud(client, admin_user, customer_user):
    """Scenarios 15, 16, 17, 18, 19, 20: Admin login, RBAC, and Service CRUD."""
    # Scenario 16: Unauthenticated access redirects to login
    assert client.get("/admin/dashboard").status_code == 302

    # Scenario 15: Admin login lands on admin dashboard
    dash = login_as(client, admin_user.email, "AdminStrongPass123!")
    assert dash.status_code == 200
    assert "Administrator Dashboard" in dash.get_data(as_text=True)

    # Scenario 17: Add service
    create_page = client.get("/admin/services/create")
    token = extract_csrf_token(create_page)
    add_resp = client.post(
        "/admin/services/create",
        data={
            "csrf_token": token,
            "service_name": "Kids Bedroom Styling",
            "short_description": "Playful, safe ergonomic bedrooms for growing children.",
            "description": "Custom study desks, rounded edge joinery, and bright modular storage.",
            "features": "Custom bunk beds\nStudy zones",
            "price": "85000.00",
            "consultation_info": "Includes room safety & storage plan",
            "image_url": "/static/images/bedroom-interior.jpg",
            "is_active": "y",
        },
        follow_redirects=True,
    )
    assert "has been created" in add_resp.get_data(as_text=True)

    created_svc = Service.query.filter_by(service_name="Kids Bedroom Styling").first()
    assert created_svc is not None

    # Scenario 18: View & search services
    list_resp = client.get("/admin/services?q=Kids")
    assert "Kids Bedroom Styling" in list_resp.get_data(as_text=True)

    # Scenario 19: Update service
    edit_page = client.get(f"/admin/services/{created_svc.id}/edit")
    edit_token = extract_csrf_token(edit_page)
    upd_resp = client.post(
        f"/admin/services/{created_svc.id}/edit",
        data={
            "csrf_token": edit_token,
            "service_name": "Kids & Teen Bedroom Styling",
            "short_description": "Playful, safe ergonomic bedrooms for children and teens.",
            "description": "Updated description with study zones and convertible storage.",
            "features": "Study zones\nModular wardrobes",
            "price": "92000.00",
            "consultation_info": "Includes room safety & storage plan",
            "image_url": "/static/images/bedroom-interior.jpg",
            "is_active": "y",
        },
        follow_redirects=True,
    )
    assert "has been updated" in upd_resp.get_data(as_text=True)
    assert db.session.get(Service, created_svc.id).price == Decimal("92000.00")

    # Scenario 20a: Delete unused service permanently
    del_token = extract_csrf_token(upd_resp)
    del_resp = client.post(
        f"/admin/services/{created_svc.id}/delete",
        data={"csrf_token": del_token},
        follow_redirects=True,
    )
    assert "permanently deleted" in del_resp.get_data(as_text=True)
    assert db.session.get(Service, created_svc.id) is None

    # Scenario 20b: Safe delete protects service with historical appointments via soft-archive
    residential = Service.query.filter_by(service_name="Residential Interior Design").first()
    appt = Appointment(
        user_id=customer_user.id,
        service_id=residential.id,
        appointment_date=date.today() + timedelta(days=3),
        appointment_time="11:30 AM",
        phone=customer_user.phone,
        status=Appointment.STATUS_PENDING,
    )
    db.session.add(appt)
    db.session.commit()

    soft_del_token = extract_csrf_token(del_resp)
    soft_del_resp = client.post(
        f"/admin/services/{residential.id}/delete",
        data={"csrf_token": soft_del_token},
        follow_redirects=True,
    )
    assert "archived (deactivated)" in soft_del_resp.get_data(as_text=True)
    archived_svc = db.session.get(Service, residential.id)
    assert archived_svc is not None
    assert archived_svc.is_active is False


def test_admin_customers_enquiries_and_appointments_workflow(
    client, admin_user, customer_user
):
    """Scenarios 21, 22, 23, 24, 25: Customer view, enquiry response, confirm/reject bookings."""
    service = Service.query.first()
    appt1 = Appointment(
        user_id=customer_user.id,
        service_id=service.id,
        appointment_date=date.today() + timedelta(days=6),
        appointment_time="03:30 PM",
        phone=customer_user.phone,
        status=Appointment.STATUS_PENDING,
    )
    appt2 = Appointment(
        user_id=customer_user.id,
        service_id=service.id,
        appointment_date=date.today() + timedelta(days=7),
        appointment_time="05:00 PM",
        phone=customer_user.phone,
        status=Appointment.STATUS_PENDING,
    )
    enquiry = Enquiry(
        user_id=customer_user.id,
        contact_name=customer_user.full_name,
        contact_email=customer_user.email,
        contact_phone=customer_user.phone,
        subject="Kitchen Turnkey Timeline",
        message="How many weeks does modular kitchen execution take?",
        status=Enquiry.STATUS_NEW,
    )
    db.session.add_all([appt1, appt2, enquiry])
    db.session.commit()

    login_as(client, admin_user.email, "AdminStrongPass123!")

    # Scenario 21: View customers without exposing password hashes
    cust_list = client.get("/admin/customers?q=Ananya")
    assert "Ananya Sen" in cust_list.get_data(as_text=True)
    cust_detail = client.get(f"/admin/customers/{customer_user.id}")
    detail_html = cust_detail.get_data(as_text=True)
    assert "Ananya Sen" in detail_html
    assert customer_user.password_hash not in detail_html

    # Scenarios 22 & 23: Update enquiry status & send admin response
    enq_page = client.get(f"/admin/enquiries/{enquiry.id}")
    enq_token = extract_csrf_token(enq_page)
    enq_update = client.post(
        f"/admin/enquiries/{enquiry.id}",
        data={
            "csrf_token": enq_token,
            "status": Enquiry.STATUS_RESPONDED,
            "admin_response": "Typical modular kitchen installation takes 4 to 6 weeks post design sign-off.",
        },
        follow_redirects=True,
    )
    assert "Responded" in enq_update.get_data(as_text=True)
    updated_enq = db.session.get(Enquiry, enquiry.id)
    assert updated_enq.status == Enquiry.STATUS_RESPONDED
    assert "4 to 6 weeks" in updated_enq.admin_response

    # Scenario 24: Confirm appointment 1
    appt1_page = client.get(f"/admin/appointments/{appt1.id}")
    appt1_token = extract_csrf_token(appt1_page)
    confirm_resp = client.post(
        f"/admin/appointments/{appt1.id}/status",
        data={
            "csrf_token": appt1_token,
            "status": Appointment.STATUS_CONFIRMED,
            "admin_notes": "Confirmed with Senior Architect Soumya.",
        },
        follow_redirects=True,
    )
    assert "CONFIRMED" in confirm_resp.get_data(as_text=True)
    assert db.session.get(Appointment, appt1.id).status == Appointment.STATUS_CONFIRMED

    # Scenario 25: Reject appointment 2
    appt2_page = client.get(f"/admin/appointments/{appt2.id}")
    appt2_token = extract_csrf_token(appt2_page)
    reject_resp = client.post(
        f"/admin/appointments/{appt2.id}/status",
        data={
            "csrf_token": appt2_token,
            "status": Appointment.STATUS_REJECTED,
            "admin_notes": "Studio closed for public holiday.",
        },
        follow_redirects=True,
    )
    assert "REJECTED" in reject_resp.get_data(as_text=True)
    assert db.session.get(Appointment, appt2.id).status == Appointment.STATUS_REJECTED

    # Mark appointment 1 as COMPLETED and verify rejected slot is freed
    comp_token = extract_csrf_token(confirm_resp)
    comp_resp = client.post(
        f"/admin/appointments/{appt1.id}/status",
        data={"csrf_token": comp_token, "status": Appointment.STATUS_COMPLETED},
        follow_redirects=True,
    )
    assert "COMPLETED" in comp_resp.get_data(as_text=True)
    assert db.session.get(Appointment, appt1.id).status == Appointment.STATUS_COMPLETED
    assert not Appointment.is_slot_taken(appt2.appointment_date, appt2.appointment_time)
