import re

from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, Length, ValidationError

PHONE_PATTERN = re.compile(r"^[+\d\s\-()]{7,25}$")


class ContactForm(FlaskForm):
    """Public contact and general enquiry form."""

    name = StringField(
        "Full Name",
        validators=[
            DataRequired(message="Please enter your name."),
            Length(min=2, max=120),
        ],
    )
    email = StringField(
        "Email Address",
        validators=[
            DataRequired(message="Please enter your email address."),
            Email(message="Please enter a valid email address."),
            Length(max=180),
        ],
    )
    phone = StringField(
        "Phone Number",
        validators=[
            DataRequired(message="Please enter your phone number."),
            Length(min=7, max=30),
        ],
    )
    subject = StringField(
        "Subject",
        validators=[
            DataRequired(message="Please enter a subject for your enquiry."),
            Length(min=3, max=200),
        ],
    )
    message = TextAreaField(
        "Message",
        validators=[
            DataRequired(message="Please tell us about your space or requirement."),
            Length(min=10, max=3000, message="Message must be at least 10 characters."),
        ],
    )
    submit = SubmitField("Send Enquiry")

    def validate_phone(self, field):
        if not PHONE_PATTERN.match(field.data.strip()):
            raise ValidationError("Please enter a valid phone number.")
