import os
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from werkzeug.security import generate_password_hash

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    current_app,
    abort,
    jsonify
)

from flask_login import (
    login_required,
    current_user
)

from sqlalchemy import (
    func,
    or_,
    desc
)

from werkzeug.utils import secure_filename
from extensions import db
from models.user import User
from models.product import Product
from models.order import Order
from models.order_item import OrderItem
from models.category import Category
from models.login_activity import LoginActivity
from models.admin_activity import AdminActivity

# Import the seeder function directly from seed.py
from seed import seed_complete_menu

admin_bp = Blueprint(
    "admin",
    __name__,
    url_prefix="/admin"
)

# PHILIPPINE TIMEZONE HELPER WITH FALLBACK
try:
    PH_TZ = ZoneInfo("Asia/Manila")
except ZoneInfoNotFoundError:
    PH_TZ = timezone(timedelta(hours=8))

def to_ph_time(dt):
    """
    Converts a naive or aware datetime object to Philippine Time (Asia/Manila).
    Assumes naive datetimes stored in DB are in UTC.
    """
    if not dt:
        return None

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)

    return dt.astimezone(PH_TZ)

# ADMIN ACCESS CONTROL

def admin_only():
    if not current_user.is_authenticated:
        return False

    if current_user.role != "Admin":
        flash(
            "You are not authorized to access this page.",
            "danger"
        )
        return False

    return True

# ADMIN ACTIVITY LOGGER

def log_admin_activity(activity, status="Success"):
    """
    Records an action performed by the currently logged-in admin.
    """
    if not current_user.is_authenticated:
        return

    if current_user.role != "Admin":
        return

    activity_log = AdminActivity(
        admin_id=current_user.id,
        admin_username=current_user.username,
        admin_fullname=current_user.fullname,
        activity=activity,
        status=status
    )

    db.session.add(activity_log)
    db.session.commit()

# ADMIN DASHBOARD

@admin_bp.route("/dashboard")
@login_required
def dashboard():
    if not admin_only():
        return redirect(
            url_for("cashier.dashboard")
        )

    total_products = Product.query.count()
    total_orders = Order.query.filter_by(
        status="Completed"
    ).count()
    total_cashiers = User.query.filter_by(
        role="Cashier"
    ).count()

    today_sales = (
        db.session.query(
            func.sum(Order.total)
        )
        .filter(
            Order.status == "Completed",
            func.date(Order.created_at) == date.today()
        )
        .scalar()
        or 0
    )

    total_sales = (
        db.session.query(
            func.sum(Order.total)
        )
        .filter(
            Order.status == "Completed"
        )
        .scalar()
        or 0
    )

    low_stock_products = (
        Product.query
        .filter(
            Product.stock <= 5
        )
        .order_by(
            Product.stock.asc()
        )
        .limit(5)
        .all()
    )

    recent_orders = (
        Order.query
        .filter_by(
            status="Completed"
        )
        .order_by(
            Order.created_at.desc()
        )
        .limit(5)
        .all()
    )

    best_seller = (
        db.session.query(
            Product.name,
            Product.image,
            func.sum(OrderItem.quantity).label("sold")
        )
        .join(
            OrderItem,
            Product.id == OrderItem.product_id
        )
        .join(
            Order,
            Order.id == OrderItem.order_id
        )
        .filter(
            Order.status == "Completed"
        )
        .group_by(
            Product.id,
            Product.name,
            Product.image
        )
        .order_by(
            func.sum(OrderItem.quantity).desc()
        )
        .first()
    )

    return render_template(
        "admin/dashboard.html",
        total_products=total_products,
        total_orders=total_orders,
        total_cashiers=total_cashiers,
        today_sales=today_sales,
        total_sales=total_sales,
        recent_orders=recent_orders,
        low_stock_products=low_stock_products,
        best_seller=best_seller
    )

