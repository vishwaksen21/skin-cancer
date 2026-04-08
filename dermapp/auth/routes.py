from functools import wraps
from flask import redirect, url_for, flash, render_template, request, current_app
from flask_login import login_user, logout_user, login_required, current_user
from dermapp.auth import auth_bp
from dermapp.extensions import db
from dermapp.db_models import User


def role_required(role):
    """Decorator to restrict access by role."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for("auth.login"))
            if current_user.role != role:
                flash("Access denied: insufficient permissions.", "danger")
                return redirect(url_for("auth.login"))
            return f(*args, **kwargs)
        return decorated_function
    return decorator


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("auth.dashboard_redirect"))

    error = None
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        remember = bool(request.form.get("remember"))

        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user, remember=remember)
            flash(f"Welcome back, {user.name}!", "success")
            next_page = request.args.get("next")
            if user.is_doctor():
                return redirect(next_page or url_for("doctor.dashboard"))
            return redirect(next_page or url_for("customer.dashboard"))
        else:
            error = "Invalid email or password. Please try again."

    return render_template("auth/login.html", error=error)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("auth.dashboard_redirect"))

    error = None
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        role = request.form.get("role", "customer")
        doctor_code = request.form.get("doctor_code", "").strip()

        # Validations
        if not name or not email or not password:
            error = "All fields are required."
        elif len(name) < 2:
            error = "Name must be at least 2 characters."
        elif "@" not in email:
            error = "Please enter a valid email address."
        elif len(password) < 6:
            error = "Password must be at least 6 characters."
        elif password != confirm:
            error = "Passwords do not match."
        elif User.query.filter_by(email=email).first():
            error = "An account with this email already exists."
        elif role == "doctor" and doctor_code != current_app.config["DOCTOR_SECRET_CODE"]:
            error = "Invalid doctor verification code."
        else:
            user = User(name=name, email=email, role=role)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash(f"Account created! Welcome, {user.name}.", "success")
            if user.is_doctor():
                return redirect(url_for("doctor.dashboard"))
            return redirect(url_for("customer.dashboard"))

    return render_template("auth/register.html", error=error)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/dashboard")
@login_required
def dashboard_redirect():
    if current_user.is_doctor():
        return redirect(url_for("doctor.dashboard"))
    return redirect(url_for("customer.dashboard"))
