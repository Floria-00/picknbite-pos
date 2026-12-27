from datetime import datetime, timezone

from extensions import db


class AdminActivity(db.Model):
    __tablename__ = "admin_activities"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    admin_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    admin_username = db.Column(
        db.String(100),
        nullable=False
    )

    admin_fullname = db.Column(
        db.String(150),
        nullable=False
    )

    activity = db.Column(
        db.String(255),
        nullable=False
    )

    status = db.Column(
        db.String(50),
        default="Success"
    )

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    admin = db.relationship(
        "User",
        backref=db.backref(
            "admin_activities",
            lazy=True
        )
    )