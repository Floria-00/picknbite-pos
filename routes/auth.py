from datetime import datetime, timezone

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
)

from flask_login import (
    login_user,
    logout_user,
    current_user,
)

from werkzeug.security import check_password_hash

from extensions import db
from models.user import User
from models.login_activity import LoginActivity


auth_bp = Blueprint("auth", __name__)


# =====================================================
# HELPER FUNCTIONS
# =====================================================

def redirect_by_role(user):
    role = (user.role or "").lower()

    if role == "admin":
        return redirect(url_for("admin.dashboard"))

    elif role == "cashier":
        return redirect(url_for("cashier.dashboard"))

    else:
        flash("Invalid account role.", "danger")
        return redirect(url_for("auth.logout"))


# =====================================================
# LOGIN
# =====================================================

@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    # Already logged in
    if current_user.is_authenticated:
        return redirect_by_role(current_user)

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        remember = request.form.get("remember") == "1"

        # Empty fields
        if not username or not password:
            flash(
                "Please enter username and password.",
                "warning"
            )
            return redirect(url_for("auth.login"))

        # Find user
        user = User.query.filter_by(
            username=username
        ).first()

        # Account doesn't exist
        if user is None:
            flash(
                "Invalid username or password.",
                "danger"
            )
            return redirect(url_for("auth.login"))

        # Disabled account
        if not user.status:
            flash(
                "Your account has been disabled. "
                "Contact administrator.",
                "danger"
            )
            return redirect(url_for("auth.login"))

        # Check password
        if not check_password_hash(
            user.password,
            password
        ):
            flash(
                "Invalid username or password.",
                "danger"
            )
            return redirect(url_for("auth.login"))

        # =================================================
        # LOGIN USER & RECORD ACTIVITY
        # =================================================

        login_user(
            user,
            remember=remember
        )

        login_time = datetime.now(timezone.utc)

        user.last_login = login_time

        # =================================================
        # CREATE NEW LOGIN ACTIVITY RECORD
        # =================================================

        login_activity = LoginActivity(
            user_id=user.id,
            username=user.username,
            fullname=user.fullname,
            role=user.role,
            login_time=login_time,
            logout_time=None,
            status="Active",
            created_at=login_time
        )

        db.session.add(login_activity)
        db.session.commit()

        # Save login activity ID
        # so logout can update this exact record.
        session["login_activity_id"] = login_activity.id

        flash(
            f"Welcome, {user.fullname}!",
            "success"
        )

        return redirect_by_role(user)

    # =================================================
    # LAST USER
    # =================================================

    last_user = (
        User.query
        .filter(User.last_login != None)
        .order_by(User.last_login.desc())
        .first()
    )

    return render_template(
        "auth/login.html",
        last_user=last_user
    )


# =====================================================
# FORGOT PASSWORD
# =====================================================

@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():

    if request.method == "POST":

        flash(
            "Password reset is handled by the administrator "
            "for this offline system.",
            "info"
        )

        return redirect(
            url_for("auth.login")
        )

    return render_template(
        "auth/forgot_password.html"
    )


# =====================================================
# LOGOUT
# =====================================================

@auth_bp.route("/logout")
def logout():

    # Get the login activity record for this login session
    login_activity_id = session.get(
        "login_activity_id"
    )

    login_activity = None

    # -------------------------------------------------
    # 1. Try to find the exact login record
    # -------------------------------------------------

    if login_activity_id:

        login_activity = db.session.get(
            LoginActivity,
            login_activity_id
        )

    # -------------------------------------------------
    # 2. Fallback:
    # Find the latest active login of the current user
    # -------------------------------------------------

    if (
        not login_activity
        and current_user.is_authenticated
    ):

        login_activity = (
            LoginActivity.query
            .filter(
                LoginActivity.user_id == current_user.id,
                LoginActivity.logout_time.is_(None),
                LoginActivity.status == "Active"
            )
            .order_by(
                LoginActivity.login_time.desc()
            )
            .first()
        )

    # -------------------------------------------------
    # 3. RECORD LOGOUT DATE AND TIME
    # -------------------------------------------------

    if login_activity:

        logout_time = datetime.now(
            timezone.utc
        )

        login_activity.logout_time = logout_time
        login_activity.status = "Logged Out"

        db.session.commit()

        print(
            f"LOGOUT RECORDED: "
            f"{login_activity.username} - "
            f"{logout_time}"
        )

    # -------------------------------------------------
    # 4. Remove login activity ID from session
    # -------------------------------------------------

    session.pop(
        "login_activity_id",
        None
    )

    # -------------------------------------------------
    # 5. Logout Flask-Login user
    # -------------------------------------------------

    logout_user()

    flash(
        "You have been logged out successfully.",
        "info"
    )

    return redirect(
        url_for("auth.login")
    )