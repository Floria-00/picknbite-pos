from datetime import datetime
from extensions import db

class Product(db.Model):
    __tablename__ = "products"

    # =====================================
    # Primary Key
    # =====================================
    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # =====================================
    # Product Information
    # =====================================
    barcode = db.Column(
        db.String(50),
        unique=True,
        nullable=False,
        index=True
    )

    name = db.Column(
        db.String(150),
        nullable=False,
        index=True
    )

    description = db.Column(
        db.Text,
        default=""
    )

    price = db.Column(
        db.Float,
        nullable=False,
        default=0.00
    )

    stock = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    image = db.Column(
        db.String(255),
        default="no-image.png"
    )

    is_available = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    # =====================================
    # Timestamps
    # =====================================
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    # =====================================
    # Foreign Keys & Relationships
    # =====================================

    # 1. The physical ForeignKey column pointing to the categories table
    category_id = db.Column(
        db.Integer,
        db.ForeignKey("categories.id"),
        nullable=False
    )

    # 2. Relationship linking back to the Category model
    category = db.relationship(
        "Category",
        back_populates="products"
    )

    # Relationship linking to order items
    order_items = db.relationship(
        "OrderItem",
        back_populates="product",
        cascade="all, delete-orphan",
        lazy=True
    )

    # =====================================
    # Helper Properties
    # =====================================
    @property
    def image_url(self):
        if self.image:
            return f"uploads/{self.image}"
        return "uploads/no-image.png"

    @property
    def formatted_price(self):
        return f"₱{self.price:,.2f}"

    # =====================================
    # String Representation
    # =====================================
    def __repr__(self):
        category_name = self.category.name if self.category else "No Category"
        return (
            f"<Product "
            f"id={self.id} "
            f"name='{self.name}' "
            f"category='{category_name}' "
            f"stock={self.stock}>"
        )