from datetime import datetime
from flask_login import UserMixin
from extensions import db


class User(UserMixin, db.Model):
    __tablename__ = "users"

    # =====================================================
    # PRIMARY KEY
    # =====================================================
    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # =====================================================
    # USER INFORMATION
    # =====================================================
    fullname = db.Column(
        db.String(120),
        nullable=False
    )

    username = db.Column(
        db.String(80),
        unique=True,
        nullable=False,
        index=True
    )

    # =====================================================
    # AUTHENTICATION
    # =====================================================
    password = db.Column(
        db.String(255),
        nullable=False
    )

    # =====================================================
    # ROLE MANAGEMENT
    # =====================================================
    role = db.Column(
        db.String(20),
        nullable=False,
        default="Cashier"
    )

    # =====================================================
    # ACCOUNT STATUS
    # =====================================================
    status = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    # =====================================================
    # RECOVERY INFORMATION
    # =====================================================
    phone = db.Column(
        db.String(20),
        unique=True,
        nullable=False
    )

    email = db.Column(
        db.String(120),
        unique=True,
        nullable=True
    )

    security_question = db.Column(
        db.String(255),
        nullable=True
    )

    security_answer = db.Column(
        db.String(255),
        nullable=True
    )

    # =====================================================
    # DATE CREATED
    # =====================================================
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    # =====================================================
    # LAST LOGIN
    # =====================================================
    last_login = db.Column(
        db.DateTime,
        nullable=True
    )

    # =====================================================
    # ORDER RELATIONSHIP
    # =====================================================
    orders = db.relationship(
        "Order",
        back_populates="cashier",
        lazy=True,
        cascade="all, delete-orphan"
    )

    # =====================================================
    # ROLE FUNCTIONS
    # =====================================================
    def is_admin(self):
        return self.role.lower() == "admin"

    def is_cashier(self):
        return self.role.lower() == "cashier"

    # =====================================================
    # ACCOUNT STATUS FUNCTIONS
    # =====================================================
    def is_active_account(self):
        return self.status is True

    def disable_account(self):
        self.status = False

    def enable_account(self):
        self.status = True

    # =====================================================
    # DISPLAY
    # =====================================================
    def __repr__(self):
        return f"<User {self.username}>"