@admin_bp.route("/products/edit/<int:id>", methods=["GET", "POST"])
@login_required
def edit_product(id):
    if not admin_only():
        return redirect(url_for("cashier.dashboard"))

    product = db.session.get(Product, id)
    if not product:
        abort(404)

    if request.method == "POST":
        barcode = request.form.get("barcode", "").strip()
        name = request.form.get("name", "").strip()
        category_name = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()

        try:
            price = float(request.form.get("price", 0))
            stock = int(request.form.get("stock", 0))
        except ValueError:
            flash("Invalid price or stock.", "danger")
            return redirect(url_for("admin.edit_product", id=id))

        is_available = request.form.get("is_available") == "1"

        if barcode:
            existing = Product.query.filter(
                Product.barcode == barcode,
                Product.id != product.id
            ).first()
            if existing:
                flash("Barcode already exists!", "danger")
                return redirect(url_for("admin.edit_product", id=id))

        image = request.files.get("image")
        if image and image.filename != "":
            filename = secure_filename(image.filename)
            upload_folder = os.path.join(current_app.root_path, "static", "uploads")
            os.makedirs(upload_folder, exist_ok=True)
            if product.image and product.image != "no-image.png":
                old_image = os.path.join(upload_folder, product.image)
                if os.path.exists(old_image):
                    os.remove(old_image)
            image.save(os.path.join(upload_folder, filename))
            product.image = filename

        existing_category = Category.query.filter_by(name=category_name).first()
        if not existing_category:
            existing_category = Category(name=category_name)
            db.session.add(existing_category)
            db.session.flush()

        product.barcode = barcode
        product.name = name
        product.category = existing_category
        product.description = description
        product.price = price
        product.stock = stock
        product.is_available = is_available

        db.session.commit()
        log_admin_activity(f'Edited product "{product.name}"')
        flash("Product updated successfully!", "success")
        return redirect(url_for("admin.products"))

    categories = Category.query.order_by(Category.name.asc()).all()
    return render_template("admin/edit_product.html", product=product, categories=categories)


# UPDATE STOCK INLINE

@admin_bp.route("/products/update-stock/<int:id>", methods=["POST"])
@login_required
def update_stock(id):
    if not admin_only():
        return jsonify(success=False), 403

    product = db.session.get(Product, id)

    if not product:
        return jsonify(
            success=False,
            message="Product not found."
        ), 404

    data = request.get_json()

    try:
        stock = int(data["stock"])
    except (ValueError, TypeError, KeyError):
        return jsonify(
            success=False,
            message="Invalid stock value."
        ), 400

    if stock < 0:
        stock = 0

    product.stock = stock
    product.is_available = stock > 0

    db.session.commit()

    log_admin_activity(f"Updated stock for {product.name} to {stock}")

    return jsonify(
        success=True,
        stock=product.stock
    )

# DELETE PRODUCT

@admin_bp.route("/products/delete/<int:id>")
@login_required
def delete_product(id):
    if not admin_only():
        return redirect(url_for("cashier.dashboard"))

    product = db.session.get(Product, id)

    if not product:
        abort(404)

    # Delete Product Image if not default fallback
    if product.image and product.image != "no-image.png":
        image_path = os.path.join(
            current_app.root_path,
            "static",
            "uploads",
            product.image
        )
        if os.path.exists(image_path):
            os.remove(image_path)

    # Delete Product Record & Log Activity
    product_name = product.name
    db.session.delete(product)
    db.session.commit()
    log_admin_activity(
        f'Deleted product "{product_name}"'
    )
    flash(
        f'"{product_name}" has been deleted successfully.',
        "success"
    )

    return redirect(
        url_for("admin.products")
    )

# CASHIER LIST

@admin_bp.route("/cashiers")
@login_required
def cashiers():
    if not admin_only():
        return redirect(url_for("cashier.dashboard"))

    cashiers = User.query.filter_by(role="Cashier").order_by(User.fullname.asc()).all()

    return render_template(
        "admin/cashiers.html",
        cashiers=cashiers
    )

# ADD CASHIER

