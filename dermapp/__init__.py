import os
from flask import Flask
from config import Config
from dermapp.extensions import db, login_manager


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    # Ensure instance and upload folders exist
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Init extensions
    db.init_app(app)
    login_manager.init_app(app)

    # Register blueprints
    from dermapp.auth import auth_bp
    from dermapp.customer import customer_bp
    from dermapp.doctor import doctor_bp
    from dermapp.api import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(customer_bp, url_prefix="/customer")
    app.register_blueprint(doctor_bp, url_prefix="/doctor")
    app.register_blueprint(api_bp, url_prefix="/api")

    # Root redirect
    from flask import redirect, url_for
    from flask_login import current_user

    @app.route("/")
    def index():
        if current_user.is_authenticated:
            if current_user.is_doctor():
                return redirect(url_for("doctor.dashboard"))
            return redirect(url_for("customer.dashboard"))
        return redirect(url_for("auth.login"))

    # Create tables
    with app.app_context():
        import dermapp.db_models  # noqa: register models
        db.create_all()

    return app
