from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import (
    BooleanField,
    DecimalField,
    SelectField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import DataRequired, Length, NumberRange, Optional, ValidationError

from app.models import Appointment, Enquiry, Service


class ServiceForm(FlaskForm):
    """Administrator form for creating and editing interior design services."""

    service_name = StringField(
        "Service Name",
        validators=[
            DataRequired(message="Service name is required."),
            Length(min=3, max=150),
        ],
    )
    short_description = StringField(
        "Short Summary",
        validators=[
            DataRequired(message="A concise summary is required for service cards."),
            Length(min=10, max=280),
        ],
    )
    description = TextAreaField(
        "Full Description",
        validators=[
            DataRequired(message="Full service description is required."),
            Length(min=20, max=5000),
        ],
    )
    features = TextAreaField(
        "Key Deliverables / Features (one per line)",
        validators=[Optional(), Length(max=3000)],
    )
    price = DecimalField(
        "Starting Price (INR)",
        places=2,
        validators=[
            DataRequired(message="Please provide a starting price or consultation fee."),
            NumberRange(min=0, message="Price cannot be negative."),
        ],
    )
    consultation_info = StringField(
        "Consultation Information",
        validators=[
            DataRequired(message="Consultation info is required."),
            Length(min=5, max=200),
        ],
    )
    image_url = StringField(
        "Image URL or Static Path",
        validators=[Optional(), Length(max=500)],
    )
    image_file = FileField(
        "Or Upload Service Image (JPG, PNG, WEBP)",
        validators=[
            Optional(),
            FileAllowed(["jpg", "jpeg", "png", "webp"], "Only JPG, PNG, or WEBP images are allowed."),
        ],
    )
    is_active = BooleanField("Active (visible to customers)", default=True)
    submit = SubmitField("Save Service")

    def __init__(self, original_service_id: int | None = None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.original_service_id = original_service_id

    def validate_service_name(self, field):
        existing = Service.query.filter_by(service_name=field.data.strip()).first()
        if existing and existing.id != self.original_service_id:
            raise ValidationError("A service with this name already exists.")

    def validate_image_url(self, field):
        url = (field.data or "").strip()
        if url and not (
            url.startswith("http://")
            or url.startswith("https://")
            or url.startswith("/static/")
        ):
            raise ValidationError("Image URL must begin with http://, https://, or /static/.")


class EnquiryResponseForm(FlaskForm):
    """Administrator form to update enquiry status and record an official response."""

    status = SelectField(
        "Enquiry Status",
        choices=[(s, s) for s in Enquiry.VALID_STATUSES],
        validators=[DataRequired()],
    )
    admin_response = TextAreaField(
        "Administrator Response",
        validators=[Optional(), Length(max=4000)],
    )
    submit = SubmitField("Save Enquiry Update")


class AppointmentStatusForm(FlaskForm):
    """Administrator form for updating appointment status and studio notes."""

    status = SelectField(
        "Appointment Status",
        choices=[
            (Appointment.STATUS_PENDING, "Pending"),
            (Appointment.STATUS_CONFIRMED, "Confirmed"),
            (Appointment.STATUS_REJECTED, "Rejected"),
            (Appointment.STATUS_COMPLETED, "Completed"),
            (Appointment.STATUS_CANCELLED, "Cancelled"),
        ],
        validators=[DataRequired()],
    )
    admin_notes = TextAreaField(
        "Studio / Consultation Notes",
        validators=[Optional(), Length(max=2000)],
    )
    submit = SubmitField("Update Appointment")