@admin_bp.route("/cashiers/add", methods=["GET", "POST"])
@login_required
def add_cashier():
    if not admin_only():
        return redirect(url_for("cashier.dashboard"))

    if request.method == "POST":
        fullname = request.form.get("fullname", "").strip()
        username = request.form.get("username", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        import time
        phone = "09" + str(int(time.time()))[-9:]

        if password != confirm:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("admin.add_cashier"))

        existing = User.query.filter_by(username=username).first()
        if existing:
            flash("Username already exists.", "danger")
            return redirect(url_for("admin.add_cashier"))

        existing_phone = User.query.filter_by(phone=phone).first()
        if existing_phone:
            flash("Phone number already exists.", "danger")
            return redirect(url_for("admin.add_cashier"))

        cashier = User(
            fullname=fullname,
            username=username,
            phone=phone,
            email=email,
            password=generate_password_hash(password),
            role="Cashier",
            status=request.form.get("status") == "1"
        )
        db.session.add(cashier)
        db.session.commit()
        log_admin_activity(f'Added cashier "{cashier.fullname}" (@{cashier.username})')
        flash("Cashier added successfully.", "success")
        return redirect(url_for("admin.cashiers"))

    return render_template("admin/add_cashier.html")
@admin_bp.route("/cashiers/edit/<int:id>", methods=["GET", "POST"])
@login_required
def edit_cashier(id):
    if not admin_only():
        return redirect(url_for("cashier.dashboard"))

    cashier = db.session.get(User, id)

    if cashier is None or cashier.role != "Cashier":
        abort(404)

    if request.method == "POST":
        fullname = request.form.get("fullname", "").strip()
        username = request.form.get("username", "").strip()

        # Prevent duplicate usernames
        existing = User.query.filter(
            User.username == username,
            User.id != cashier.id
        ).first()

        if existing:
            flash("Username already exists.", "danger")
            return redirect(url_for("admin.edit_cashier", id=id))

        cashier.fullname = fullname
        cashier.username = username
        cashier.status = request.form.get("status") == "1"

        password = request.form.get("password", "").strip()

        if password:
            cashier.password = generate_password_hash(password)

        db.session.commit()
        log_admin_activity(
            f'Edited cashier "{cashier.fullname}" (@{cashier.username})'
        )
        flash("Cashier updated successfully!", "success")
        return redirect(url_for("admin.cashiers"))

    return render_template(
        "admin/edit_cashier.html",
        cashier=cashier
    )

# DELETE CASHIER

@admin_bp.route("/cashiers/delete/<int:id>")
@login_required
def delete_cashier(id):
    if not admin_only():
        return redirect(url_for("cashier.dashboard"))

    cashier = db.session.get(User, id)

    if cashier is None or cashier.role != "Cashier":
        abort(404)

    cashier_name = cashier.fullname
    cashier_username = cashier.username
    db.session.delete(cashier)
    db.session.commit()
    log_admin_activity(
        f'Deleted cashier "{cashier_name}" (@{cashier_username})'
    )
    flash(
        f'Cashier "{cashier_name}" deleted successfully!',
        "success"
    )

    return redirect(url_for("admin.cashiers"))

# ADMIN ORDERS

@admin_bp.route("/orders")
@login_required
def orders():
    if not admin_only():
        return redirect(
            url_for("cashier.dashboard")
        )

    orders = (
        Order.query
        .order_by(
            Order.created_at.desc()
        )
        .all()
    )

    log_admin_activity(
        "Viewed Customer Orders"
    )

    return render_template(
        "admin/orders.html",
        orders=orders
    )

# VIEW ORDER

@admin_bp.route("/orders/<int:id>")
@login_required
def view_order(id):
    if not admin_only():
        return redirect(url_for("cashier.dashboard"))

    order = db.session.get(Order, id)

    if order is None:
        abort(404)

    log_admin_activity(
        f'Viewed Customer Order #{order.id}'
    )

    return render_template(
        "admin/view_order.html",
        order=order
    )

# DELETE ORDER

@admin_bp.route("/orders/delete/<int:id>")
@login_required
def delete_order(id):
    if not admin_only():
        return redirect(url_for("cashier.dashboard"))

    order = db.session.get(Order, id)

    if order is None:
        abort(404)

    # Automatically return items back to product inventory
    for item in order.order_items:
        product = db.session.get(Product, item.product_id)
        if product:
            product.stock += item.quantity
            product.is_available = True

    order_id = order.id
    db.session.delete(order)
    db.session.commit()
    log_admin_activity(
        f'Deleted Customer Order #{order_id}'
    )
    flash("Order deleted successfully.", "success")

    return redirect(url_for("admin.orders"))

