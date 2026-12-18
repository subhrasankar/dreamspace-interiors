import os
import uuid
from datetime import datetime

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from sqlalchemy import or_
from werkzeug.utils import secure_filename

from app.admin.forms import AppointmentStatusForm, EnquiryResponseForm, ServiceForm
from app.decorators import admin_required
from app.extensions import db
from app.models import Appointment, Enquiry, Service, User

admin_bp = Blueprint("admin", __name__)


def _save_uploaded_image(file_storage) -> str | None:
    """Safely persist an uploaded image file and return its static URL path."""
    if not file_storage or not file_storage.filename:
        return None
    filename = secure_filename(file_storage.filename)
    _, ext = os.path.splitext(filename.lower())
    if ext not in current_app.config["ALLOWED_IMAGE_EXTENSIONS"]:
        return None
    unique_name = f"{uuid.uuid4().hex}{ext}"
    save_path = os.path.join(current_app.config["UPLOAD_FOLDER"], unique_name)
    file_storage.save(save_path)
    return f"/static/uploads/{unique_name}"


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    """Render administrator overview with live database counts and recent activity."""
    total_customers = User.query.filter_by(role=User.ROLE_CUSTOMER).count()
    total_services = Service.query.count()
    active_services = Service.query.filter_by(is_active=True).count()
    total_enquiries = Enquiry.query.count()
    open_enquiries = Enquiry.query.filter(
        Enquiry.status.in_([Enquiry.STATUS_NEW, Enquiry.STATUS_IN_PROGRESS])
    ).count()

    total_appointments = Appointment.query.count()
    pending_appointments = Appointment.query.filter_by(
        status=Appointment.STATUS_PENDING
    ).count()
    confirmed_appointments = Appointment.query.filter_by(
        status=Appointment.STATUS_CONFIRMED
    ).count()
    completed_appointments = Appointment.query.filter_by(
        status=Appointment.STATUS_COMPLETED
    ).count()
    rejected_appointments = Appointment.query.filter_by(
        status=Appointment.STATUS_REJECTED
    ).count()
    cancelled_appointments = Appointment.query.filter_by(
        status=Appointment.STATUS_CANCELLED
    ).count()

    recent_bookings = (
        Appointment.query.order_by(Appointment.created_at.desc()).limit(6).all()
    )
    recent_enquiries = (
        Enquiry.query.order_by(Enquiry.created_at.desc()).limit(6).all()
    )

    return render_template(
        "admin/dashboard.html",
        total_customers=total_customers,
        total_services=total_services,
        active_services=active_services,
        total_enquiries=total_enquiries,
        open_enquiries=open_enquiries,
        total_appointments=total_appointments,
        pending_appointments=pending_appointments,
        confirmed_appointments=confirmed_appointments,
        completed_appointments=completed_appointments,
        rejected_appointments=rejected_appointments,
        cancelled_appointments=cancelled_appointments,
        recent_bookings=recent_bookings,
        recent_enquiries=recent_enquiries,
    )


# ---------------------------------------------------------------------------
# Service Management (Full CRUD with safe historical protection)
# ---------------------------------------------------------------------------


@admin_bp.route("/services")
@admin_required
def services():
    """List and search all interior design services."""
    search_query = request.args.get("q", "").strip()
    status_filter = request.args.get("status", "").strip().lower()

    query = Service.query
    if search_query:
        pattern = f"%{search_query}%"
        query = query.filter(
            or_(
                Service.service_name.ilike(pattern),
                Service.short_description.ilike(pattern),
                Service.description.ilike(pattern),
            )
        )
    if status_filter == "active":
        query = query.filter_by(is_active=True)
    elif status_filter == "inactive":
        query = query.filter_by(is_active=False)

    all_services = query.order_by(Service.id.asc()).all()
    return render_template(
        "admin/services.html",
        services=all_services,
        search_query=search_query,
        status_filter=status_filter,
    )


@admin_bp.route("/services/create", methods=["GET", "POST"])
@admin_required
def create_service():
    """Create a new interior design service."""
    form = ServiceForm()
    if form.validate_on_submit():
        uploaded_path = _save_uploaded_image(form.image_file.data)
        image_url = (
            uploaded_path
            or (form.image_url.data or "").strip()
            or "/static/images/residential-interior.jpg"
        )
        service = Service(
            service_name=form.service_name.data.strip(),
            short_description=form.short_description.data.strip(),
            description=form.description.data.strip(),
            features=(form.features.data or "").strip(),
            price=form.price.data,
            consultation_info=form.consultation_info.data.strip(),
            image_url=image_url,
            is_active=form.is_active.data,
        )
        db.session.add(service)
        db.session.commit()
        flash(f"Service '{service.service_name}' has been created.", "success")
        return redirect(url_for("admin.services"))

    return render_template(
        "admin/service_form.html",
        form=form,
        page_title="Add New Service",
        service=None,
    )


