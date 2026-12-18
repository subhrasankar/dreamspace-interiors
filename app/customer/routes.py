from datetime import date

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from app.customer.forms import (
    AppointmentBookingForm,
    ChangePasswordForm,
    CustomerEnquiryForm,
    ProfileUpdateForm,
)
from app.decorators import customer_required
from app.extensions import db
from app.models import Appointment, Enquiry, Service

customer_bp = Blueprint("customer", __name__)


@customer_bp.route("/dashboard")
@customer_required
def dashboard():
    """Display the customer's personal overview with live database statistics."""
    total_appointments = current_user.appointments.count()
    pending_appointments = current_user.appointments.filter_by(
        status=Appointment.STATUS_PENDING
    ).count()
    confirmed_appointments = current_user.appointments.filter_by(
        status=Appointment.STATUS_CONFIRMED
    ).count()
    total_enquiries = current_user.enquiries.count()

    recent_appointments = (
        current_user.appointments.order_by(Appointment.created_at.desc()).limit(5).all()
    )
    recent_enquiries = (
        current_user.enquiries.order_by(Enquiry.created_at.desc()).limit(3).all()
    )

    return render_template(
        "customer/dashboard.html",
        total_appointments=total_appointments,
        pending_appointments=pending_appointments,
        confirmed_appointments=confirmed_appointments,
        total_enquiries=total_enquiries,
        recent_appointments=recent_appointments,
        recent_enquiries=recent_enquiries,
    )


@customer_bp.route("/services")
@customer_required
def browse_services():
    """Browse active interior design services inside the customer portal."""
    search_query = request.args.get("q", "").strip()
    query = Service.query.filter_by(is_active=True)
    if search_query:
        pattern = f"%{search_query}%"
        query = query.filter(
            or_(
                Service.service_name.ilike(pattern),
                Service.short_description.ilike(pattern),
                Service.description.ilike(pattern),
            )
        )
    services = query.order_by(Service.id.asc()).all()
    return render_template(
        "customer/services.html",
        services=services,
        search_query=search_query,
    )


@customer_bp.route("/book", methods=["GET", "POST"])
@customer_required
def book_appointment():
    """Book a new interior design consultation with server-side conflict checks."""
    active_services = (
        Service.query.filter_by(is_active=True).order_by(Service.service_name.asc()).all()
    )
    form = AppointmentBookingForm()
    form.service_id.choices = [(svc.id, f"{svc.service_name} ({svc.formatted_price})") for svc in active_services]

    if request.method == "GET":
        form.customer_name.data = current_user.full_name
        form.phone.data = current_user.phone
        preselected_id = request.args.get("service_id", type=int)
        if preselected_id and any(s.id == preselected_id for s in active_services):
            form.service_id.data = preselected_id

    if form.validate_on_submit():
        selected_date = form.appointment_date.data
        selected_time = form.appointment_time.data

        if Appointment.is_slot_taken(selected_date, selected_time):
            flash(
                f"The consultation slot on {selected_date.strftime('%d %b %Y')} at {selected_time} is already reserved. Please select another time or date.",
                "danger",
            )
        else:
            appointment = Appointment(
                user_id=current_user.id,
                service_id=form.service_id.data,
                appointment_date=selected_date,
                appointment_time=selected_time,
                phone=form.phone.data.strip(),
                requirements=(form.requirements.data or "").strip(),
                status=Appointment.STATUS_PENDING,
            )
            try:
                db.session.add(appointment)
                db.session.commit()
                flash(
                    f"Appointment #{appointment.id} requested for {selected_date.strftime('%d %b %Y')} at {selected_time}. Current status: PENDING.",
                    "success",
                )
                return redirect(url_for("customer.appointments"))
            except IntegrityError:
                db.session.rollback()
                flash(
                    "That consultation slot was just booked. Please pick another date or time slot.",
                    "danger",
                )

    # Provide upcoming occupied slots for client-side UX enhancement
    upcoming_taken = (
        Appointment.query.filter(
            Appointment.appointment_date >= date.today(),
            Appointment.status.in_(Appointment.ACTIVE_SLOT_STATUSES),
        )
        .with_entities(Appointment.appointment_date, Appointment.appointment_time)
        .all()
    )
    taken_slots_by_date: dict[str, list[str]] = {}
    for appt_date, appt_time in upcoming_taken:
        key = appt_date.isoformat()
        taken_slots_by_date.setdefault(key, []).append(appt_time)

    return render_template(
        "customer/book_appointment.html",
        form=form,
        active_services=active_services,
        taken_slots_by_date=taken_slots_by_date,
        min_date=date.today().isoformat(),
    )