# SALES REPORTS

@admin_bp.route("/reports")
@login_required
def reports():
    if not admin_only():
        return redirect(url_for("cashier.dashboard"))

    today = date.today()
    report_type = request.args.get("type", "monthly")

    start_date = None
    end_date = None

    # Weekly Report: Monday -> Sunday
    if report_type == "weekly":
        start_date = today - timedelta(days=today.weekday())
        end_date = start_date + timedelta(days=6)

    # Monthly Report: 1st -> Last day of current month
    elif report_type == "monthly":
        start_date = today.replace(day=1)
        if today.month == 12:
            next_month = today.replace(year=today.year + 1, month=1, day=1)
        else:
            next_month = today.replace(month=today.month + 1, day=1)
        end_date = next_month - timedelta(days=1)

    # Yearly Report: Jan 1 -> Dec 31
    elif report_type == "yearly":
        start_date = date(today.year, 1, 1)
        end_date = date(today.year, 12, 31)

    # Custom Report
    elif report_type == "custom":
        start_string = request.args.get("start_date", "").strip()
        end_string = request.args.get("end_date", "").strip()

        try:
            start_date = datetime.strptime(start_string, "%Y-%m-%d").date()
            end_date = datetime.strptime(end_string, "%Y-%m-%d").date()
        except (ValueError, TypeError):
            report_type = "monthly"
            start_date = today.replace(day=1)
            if today.month == 12:
                next_month = today.replace(year=today.year + 1, month=1, day=1)
            else:
                next_month = today.replace(month=today.month + 1, day=1)
            end_date = next_month - timedelta(days=1)

    # Safety check for invalid option or missing range
    if not start_date or not end_date:
        start_date = today.replace(day=1)
        end_date = today

    if start_date > end_date:
        flash("Starting date cannot be later than ending date.", "danger")
        return redirect(url_for("admin.reports", type="monthly"))

    # Convert range to datetime boundary
    start_datetime = datetime.combine(start_date, datetime.min.time())
    end_datetime = datetime.combine(end_date + timedelta(days=1), datetime.min.time())

    # Query filtered orders
    transactions = (
        Order.query
        .filter(
            Order.status == "Completed",
            Order.created_at >= start_datetime,
            Order.created_at < end_datetime
        )
        .order_by(Order.created_at.desc())
        .all()
    )

    total_orders = len(transactions)
    total_sales = sum(float(order.total or 0) for order in transactions)
    average_order_value = total_sales / total_orders if total_orders > 0 else 0

    # Payment summary breakdown grouped by payment method
    payment_summary = dict(
        db.session.query(
            Order.payment_method,
            func.sum(Order.total)
        )
        .filter(
            Order.status == "Completed"
        )
        .group_by(
            Order.payment_method
        )
        .all()
    )

    # Best-selling products within the selected range
    best_products = (
        db.session.query(
            Product.name,
            func.sum(OrderItem.quantity).label("sold")
        )
        .join(OrderItem, Product.id == OrderItem.product_id)
        .join(Order, Order.id == OrderItem.order_id)
        .filter(
            Order.status == "Completed",
            Order.created_at >= start_datetime,
            Order.created_at < end_datetime
        )
        .group_by(Product.name)
        .order_by(desc(func.sum(OrderItem.quantity)))
        .limit(5)
        .all()
    )

    log_admin_activity(
        f'Viewed Sales Report ({report_type.capitalize()})'
    )

    return render_template(
        "admin/reports.html",
        transactions=transactions,
        total_orders=total_orders,
        total_sales=total_sales,
        average_order_value=average_order_value,
        payment_summary=payment_summary,
        best_products=best_products,
        start_date=start_date,
        end_date=end_date,
        report_type=report_type,
        generated_at=to_ph_time(datetime.now(timezone.utc))
    )

# LOGIN ACTIVITY (AUDIT TRAIL)

