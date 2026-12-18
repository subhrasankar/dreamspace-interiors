from datetime import datetime, timezone
from decimal import Decimal

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db, login_manager


def utcnow() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    """Registered user account supporting customer and administrator roles."""

    __tablename__ = "users"

    ROLE_CUSTOMER = "customer"
    ROLE_ADMIN = "admin"
    VALID_ROLES = (ROLE_CUSTOMER, ROLE_ADMIN)

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), unique=True, index=True, nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default=ROLE_CUSTOMER, index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    enquiries = db.relationship(
        "Enquiry",
        back_populates="user",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )
    appointments = db.relationship(
        "Appointment",
        back_populates="user",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    def set_password(self, raw_password: str) -> None:
        """Hash and store a user password using Werkzeug PBKDF2/scrypt."""
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        """Verify a candidate plaintext password against the stored hash."""
        return check_password_hash(self.password_hash, raw_password)

    @property
    def is_admin(self) -> bool:
        """Return True when the user holds administrator privileges."""
        return self.role == self.ROLE_ADMIN

    def __repr__(self) -> str:
        return f"<User {self.id} {self.email} ({self.role})>"


@login_manager.user_loader
def load_user(user_id: str) -> User | None:
    """Reload authenticated user from session user ID."""
    if not user_id or not user_id.isdigit():
        return None
    return db.session.get(User, int(user_id))


class Service(db.Model):
    """Interior design service offering managed by administrators."""

    __tablename__ = "services"

    id = db.Column(db.Integer, primary_key=True)
    service_name = db.Column(db.String(150), unique=True, index=True, nullable=False)
    short_description = db.Column(db.String(280), nullable=False, default="")
    description = db.Column(db.Text, nullable=False)
    features = db.Column(db.Text, nullable=False, default="")
    price = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    consultation_info = db.Column(
        db.String(200),
        nullable=False,
        default="Includes 60-minute studio or on-site consultation & concept brief",
    )
    image_url = db.Column(db.String(500), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    appointments = db.relationship(
        "Appointment",
        back_populates="service",
        lazy="dynamic",
        passive_deletes=True,
    )

    @property
    def feature_list(self) -> list[str]:
        """Return parsed bullet features for display on service detail pages."""
        return [line.strip() for line in (self.features or "").splitlines() if line.strip()]

    @property
    def formatted_price(self) -> str:
        """Format service starting price in Indian Rupees."""
        amount = int(round(float(self.price or 0)))
        # Format using Indian grouping (e.g. 1,50,000)
        s = str(amount)
        if len(s) <= 3:
            return f"₹{s}"
        last_three = s[-3:]
        rest = s[:-3]
        groups = []
        while len(rest) > 2:
            groups.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.append(rest)
        return "₹" + ",".join(reversed(groups)) + "," + last_three

    def __repr__(self) -> str:
        return f"<Service {self.id} {self.service_name}>"


class Enquiry(db.Model):
    """Customer or public contact enquiry stored for admin tracking and response."""

    __tablename__ = "enquiries"

    STATUS_NEW = "New"
    STATUS_IN_PROGRESS = "In Progress"
    STATUS_RESPONDED = "Responded"
    STATUS_CLOSED = "Closed"
    VALID_STATUSES = (STATUS_NEW, STATUS_IN_PROGRESS, STATUS_RESPONDED, STATUS_CLOSED)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    contact_name = db.Column(db.String(120), nullable=False, default="")
    contact_email = db.Column(db.String(180), nullable=False, default="")
    contact_phone = db.Column(db.String(30), nullable=False, default="")
    subject = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(30), nullable=False, default=STATUS_NEW, index=True)
    admin_response = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    user = db.relationship("User", back_populates="enquiries")

    @property
    def customer_name(self) -> str:
        """Return customer name from linked user or guest contact field."""
        return self.user.full_name if self.user else self.contact_name

    @property
    def customer_email(self) -> str:
        """Return customer email from linked user or guest contact field."""
        return self.user.email if self.user else self.contact_email

    @property
    def customer_phone(self) -> str:
        """Return customer phone from linked user or guest contact field."""
        return self.user.phone if self.user else self.contact_phone

    def __repr__(self) -> str:
        return f"<Enquiry {self.id} {self.subject!r} ({self.status})>"


class Appointment(db.Model):
    """Interior design consultation appointment booked by a registered customer."""

    __tablename__ = "appointments"

    STATUS_PENDING = "PENDING"
    STATUS_CONFIRMED = "CONFIRMED"
    STATUS_REJECTED = "REJECTED"
    STATUS_COMPLETED = "COMPLETED"
    STATUS_CANCELLED = "CANCELLED"
    VALID_STATUSES = (
        STATUS_PENDING,
        STATUS_CONFIRMED,
        STATUS_REJECTED,
        STATUS_COMPLETED,
        STATUS_CANCELLED,
    )
    ACTIVE_SLOT_STATUSES = (STATUS_PENDING, STATUS_CONFIRMED)

    TIME_SLOTS = (
        "10:00 AM",
        "11:30 AM",
        "02:00 PM",
        "03:30 PM",
        "05:00 PM",
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    service_id = db.Column(
        db.Integer,
        db.ForeignKey("services.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    appointment_date = db.Column(db.Date, nullable=False, index=True)
    appointment_time = db.Column(db.String(20), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    requirements = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), nullable=False, default=STATUS_PENDING, index=True)
    admin_notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    user = db.relationship("User", back_populates="appointments")
    service = db.relationship("Service", back_populates="appointments")

    __table_args__ = (
        db.Index(
            "ix_unique_active_appointment_slot",
            "appointment_date",
            "appointment_time",
            unique=True,
            sqlite_where=db.text("status IN ('PENDING', 'CONFIRMED')"),
            postgresql_where=db.text("status IN ('PENDING', 'CONFIRMED')"),
        ),
    )

    @classmethod
    def is_slot_taken(cls, appointment_date, appointment_time: str, exclude_id: int | None = None) -> bool:
        """Check whether an active (PENDING or CONFIRMED) booking occupies the slot."""
        query = cls.query.filter(
            cls.appointment_date == appointment_date,
            cls.appointment_time == appointment_time,
            cls.status.in_(cls.ACTIVE_SLOT_STATUSES),
        )
        if exclude_id is not None:
            query = query.filter(cls.id != exclude_id)
        return query.first() is not None

    def __repr__(self) -> str:
        return (
            f"<Appointment {self.id} user={self.user_id} "
            f"service={self.service_id} {self.appointment_date} {self.appointment_time} ({self.status})>"
        )
