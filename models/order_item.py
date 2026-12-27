from extensions import db


class OrderItem(db.Model):
    __tablename__ = "order_items"

    # ==================================================
    # Primary Key
    # ==================================================
    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # ==================================================
    # Foreign Keys
    # ==================================================
    order_id = db.Column(
        db.Integer,
        db.ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False
    )

    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.id"),
        nullable=False
    )

    # ==================================================
    # Product Snapshot
    # (Stores the product information at the time of sale)
    # ==================================================
    product_name = db.Column(
        db.String(150),
        nullable=False
    )

    price = db.Column(
        db.Float,
        nullable=False
    )

    quantity = db.Column(
        db.Integer,
        nullable=False,
        default=1
    )

    subtotal = db.Column(
        db.Float,
        nullable=False
    )

    # ==================================================
    # Relationships
    # ==================================================
    order = db.relationship(
        "Order",
        back_populates="order_items"
    )

    product = db.relationship(
        "Product",
        back_populates="order_items"
    )

    # ==================================================
    # Helper Property
    # ==================================================
    @property
    def total(self):
        return self.quantity * self.price

    # ==================================================
    # String Representation
    # ==================================================
    def __repr__(self):
        return (
            f"<OrderItem "
            f"Order={self.order_id}, "
            f"Product='{self.product_name}', "
            f"Qty={self.quantity}>"
        )