@admin_bp.route("/login-activity")
@login_required
def login_activity():
    if not admin_only():
        return redirect(url_for("cashier.dashboard"))

    # LOGIN / LOGOUT HISTORY
    logs = (
        LoginActivity.query
        .order_by(LoginActivity.login_time.desc())
        .limit(100)
        .all()
    )

    # Convert timestamps in raw login/logout records to Philippine Time
    for log in logs:
        if log.login_time:
            log.ph_login_time = to_ph_time(log.login_time)
        if log.logout_time:
            log.ph_logout_time = to_ph_time(log.logout_time)

    # =====================================================
    # CASHIER TRANSACTIONS DURING LOGIN
    # =====================================================

    cashier_transactions = []

    # -----------------------------------------------------
    # GET CASHIER LOGIN SESSIONS
    # -----------------------------------------------------

    cashier_logs = [
        log
        for log in logs
        if log.role and log.role.lower() == "cashier"
    ]


    # -----------------------------------------------------
    # GET ALL COMPLETED ORDERS
    # -----------------------------------------------------

    all_cashier_orders = (
        Order.query
        .filter(
            Order.status == "Completed",
            Order.cashier_id.isnot(None)
        )
        .order_by(
            Order.created_at.asc()
        )
        .all()
    )


    # -----------------------------------------------------
    # PROCESS EACH CASHIER LOGIN SESSION
    # -----------------------------------------------------

    for login_log in cashier_logs:

        if not login_log.login_time:
            continue


        # =================================================
        # LOGIN TIME
        # =================================================

        login_time = login_log.login_time

        if login_time.tzinfo is None:
            login_time = login_time.replace(
                tzinfo=timezone.utc
            )


        # =================================================
        # LOGOUT TIME
        # =================================================

        logout_time = login_log.logout_time

        if logout_time and logout_time.tzinfo is None:
            logout_time = logout_time.replace(
                tzinfo=timezone.utc
            )


        # =================================================
        # ACTIVITIES
        # =================================================

        activities = []


        # =================================================
        # LOGGED IN
        # =================================================

        activities.append({
            "time": to_ph_time(
                login_log.login_time
            ),

            "type": "login",

            "text": "Logged In"
        })


        # =================================================
        # FIND ORDERS DURING THIS LOGIN SESSION
        # =================================================

        for order in all_cashier_orders:

            # ---------------------------------------------
            # SAME CASHIER
            # ---------------------------------------------

            if order.cashier_id != login_log.user_id:
                continue

            if not order.created_at:
                continue


            # ---------------------------------------------
            # IMPORTANT:
            #
            # Existing Order.created_at values were saved
            # using:
            #
            # datetime.utcnow() + timedelta(hours=8)
            #
            # Therefore they represent PHILIPPINE TIME
            # even though the database column is naive.
            # ---------------------------------------------

            order_time_ph = order.created_at

            if order_time_ph.tzinfo is None:

                order_time_ph = order_time_ph.replace(
                    tzinfo=PH_TZ
                )

            else:

                order_time_ph = order_time_ph.astimezone(
                    PH_TZ
                )


            # ---------------------------------------------
            # CONVERT ORDER TIME TO UTC FOR COMPARISON
            # ---------------------------------------------

            order_time_utc = order_time_ph.astimezone(
                timezone.utc
            )


            # ---------------------------------------------
            # ORDER MUST BE AFTER LOGIN
            # ---------------------------------------------

            if order_time_utc < login_time:
                continue


            # ---------------------------------------------
            # ORDER MUST BE BEFORE LOGOUT
            # ---------------------------------------------

            if (
                logout_time
                and order_time_utc > logout_time
            ):
                continue


            # =================================================
            # GET PRODUCTS FROM THIS ORDER
            # =================================================

            order_items = (
                OrderItem.query
                .filter(
                    OrderItem.order_id == order.id
                )
                .order_by(
                    OrderItem.id.asc()
                )
                .all()
            )


            # =================================================
            # ADD PURCHASED PRODUCTS
            # =================================================

            for item in order_items:

                # Product snapshot is preferred.
                # This keeps the historical purchase correct
                # even if the product was later renamed/deleted.

                product_name = (
                    item.product_name
                    if item.product_name
                    else (
                        item.product.name
                        if item.product
                        else "Unknown Product"
                    )
                )


                activities.append({
                    "time": order_time_ph,

                    "type": "purchase",

                    "text": (
                        f'Purchased "{product_name}" '
                        f'x {item.quantity}'
                    )
                })


        # =================================================
        # LOGGED OUT
        # =================================================

        if logout_time:

            activities.append({
                "time": to_ph_time(
                    login_log.logout_time
                ),

                "type": "logout",

                "text": "Logged Out"
            })


        # =================================================
        # SORT ACTIVITIES
        # =================================================

        activities.sort(
            key=lambda x: (
                x["time"]
                if x["time"]
                else datetime.min.replace(
                    tzinfo=PH_TZ
                )
            )
        )


        # =================================================
        # CREATE LOGIN SESSION RECORD
        # =================================================

        cashier_transactions.append({

            "date": to_ph_time(
                login_log.login_time
            ),

            "login_time": to_ph_time(
                login_log.login_time
            ),

            "logout_time": (
                to_ph_time(
                    login_log.logout_time
                )
                if login_log.logout_time
                else None
            ),

            "activities": activities,

            "status": "Success"
        })


    # =====================================================
    # NEWEST CASHIER LOGIN SESSION FIRST
    # =====================================================

    cashier_transactions.sort(
        key=lambda x: (
            x["login_time"]
            if x["login_time"]
            else datetime.min.replace(
                tzinfo=PH_TZ
            )
        ),
        reverse=True
    )


    # Keep latest 50 cashier login sessions
    cashier_transactions = cashier_transactions[:50]

    # =====================================================
    # ADMIN ACTIVITIES DURING LOGIN
    # GROUPED BY LOGIN SESSION
    # =====================================================

    admin_activities = []

    # Get all admin login sessions
    admin_logs = [
        log for log in logs
        if log.role and log.role.lower() == "admin"
    ]

    # Get admin action records
    activity_logs = (
        AdminActivity.query
        .order_by(
            AdminActivity.created_at.asc()
        )
        .limit(500)
        .all()
    )

    # -----------------------------------------------------
    # GROUP ALL ACTIVITIES INTO THEIR LOGIN SESSION
    # -----------------------------------------------------

    for login_log in admin_logs:

        if not login_log.login_time:
            continue

        session_activities = []

        # ---------------------------------------------
        # LOGGED IN
        # ---------------------------------------------

        session_activities.append({
            "time": to_ph_time(login_log.login_time),
            "activity": "Logged In"
        })

        # ---------------------------------------------
        # ADMIN ACTIONS DURING THIS LOGIN SESSION
        # ---------------------------------------------

        for activity_log in activity_logs:

            # Must belong to the same admin
            if activity_log.admin_id != login_log.user_id:
                continue

            if not activity_log.created_at:
                continue

            # Activity must happen AFTER login
            if activity_log.created_at < login_log.login_time:
                continue

            # If logged out, activity must happen BEFORE logout
            if (
                login_log.logout_time
                and activity_log.created_at > login_log.logout_time
            ):
                continue

            session_activities.append({
                "time": to_ph_time(activity_log.created_at),
                "activity": activity_log.activity
            })

        # ---------------------------------------------
        # LOGGED OUT
        # ---------------------------------------------

        if login_log.logout_time:

            session_activities.append({
                "time": to_ph_time(login_log.logout_time),
                "activity": "Logged Out"
            })

        # ---------------------------------------------
        # SORT ACTIVITIES BY TIME
        # ---------------------------------------------

        session_activities.sort(
            key=lambda x: x["time"]
            if x["time"]
            else datetime.min.replace(tzinfo=PH_TZ)
        )

        # ---------------------------------------------
        # SESSION DATE
        # ---------------------------------------------

        session_date = to_ph_time(
            login_log.login_time
        )

        # ---------------------------------------------
        # LOGIN / LOGOUT TIME RANGE
        # ---------------------------------------------

        login_time_ph = to_ph_time(
            login_log.login_time
        )

        logout_time_ph = (
            to_ph_time(login_log.logout_time)
            if login_log.logout_time
            else None
        )

        # ---------------------------------------------
        # CREATE ONE ROW FOR THIS LOGIN SESSION
        # ---------------------------------------------

        admin_activities.append({
            "date": session_date,
            "login_time": login_time_ph,
            "logout_time": logout_time_ph,
            "activities": session_activities,
            "status": "Success"
        })

    # =====================================================
    # NEWEST LOGIN SESSION FIRST
    # =====================================================

    admin_activities.sort(
        key=lambda x: x["login_time"]
        if x["login_time"]
        else datetime.min.replace(tzinfo=PH_TZ),
        reverse=True
    )

    # Keep the most recent 50 LOGIN SESSIONS
    admin_activities = admin_activities[:50]

    return render_template(
        "admin/login_activity.html",
        logs=logs,
        cashier_transactions=cashier_transactions,
        admin_activities=admin_activities
    )
