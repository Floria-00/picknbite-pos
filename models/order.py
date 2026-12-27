from datetime import datetime

from extensions import db


def utc_time():
    return datetime.utcnow()


class Order(db.Model):

    __tablename__ = "orders"


    # =====================================================
    # PRIMARY KEY
    # =====================================================

    id = db.Column(
        db.Integer,
        primary_key=True
    )


    # =====================================================
    # CASHIER RELATION
    # =====================================================

    cashier_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )


    # =====================================================
    # CUSTOMER INFORMATION
    # =====================================================

    customer_name = db.Column(
        db.String(100),
        nullable=False,
        default="Walk-in Customer"
    )

    customer_phone = db.Column(
        db.String(20),
        nullable=True
    )


    # =====================================================
    # ORDER COMPUTATION
    # =====================================================

    subtotal = db.Column(
        db.Float,
        nullable=False,
        default=0
    )

    discount = db.Column(
        db.Float,
        nullable=False,
        default=0
    )

    tax = db.Column(
        db.Float,
        nullable=False,
        default=0
    )

    total = db.Column(
        db.Float,
        nullable=False,
        default=0
    )


    # =====================================================
    # PAYMENT INFORMATION
    # =====================================================

    payment = db.Column(
        db.Float,
        nullable=False,
        default=0
    )

    change = db.Column(
        db.Float,
        nullable=False,
        default=0
    )

    payment_method = db.Column(
        db.String(30),
        nullable=False,
        default="Cash"
    )


    # =====================================================
    # STATUS
    # =====================================================

    status = db.Column(
        db.String(20),
        nullable=False,
        default="Completed"
    )


    # =====================================================
    # NOTES
    # =====================================================

    notes = db.Column(
        db.Text,
        nullable=True
    )


    # =====================================================
    # DATE & TIME
    # =====================================================

    created_at = db.Column(
        db.DateTime,
        default=utc_time,
        nullable=False
    )


    # =====================================================
    # RELATIONSHIPS
    # =====================================================

    cashier = db.relationship(
        "User",
        back_populates="orders"
    )

    order_items = db.relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
        lazy=True,
        order_by="OrderItem.id"
    )


    # =====================================================
    # HELPER FUNCTIONS
    # =====================================================

    def calculate_total(self):
        self.total = (
            self.subtotal
            - self.discount
            + self.tax
        )
        return self.total


    def is_completed(self):
        return self.status == "Completed"


    def is_pending(self):
        return self.status == "Pending"


    # =====================================================
    # DISPLAY
    # =====================================================

    def __repr__(self):
        return f"<Order #{self.id}>"


    # =====================================================
    # CONVERT TO DICTIONARY
    # =====================================================

    def to_dict(self):
        return {
            "id": self.id,
            "customer_name": self.customer_name,
            "customer_phone": self.customer_phone,
            "subtotal": self.subtotal,
            "discount": self.discount,
            "tax": self.tax,
            "total": self.total,
            "payment": self.payment,
            "change": self.change,
            "payment_method": self.payment_method,
            "status": self.status,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S")
        }