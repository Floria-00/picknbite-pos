from flask import (
    Blueprint,
    render_template,
    request,
    jsonify,
    session,
    redirect,
    url_for,
    current_app,
    abort,
    flash
)

from flask_login import (
    login_required,
    current_user
)

from extensions import db

from models.product import Product
from models.order import Order
from models.order_item import OrderItem
from models.category import Category

cashier_bp = Blueprint(
    "cashier",
    __name__,
    url_prefix="/cashier"
)


# =====================================================
# CASHIER ACCESS CHECK
# =====================================================

def cashier_only():
    return (
        current_user.is_authenticated
        and current_user.role == "Cashier"
    )


# =====================================================
# CART HELPERS
# =====================================================

def get_cart():
    if "cart" not in session:
        session["cart"] = {}
    return session["cart"]


def save_cart(cart):
    session["cart"] = cart
    session.modified = True


def cart_summary(cart):
    items = list(cart.values())
    
    subtotal = sum(item["price"] * item["quantity"] for item in items)
    total = subtotal
    total_qty = sum(item["quantity"] for item in items)

    return {
        "cart": items,
        "subtotal": round(subtotal, 2),
        "total": round(total, 2),
        "total_items": total_qty
    }


# =====================================================
# DASHBOARD
# =====================================================

@cashier_bp.route("/dashboard")
@login_required
def dashboard():
    if not cashier_only():
        return redirect(url_for("admin.dashboard"))

    # Flash purchase success message if redirected from receipt print
    if request.args.get("success"):
        flash("Product purchased successfully!", "success")

    keyword = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()

    # Query all products regardless of availability or stock levels
    query = Product.query.join(Category)

    if keyword:
        query = query.filter(
            (Product.name.ilike(f"%{keyword}%")) |
            (Product.barcode.ilike(f"%{keyword}%"))
        )

    if category:
        query = query.filter(
            Category.name == category
        )

    products = query.order_by(
        Category.name.asc(),
        Product.name.asc()
    ).all()

    categories = Category.query.order_by(Category.name.asc()).all()

    return render_template(
        "cashier/dashboard.html",
        products=products,
        categories=categories,
        keyword=keyword,
        category=category
    )


# =====================================================
# GET CART
# =====================================================

@cashier_bp.route("/cart")
@login_required
def view_cart():
    if not cashier_only():
        return jsonify(success=False, message="Unauthorized"), 403

    return jsonify(
        success=True,
        **cart_summary(get_cart())
    )


# =====================================================
# ADD TO CART
# =====================================================

@cashier_bp.route("/cart/add", methods=["POST"])
@login_required
def add_to_cart():
    if not cashier_only():
        return jsonify(success=False, message="Unauthorized"), 403

    data = request.get_json() or {}

    product_id = data.get("product_id")
    if not product_id:
        return jsonify(success=False, message="Product ID required"), 400

    product = db.session.get(Product, int(product_id))

    if not product:
        return jsonify(success=False, message="Product not found"), 404

    if not product.is_available:
        return jsonify(success=False, message="Unavailable"), 400

    if product.stock <= 0:
        return jsonify(success=False, message="Out of stock"), 400

    cart = get_cart()
    pid = str(product.id)

    if pid in cart:
        if cart[pid]["quantity"] >= product.stock:
            return jsonify(
                success=False,
                message="Maximum stock reached."
            ), 400
        cart[pid]["quantity"] += 1
    else:
        cart[pid] = {
            "id": product.id,
            "name": product.name,
            "price": float(product.price),
            "quantity": 1,
            "image": product.image
        }

    save_cart(cart)

    return jsonify(
        success=True,
        message="Added to cart.",
        **cart_summary(cart)
    )


# =====================================================
# INCREASE QUANTITY
# =====================================================

@cashier_bp.route("/cart/increase/<int:product_id>", methods=["POST"])
@login_required
def increase_quantity(product_id):
    if not cashier_only():
        return jsonify(success=False, message="Unauthorized"), 403

    cart = get_cart()
    pid = str(product_id)

    if pid not in cart:
        return jsonify(success=False, message="Item not in cart."), 404

    product = db.session.get(Product, product_id)
    if not product:
        return jsonify(
            success=False,
            message="Product not found."
        ), 404

    if cart[pid]["quantity"] >= product.stock:
        return jsonify(
            success=False,
            message="Maximum stock reached."
        ), 400

    cart[pid]["quantity"] += 1
    save_cart(cart)

    return jsonify(
        success=True,
        **cart_summary(cart)
    )