@admin_bp.route("/products")
@login_required
def products():
    if not admin_only():
        return redirect(url_for("cashier.dashboard"))

    keyword = request.args.get("search", "").strip()
    category_filter = request.args.get("category", "").strip()
    status = request.args.get("status", "").strip()

    query = Product.query.join(Category)

    if keyword:
        query = query.filter(
            or_(
                Product.name.ilike(f"%{keyword}%"),
                Product.barcode.ilike(f"%{keyword}%")
            )
        )

    if category_filter:
        query = query.filter(Category.name == category_filter)

    if status == "available":
        query = query.filter(Product.is_available.is_(True))
    elif status == "unavailable":
        query = query.filter(Product.is_available.is_(False))
    elif status == "lowstock":
        query = query.filter(Product.stock <= 5)

    products = query.order_by(Category.name.asc(), Product.name.asc()).all()
    categories = Category.query.order_by(Category.name.asc()).all()

    total_products = Product.query.count()
    available_products = Product.query.filter_by(is_available=True).count()
    unavailable_products = Product.query.filter_by(is_available=False).count()
    low_stock = Product.query.filter(Product.stock <= 5).count()

    best_seller = (
        db.session.query(
            Product.name,
            Product.image,
            func.sum(OrderItem.quantity).label("sold")
        )
        .join(OrderItem, Product.id == OrderItem.product_id)
        .join(Order, Order.id == OrderItem.order_id)
        .filter(Order.status == "Completed")
        .group_by(Product.id, Product.name, Product.image)
        .order_by(desc(func.sum(OrderItem.quantity)))
        .first()
    )

    return render_template(
        "admin/products.html",
        products=products,
        keyword=keyword,
        category=category_filter,
        status=status,
        categories=categories,
        total_products=total_products,
        available_products=available_products,
        unavailable_products=unavailable_products,
        low_stock=low_stock,
        best_seller=best_seller
    )



