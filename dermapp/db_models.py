import secrets
from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from dermapp.extensions import db, login_manager


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="customer")  # 'customer' | 'doctor'
    api_token = db.Column(db.String(64), unique=True, index=True, default=lambda: secrets.token_urlsafe(32))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    reports = db.relationship(
        "Report", foreign_keys="Report.customer_id", backref="customer", lazy="dynamic"
    )
    doctor_notes = db.relationship(
        "DoctorNote", foreign_keys="DoctorNote.doctor_id", backref="doctor", lazy="dynamic"
    )
    # Doctor-patient relationship (doctors see only their assigned patients)
    assigned_reports = db.relationship(
        "Report", foreign_keys="Report.assigned_doctor_id", backref="assigned_doctor", lazy="dynamic"
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_doctor(self):
        return self.role == "doctor"

    def is_customer(self):
        return self.role == "customer"

    def __repr__(self):
        return f"<User {self.email} [{self.role}]>"


class Report(db.Model):
    __tablename__ = "reports"

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    assigned_doctor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    # Image
    image_filename = db.Column(db.String(256), nullable=False)

    # ML Prediction
    predicted_class = db.Column(db.String(50), nullable=True)   # e.g. 'mel'
    predicted_label = db.Column(db.String(100), nullable=True)  # e.g. 'Melanoma'
    confidence = db.Column(db.Float, nullable=True)              # 0.0 - 1.0
    all_probabilities = db.Column(db.Text, nullable=True)        # JSON string
    model_used = db.Column(db.String(100), nullable=True)

    # Status
    status = db.Column(db.String(30), default="pending")        # 'pending' | 'reviewed'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    notes = db.relationship("DoctorNote", backref="report", lazy="dynamic", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Report {self.id} [{self.predicted_class}] by Customer {self.customer_id}>"


class DoctorNote(db.Model):
    __tablename__ = "doctor_notes"

    id = db.Column(db.Integer, primary_key=True)
    report_id = db.Column(db.Integer, db.ForeignKey("reports.id"), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    comment = db.Column(db.Text, nullable=False)
    override_class = db.Column(db.String(50), nullable=True)   # Optional doctor override
    override_label = db.Column(db.String(100), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<DoctorNote {self.id} on Report {self.report_id}>"


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))