@customer_bp.route("/appointments")
@customer_required
def appointments():
    """Display the authenticated customer's own appointment history."""
    status_filter = request.args.get("status", "").strip().upper()
    query = current_user.appointments
    if status_filter in Appointment.VALID_STATUSES:
        query = query.filter_by(status=status_filter)

    user_appointments = query.order_by(
        Appointment.appointment_date.desc(), Appointment.created_at.desc()
    ).all()
    return render_template(
        "customer/appointments.html",
        appointments=user_appointments,
        status_filter=status_filter,
        valid_statuses=Appointment.VALID_STATUSES,
    )


@customer_bp.route("/appointments/<int:appointment_id>")
@customer_required
def appointment_detail(appointment_id: int):
    """Display details for a single appointment owned by the current customer."""
    appointment = db.session.get(Appointment, appointment_id)
    if appointment is None:
        abort(404)
    if appointment.user_id != current_user.id:
        abort(403)
    return render_template("customer/appointment_detail.html", appointment=appointment)


@customer_bp.route("/appointments/<int:appointment_id>/cancel", methods=["POST"])
@customer_required
def cancel_appointment(appointment_id: int):
    """Allow a customer to cancel their own pending or confirmed appointment."""
    appointment = db.session.get(Appointment, appointment_id)
    if appointment is None:
        abort(404)
    if appointment.user_id != current_user.id:
        abort(403)

    if appointment.status not in (Appointment.STATUS_PENDING, Appointment.STATUS_CONFIRMED):
        flash("Only pending or confirmed appointments can be cancelled.", "warning")
    else:
        appointment.status = Appointment.STATUS_CANCELLED
        db.session.commit()
        flash(f"Appointment #{appointment.id} has been cancelled.", "info")

    return redirect(url_for("customer.appointments"))


@customer_bp.route("/enquiries", methods=["GET", "POST"])
@customer_required
def enquiries():
    """View customer enquiries and submit a new enquiry."""
    form = CustomerEnquiryForm()
    if form.validate_on_submit():
        enquiry = Enquiry(
            user_id=current_user.id,
            contact_name=current_user.full_name,
            contact_email=current_user.email,
            contact_phone=current_user.phone,
            subject=form.subject.data.strip(),
            message=form.message.data.strip(),
            status=Enquiry.STATUS_NEW,
        )
        db.session.add(enquiry)
        db.session.commit()
        flash("Your enquiry has been submitted to DreamSpace Interiors.", "success")
        return redirect(url_for("customer.enquiries"))

    user_enquiries = current_user.enquiries.order_by(Enquiry.created_at.desc()).all()
    return render_template(
        "customer/enquiries.html",
        enquiries=user_enquiries,
        form=form,
    )


@customer_bp.route("/enquiries/<int:enquiry_id>")
@customer_required
def enquiry_detail(enquiry_id: int):
    """Display full details and studio response for a customer's own enquiry."""
    enquiry = db.session.get(Enquiry, enquiry_id)
    if enquiry is None:
        abort(404)
    if enquiry.user_id != current_user.id:
        abort(403)
    return render_template("customer/enquiry_detail.html", enquiry=enquiry)


@customer_bp.route("/profile", methods=["GET", "POST"])
@customer_required
def profile():
    """View and update the customer's personal profile details."""
    profile_form = ProfileUpdateForm(prefix="profile")
    password_form = ChangePasswordForm(prefix="password")

    if request.method == "GET":
        profile_form.full_name.data = current_user.full_name
        profile_form.email.data = current_user.email
        profile_form.phone.data = current_user.phone

    if profile_form.validate_on_submit():
        current_user.full_name = profile_form.full_name.data.strip()
        current_user.email = profile_form.email.data.strip().lower()
        current_user.phone = profile_form.phone.data.strip()
        db.session.commit()
        flash("Your profile information has been updated.", "success")
        return redirect(url_for("customer.profile"))

    return render_template(
        "customer/profile.html",
        profile_form=profile_form,
        password_form=password_form,
    )


@customer_bp.route("/profile/password", methods=["POST"])
@customer_required
def change_password():
    """Verify current password and update the customer's password securely."""
    profile_form = ProfileUpdateForm(
        prefix="profile",
        full_name=current_user.full_name,
        email=current_user.email,
        phone=current_user.phone,
    )
    password_form = ChangePasswordForm(prefix="password")

    if password_form.validate_on_submit():
        if not current_user.check_password(password_form.current_password.data):
            flash("Your current password is incorrect.", "danger")
        else:
            current_user.set_password(password_form.new_password.data)
            db.session.commit()
            flash("Your password has been updated securely.", "success")
            return redirect(url_for("customer.profile"))

    return render_template(
        "customer/profile.html",
        profile_form=profile_form,
        password_form=password_form,
    )