@admin_bp.route("/products/add", methods=["GET", "POST"])
@login_required
def add_product():
    if not admin_only():
        return redirect(url_for("cashier.dashboard"))

    if request.method == "POST":
        barcode = request.form.get("barcode", "").strip()
        name = request.form.get("name", "").strip()
        category_name = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()

        try:
            price = float(request.form.get("price", 0))
            stock = int(request.form.get("stock", 0))
        except ValueError:
            flash("Invalid price or stock value.", "danger")
            return redirect(url_for("admin.add_product"))

        is_available = request.form.get("is_available") == "1"

        if barcode:
            existing = Product.query.filter_by(barcode=barcode).first()
            if existing:
                flash("Barcode already exists!", "danger")
                return redirect(url_for("admin.add_product"))

        filename = "no-image.png"
        image = request.files.get("image")
        if image and image.filename != "":
            filename = secure_filename(image.filename)
            upload_folder = os.path.join(current_app.root_path, "static", "uploads")
            os.makedirs(upload_folder, exist_ok=True)
            image.save(os.path.join(upload_folder, filename))

        existing_category = Category.query.filter_by(name=category_name).first()
        if not existing_category:
            existing_category = Category(name=category_name)
            db.session.add(existing_category)
            db.session.flush()

        product = Product(
            barcode=barcode,
            name=name,
            category=existing_category,
            description=description,
            price=price,
            stock=stock,
            image=filename,
            is_available=is_available
        )

        db.session.add(product)
        db.session.commit()
        log_admin_activity(f'Added product "{product.name}"')
        flash("Product added successfully!", "success")
        return redirect(url_for("admin.products"))

    categories = Category.query.order_by(Category.name.asc()).all()
    return render_template("admin/add_product.html", categories=categories)
