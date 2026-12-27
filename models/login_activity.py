from datetime import datetime
from extensions import db


class LoginActivity(db.Model):
    __tablename__ = "login_activity"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    username = db.Column(
        db.String(80),
        nullable=False
    )

    fullname = db.Column(
        db.String(120),
        nullable=False
    )

    role = db.Column(
        db.String(20),
        nullable=False
    )

    login_time = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    logout_time = db.Column(
        db.DateTime,
        nullable=True
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="Success"
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )