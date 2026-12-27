import os
from datetime import timedelta

from flask import Flask, render_template, session
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash

from config import Config
from extensions import db, login_manager

# ==========================================
# Create Flask App
# ==========================================

app = Flask(__name__)
app.config.from_object(Config)

# Allow session cookies across LAN devices
app.config["SESSION_COOKIE_DOMAIN"] = None
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# ==========================================
# Remember Me & Session Configuration
# ==========================================

app.config["REMEMBER_COOKIE_DURATION"] = timedelta(days=30)
app.config["REMEMBER_COOKIE_HTTPONLY"] = True
app.config["REMEMBER_COOKIE_SECURE"] = False  # Change to True in production with HTTPS
app.config["REMEMBER_COOKIE_SAMESITE"] = "Lax"
app.permanent_session_lifetime = timedelta(days=30)

# Upload Folder
app.config["UPLOAD_FOLDER"] = Config.UPLOAD_FOLDER

# Create uploads folder automatically
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

# ==========================================
# Initialize Extensions
# ==========================================

db.init_app(app)
login_manager.init_app(app)

login_manager.login_view = "auth.login"
login_manager.login_message = "Please login first."
login_manager.login_message_category = "warning"

# ==========================================
# Import Models
# ==========================================

from models.user import User
from models.category import Category
from models.product import Product
from models.order import Order
from models.order_item import OrderItem

# ==========================================
# Register Blueprints
# ==========================================

from routes.auth import auth_bp
from routes.admin import admin_bp
from routes.cashier import cashier_bp

app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(cashier_bp)

# ==========================================
# User Loader
# ==========================================

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# ==========================================
# Jinja Filters
# ==========================================

@app.template_filter("currency")
def currency(value):
    try:
        return f"₱{float(value):,.2f}"
    except (ValueError, TypeError):
        return "₱0.00"

# ==========================================
# Home Page
# ==========================================

@app.route("/")
def home():
    return render_template("home.html")

# ==========================================
# Create Database Tables & Default Accounts
# ==========================================

with app.app_context():
    db.create_all()

    default_accounts = [
        {
            "fullname": "Soy PickN'Bite Cafe Admin",
            "username": "SoyPickN'Bite_Cafe_Admin",
            "password": "SoyPickN'Bite_Cafe@2026",
            "role": "Admin",
            "phone": "0000000000",
            "email": "admin@pos.local",
            "security_question": "System Keyword",
            "security_answer": "soypicknbite",
        },
        {
            "fullname": "Cashier 1",
            "username": "Cashier1",
            "password": "SoyPickN'Bite_Cafe@2026",
            "role": "Cashier",
            "phone": "09170000001",
            "email": "cashier1@pos.local",
            "security_question": "System Keyword",
            "security_answer": "soypicknbite",
        },
    ]

    for account in default_accounts:
        existing = User.query.filter_by(username=account["username"]).first()
        if not existing:
            try:
                db.session.add(
                    User(
                        fullname=account["fullname"],
                        username=account["username"],
                        password=generate_password_hash(account["password"]),
                        role=account["role"],
                        phone=account["phone"],
                        email=account["email"],
                        security_question=account["security_question"],
                        security_answer=account["security_answer"],
                    )
                )
                db.session.commit()
                print(f"[setup] Created account: {account['username']} ({account['role']})")
            except IntegrityError:
                db.session.rollback()

    # Seed default menu if database has no products
    if Product.query.count() == 0:
        try:
            from seed import seed_complete_menu
            seed_complete_menu()
            print("[setup] Default menu seeded")
        except Exception as e:
            db.session.rollback()
            print(f"[setup] Menu seed skipped: {e}")
    # Repair missing product images (e.g. filename whitespace mismatches)
    try:
        from seed import find_image
        upload_dir = os.path.join(app.static_folder, "uploads")
        fixed = 0
        for p in Product.query.all():
            img = (p.image or "").strip()
            if (not img) or img == "no-image.png" or (not os.path.exists(os.path.join(upload_dir, img))):
                matched = None
                for ext in (".png", ".jpg", ".jpeg", ".webp"):
                    matched = find_image(upload_dir, p.name + ext)
                    if matched != "no-image.png":
                        break
                if matched and matched != "no-image.png":
                    p.image = matched
                    fixed += 1
        if fixed:
            db.session.commit()
            print(f"[setup] Repaired {fixed} product image(s)")
    except Exception as e:
        db.session.rollback()
        print(f"[setup] Image repair skipped: {e}")

# ==========================================
# Run Server
# ==========================================

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(
        host="0.0.0.0",
        port=port,
        debug=False,
        threaded=True,
    )