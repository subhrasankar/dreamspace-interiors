import re
from datetime import date

from flask_login import current_user
from flask_wtf import FlaskForm
from wtforms import DateField, PasswordField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError

from app.models import Appointment, Service, User

PHONE_PATTERN = re.compile(r"^[+\d\s\-()]{7,25}$")


class AppointmentBookingForm(FlaskForm):
    """Customer consultation booking form with date, service, and slot validation."""

    customer_name = StringField(
        "Customer Name",
        validators=[DataRequired(), Length(min=2, max=120)],
    )
    service_id = SelectField(
        "Interior Design Service",
        coerce=int,
        validators=[DataRequired(message="Please select a service.")],
    )
    appointment_date = DateField(
        "Preferred Appointment Date",
        format="%Y-%m-%d",
        validators=[DataRequired(message="Please choose a valid appointment date.")],
    )
    appointment_time = SelectField(
        "Preferred Time Slot",
        choices=[(slot, slot) for slot in Appointment.TIME_SLOTS],
        validators=[DataRequired(message="Please select a consultation time slot.")],
    )
    phone = StringField(
        "Contact Phone Number",
        validators=[
            DataRequired(message="Please provide a contact phone number."),
            Length(min=7, max=30),
        ],
    )
    requirements = TextAreaField(
        "Additional Requirements / Project Notes",
        validators=[Length(max=2000)],
    )
    submit = SubmitField("Submit Appointment Request")

    def validate_appointment_date(self, field):
        if field.data and field.data < date.today():
            raise ValidationError("Appointment date cannot be in the past.")

    def validate_service_id(self, field):
        service = Service.query.filter_by(id=field.data, is_active=True).first()
        if not service:
            raise ValidationError("Please select an active interior design service.")

    def validate_phone(self, field):
        if not PHONE_PATTERN.match(field.data.strip()):
            raise ValidationError("Please enter a valid phone number.")


class CustomerEnquiryForm(FlaskForm):
    """Authenticated customer enquiry submission form."""

    subject = StringField(
        "Enquiry Subject",
        validators=[
            DataRequired(message="Please enter a subject."),
            Length(min=3, max=200),
        ],
    )
    message = TextAreaField(
        "Project Details / Question",
        validators=[
            DataRequired(message="Please describe your enquiry."),
            Length(min=10, max=3000, message="Message must be at least 10 characters."),
        ],
    )
    submit = SubmitField("Submit Enquiry")


class ProfileUpdateForm(FlaskForm):
    """Customer profile update form with duplicate email guard."""

    full_name = StringField(
        "Full Name",
        validators=[
            DataRequired(message="Full name is required."),
            Length(min=2, max=120),
        ],
    )
    email = StringField(
        "Email Address",
        validators=[
            DataRequired(message="Email address is required."),
            Email(message="Please enter a valid email address."),
            Length(max=180),
        ],
    )
    phone = StringField(
        "Phone Number",
        validators=[
            DataRequired(message="Phone number is required."),
            Length(min=7, max=30),
        ],
    )
    submit = SubmitField("Save Profile Changes")

    def validate_email(self, field):
        normalized = field.data.strip().lower()
        existing = User.query.filter_by(email=normalized).first()
        if existing and existing.id != current_user.id:
            raise ValidationError("That email address is already registered to another account.")

    def validate_phone(self, field):
        if not PHONE_PATTERN.match(field.data.strip()):
            raise ValidationError("Please enter a valid phone number.")


class ChangePasswordForm(FlaskForm):
    """Secure password change form requiring current password verification."""

    current_password = PasswordField(
        "Current Password",
        validators=[DataRequired(message="Please enter your current password.")],
    )
    new_password = PasswordField(
        "New Password",
        validators=[
            DataRequired(message="Please enter a new password."),
            Length(min=8, max=128, message="New password must be at least 8 characters."),
        ],
    )
    confirm_new_password = PasswordField(
        "Confirm New Password",
        validators=[
            DataRequired(message="Please confirm your new password."),
            EqualTo("new_password", message="New passwords must match."),
        ],
    )
    submit = SubmitField("Update Password")
