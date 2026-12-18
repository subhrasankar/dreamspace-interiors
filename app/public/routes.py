from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import or_

from app.extensions import db
from app.models import Enquiry, Service
from app.public.forms import ContactForm

public_bp = Blueprint("public", __name__)


@public_bp.route("/")
def index():
    """Render the DreamSpace Interiors homepage with featured services."""
    featured_services = (
        Service.query.filter_by(is_active=True)
        .order_by(Service.id.asc())
        .limit(6)
        .all()
    )
    return render_template("public/index.html", featured_services=featured_services)


@public_bp.route("/about")
def about():
    """Render the About Us page detailing mission, vision, and design philosophy."""
    return render_template("public/about.html")


@public_bp.route("/services")
def services():
    """Display all active interior design services with optional keyword search."""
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
    all_services = query.order_by(Service.id.asc()).all()
    return render_template(
        "public/services.html",
        services=all_services,
        search_query=search_query,
    )


@public_bp.route("/services/<int:service_id>")
def service_detail(service_id: int):
    """Display detailed information for a specific interior design service."""
    query = Service.query.filter_by(id=service_id)
    if not (current_user.is_authenticated and current_user.is_admin):
        query = query.filter_by(is_active=True)
    service = query.first_or_404()

    related_services = (
        Service.query.filter(Service.is_active.is_(True), Service.id != service.id)
        .order_by(Service.id.asc())
        .limit(3)
        .all()
    )
    return render_template(
        "public/service_detail.html",
        service=service,
        related_services=related_services,
    )


@public_bp.route("/contact", methods=["GET", "POST"])
def contact():
    """Display and process the public contact & general enquiry form."""
    form = ContactForm()
    if request.method == "GET" and current_user.is_authenticated:
        form.name.data = current_user.full_name
        form.email.data = current_user.email
        form.phone.data = current_user.phone

    if form.validate_on_submit():
        enquiry = Enquiry(
            user_id=current_user.id if current_user.is_authenticated else None,
            contact_name=form.name.data.strip(),
            contact_email=form.email.data.strip().lower(),
            contact_phone=form.phone.data.strip(),
            subject=form.subject.data.strip(),
            message=form.message.data.strip(),
            status=Enquiry.STATUS_NEW,
        )
        db.session.add(enquiry)
        db.session.commit()
        flash(
            "Thank you for contacting DreamSpace Interiors. Your enquiry has been recorded and our design team will respond shortly.",
            "success",
        )
        return redirect(url_for("public.contact"))

    return render_template("public/contact.html", form=form)
