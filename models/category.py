from extensions import db

class Category(db.Model):
    __tablename__ = "categories"

    # =====================================
    # Primary Key
    # =====================================
    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # =====================================
    # Category Information
    # =====================================
    name = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    # =====================================
    # Relationships
    # =====================================
    # Uses back_populates to cleanly sync with the category relationship in Product
    products = db.relationship(
        "Product",
        back_populates="category",
        lazy=True
    )

    # =====================================
    # String Representation
    # =====================================
    def __repr__(self):
        return f"<Category {self.name}>"