# =====================================================
# DECREASE QUANTITY
# =====================================================

@cashier_bp.route("/cart/decrease/<int:product_id>", methods=["POST"])
@login_required
def decrease_quantity(product_id):
    if not cashier_only():
        return jsonify(success=False, message="Unauthorized"), 403

    cart = get_cart()
    pid = str(product_id)

    if pid not in cart:
        return jsonify(success=False, message="Item not in cart."), 404

    cart[pid]["quantity"] -= 1

    if cart[pid]["quantity"] <= 0:
        del cart[pid]

    save_cart(cart)

    return jsonify(
        success=True,
        **cart_summary(cart)
    )


# =====================================================
# REMOVE ITEM
# =====================================================

@cashier_bp.route("/cart/remove/<int:product_id>", methods=["POST"])
@login_required
def remove_item(product_id):
    if not cashier_only():
        return jsonify(success=False, message="Unauthorized"), 403

    cart = get_cart()
    pid = str(product_id)

    if pid in cart:
        del cart[pid]
        save_cart(cart)
        return jsonify(
            success=True,
            **cart_summary(cart)
        )
    
    return jsonify(success=False, message="Item not found in cart."), 404


# =====================================================
# CLEAR CART
# =====================================================

@cashier_bp.route("/cart/clear", methods=["POST"])
@login_required
def clear_cart():
    if not cashier_only():
        return jsonify(success=False, message="Unauthorized"), 403

    save_cart({})

    return jsonify(
        success=True,
        **cart_summary({})
    )


# ==========================================
# CHECKOUT
# ==========================================

@cashier_bp.route("/checkout", methods=["POST"])
@login_required
def checkout():
    if not cashier_only():
        return jsonify({
            "success": False,
            "message": "Unauthorized."
        }), 403

    cart = get_cart()

    if not cart:
        return jsonify({
            "success": False,
            "message": "Your cart is empty."
        }), 400

    # Step 1: Read customer & payment payload
    data = request.get_json() or {}

    customer_name = (
        data.get("customer_name", "").strip()
        or "Walk-in Customer"
    )
    customer_phone = (
        data.get("customer_phone", "").strip()
        or None
    )

    try:
        payment = float(data.get("payment", 0))
    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Invalid payment amount."
        }), 400

    cached_products = {}

    for item in cart.values():
        product = db.session.get(Product, item["id"])

        if not product:
            return jsonify({
                "success": False,
                "message": f'{item["name"]} no longer exists.'
            }), 404

        if product.stock < item["quantity"]:
            return jsonify({
                "success": False,
                "message": f'Not enough stock for {product.name}.'
            }), 400

        cached_products[item["id"]] = product

    subtotal = sum(item["price"] * item["quantity"] for item in cart.values())
    total = subtotal

    if payment < total:
        return jsonify({
            "success": False,
            "message": "Insufficient payment."
        }), 400

    change = payment - total

    try:
        # Step 2: Instantiating Order with customer fields
        order = Order(
            cashier_id=current_user.id,
            customer_name=customer_name,
            customer_phone=customer_phone,
            subtotal=subtotal,
            discount=0,
            tax=0,
            total=total,
            payment=payment,
            payment_method=data.get("payment_method", "Cash"),
            change=change,
            status="Completed"
        )

        db.session.add(order)
        db.session.flush()

        for item in cart.values():
            product = cached_products[item["id"]]

            item_price = float(item["price"])
            item_quantity = int(item["quantity"])

            order_item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                product_name=product.name,
                price=item_price,
                quantity=item_quantity,
                subtotal=item_price * item_quantity
            )

            db.session.add(order_item)

            product.stock -= item_quantity

            if product.stock <= 0:
                product.stock = 0
                product.is_available = False

        db.session.commit()

    except Exception:
        db.session.rollback()
        current_app.logger.exception("POS Transaction Execution Pipeline Interrupted: Checkout Failed")
        
        return jsonify(
            success=False,
            message="An unexpected error occurred while saving your transaction."
        ), 500

    save_cart({})

    return jsonify({
        "success": True,
        "order_id": order.id,
        "change": round(change, 2),
        "message": "Checkout completed successfully."
    })


# =====================================================
# RECEIPT
# =====================================================

@cashier_bp.route("/receipt/<int:order_id>")
@login_required
def receipt(order_id):
    if not cashier_only():
        return redirect(url_for("admin.dashboard"))

    order = db.session.get(Order, order_id)

    if order is None:
        abort(404)

    return render_template(
        "cashier/receipt.html",
        order=order
    )