@admin_bp.route("/services/<int:service_id>/edit", methods=["GET", "POST", "PUT"])
@admin_required
def edit_service(service_id: int):
    """Update an existing interior design service."""
    service = db.session.get(Service, service_id)
    if service is None:
        abort(404)

    form = ServiceForm(original_service_id=service.id, obj=service)
    if form.validate_on_submit():
        uploaded_path = _save_uploaded_image(form.image_file.data)
        service.service_name = form.service_name.data.strip()
        service.short_description = form.short_description.data.strip()
        service.description = form.description.data.strip()
        service.features = (form.features.data or "").strip()
        service.price = form.price.data
        service.consultation_info = form.consultation_info.data.strip()
        if uploaded_path:
            service.image_url = uploaded_path
        elif (form.image_url.data or "").strip():
            service.image_url = form.image_url.data.strip()
        service.is_active = form.is_active.data
        db.session.commit()
        flash(f"Service '{service.service_name}' has been updated.", "success")
        return redirect(url_for("admin.services"))

    return render_template(
        "admin/service_form.html",
        form=form,
        page_title=f"Edit Service: {service.service_name}",
        service=service,
    )


@admin_bp.route("/services/<int:service_id>/delete", methods=["POST", "DELETE"])
@admin_required
def delete_service(service_id: int):
    """Safely delete or archive a service without corrupting historical bookings."""
    service = db.session.get(Service, service_id)
    if service is None:
        abort(404)

    if service.appointments.count() > 0:
        service.is_active = False
        db.session.commit()
        flash(
            f"Service '{service.service_name}' has existing appointment records, so it was archived (deactivated) instead of permanently deleted to protect historical data.",
            "warning",
        )
    else:
        name = service.service_name
        db.session.delete(service)
        db.session.commit()
        flash(f"Service '{name}' has been permanently deleted.", "info")

    return redirect(url_for("admin.services"))


# ---------------------------------------------------------------------------
# Customer Management
# ---------------------------------------------------------------------------


@admin_bp.route("/customers")
@admin_required
def customers():
    """Search and view all registered customer accounts."""
    search_query = request.args.get("q", "").strip()
    query = User.query.filter_by(role=User.ROLE_CUSTOMER)
    if search_query:
        pattern = f"%{search_query}%"
        query = query.filter(
            or_(
                User.full_name.ilike(pattern),
                User.email.ilike(pattern),
                User.phone.ilike(pattern),
            )
        )
    customer_list = query.order_by(User.created_at.desc()).all()
    return render_template(
        "admin/customers.html",
        customers=customer_list,
        search_query=search_query,
    )


@admin_bp.route("/customers/<int:customer_id>")
@admin_required
def customer_detail(customer_id: int):
    """Inspect a customer's profile summary, bookings, and enquiries (no password exposure)."""
    customer = User.query.filter_by(id=customer_id, role=User.ROLE_CUSTOMER).first()
    if customer is None:
        abort(404)

    appointments = customer.appointments.order_by(
        Appointment.appointment_date.desc(), Appointment.created_at.desc()
    ).all()
    enquiries = customer.enquiries.order_by(Enquiry.created_at.desc()).all()

    return render_template(
        "admin/customer_detail.html",
        customer=customer,
        appointments=appointments,
        enquiries=enquiries,
    )


# ---------------------------------------------------------------------------
# Enquiry Management
# ---------------------------------------------------------------------------


@admin_bp.route("/enquiries")
@admin_required
def enquiries():
    """List, search, and filter all customer and contact enquiries."""
    search_query = request.args.get("q", "").strip()
    status_filter = request.args.get("status", "").strip()

    query = Enquiry.query.outerjoin(User, Enquiry.user_id == User.id)
    if search_query:
        pattern = f"%{search_query}%"
        query = query.filter(
            or_(
                Enquiry.subject.ilike(pattern),
                Enquiry.message.ilike(pattern),
                Enquiry.contact_name.ilike(pattern),
                Enquiry.contact_email.ilike(pattern),
                User.full_name.ilike(pattern),
                User.email.ilike(pattern),
            )
        )
    if status_filter in Enquiry.VALID_STATUSES:
        query = query.filter(Enquiry.status == status_filter)

    enquiry_list = query.order_by(Enquiry.created_at.desc()).all()
    return render_template(
        "admin/enquiries.html",
        enquiries=enquiry_list,
        search_query=search_query,
        status_filter=status_filter,
        valid_statuses=Enquiry.VALID_STATUSES,
    )


@admin_bp.route("/enquiries/<int:enquiry_id>", methods=["GET", "POST"])
@admin_required
def enquiry_detail(enquiry_id: int):
    """View an enquiry, update its status, and record an official admin response."""
    enquiry = db.session.get(Enquiry, enquiry_id)
    if enquiry is None:
        abort(404)

    form = EnquiryResponseForm(obj=enquiry)
    if form.validate_on_submit():
        response_text = (form.admin_response.data or "").strip()
        selected_status = form.status.data
        if response_text and selected_status == Enquiry.STATUS_NEW:
            selected_status = Enquiry.STATUS_RESPONDED

        enquiry.status = selected_status
        enquiry.admin_response = response_text or None
        db.session.commit()
        flash(f"Enquiry #{enquiry.id} updated to '{enquiry.status}'.", "success")
        return redirect(url_for("admin.enquiry_detail", enquiry_id=enquiry.id))

    return render_template(
        "admin/enquiry_detail.html",
        enquiry=enquiry,
        form=form,
    )


# ---------------------------------------------------------------------------
# Appointment Management
# ---------------------------------------------------------------------------


@admin_bp.route("/appointments")
@admin_required
def appointments():
    """Search and filter all appointment bookings."""
    search_query = request.args.get("q", "").strip()
    status_filter = request.args.get("status", "").strip().upper()
    date_filter = request.args.get("date", "").strip()

    query = Appointment.query.join(User).join(Service)
    if search_query:
        pattern = f"%{search_query}%"
        query = query.filter(
            or_(
                User.full_name.ilike(pattern),
                User.email.ilike(pattern),
                Service.service_name.ilike(pattern),
                Appointment.phone.ilike(pattern),
            )
        )
    if status_filter in Appointment.VALID_STATUSES:
        query = query.filter(Appointment.status == status_filter)
    if date_filter:
        try:
            parsed_date = datetime.strptime(date_filter, "%Y-%m-%d").date()
            query = query.filter(Appointment.appointment_date == parsed_date)
        except ValueError:
            flash("Invalid date filter ignored; expected YYYY-MM-DD.", "warning")
            date_filter = ""

    appointment_list = query.order_by(
        Appointment.appointment_date.desc(), Appointment.created_at.desc()
    ).all()
    return render_template(
        "admin/appointments.html",
        appointments=appointment_list,
        search_query=search_query,
        status_filter=status_filter,
        date_filter=date_filter,
        valid_statuses=Appointment.VALID_STATUSES,
    )


@admin_bp.route("/appointments/<int:appointment_id>")
@admin_required
def appointment_detail(appointment_id: int):
    """View detailed information for a specific appointment and update form."""
    appointment = db.session.get(Appointment, appointment_id)
    if appointment is None:
        abort(404)
    form = AppointmentStatusForm(obj=appointment)
    return render_template(
        "admin/appointment_detail.html",
        appointment=appointment,
        form=form,
    )


@admin_bp.route("/appointments/<int:appointment_id>/status", methods=["POST"])
@admin_required
def update_appointment_status(appointment_id: int):
    """Confirm, reject, complete, or cancel an appointment booking."""
    appointment = db.session.get(Appointment, appointment_id)
    if appointment is None:
        abort(404)

    # Support both quick-action buttons (status field) and full AppointmentStatusForm
    requested_status = (request.form.get("status") or "").strip().upper()
    if requested_status not in Appointment.VALID_STATUSES:
        flash("Invalid appointment status requested.", "danger")
        return redirect(url_for("admin.appointment_detail", appointment_id=appointment.id))

    if requested_status in Appointment.ACTIVE_SLOT_STATUSES:
        if Appointment.is_slot_taken(
            appointment.appointment_date,
            appointment.appointment_time,
            exclude_id=appointment.id,
        ):
            flash(
                "Another active booking already occupies this consultation date and time slot.",
                "danger",
            )
            return redirect(url_for("admin.appointment_detail", appointment_id=appointment.id))

    appointment.status = requested_status
    if "admin_notes" in request.form:
        appointment.admin_notes = (request.form.get("admin_notes") or "").strip() or None

    db.session.commit()
    flash(f"Appointment #{appointment.id} status updated to {appointment.status}.", "success")

    next_url = request.form.get("next")
    if next_url and next_url.startswith("/admin"):
        return redirect(next_url)
    return redirect(url_for("admin.appointment_detail", appointment_id=appointment.id))
