import os
import uuid
import json
from datetime import datetime
from flask import render_template, redirect, url_for, flash, request, current_app, jsonify
from flask_login import login_required, current_user
from PIL import Image

from dermapp.customer import customer_bp
from dermapp.auth.routes import role_required
from dermapp.extensions import db
from dermapp.db_models import Report, DoctorNote, User
from dermapp.ml.predictor import get_predictor, CLASS_INFO, CLASSES


def allowed_file(filename):
    allowed = current_app.config["ALLOWED_EXTENSIONS"]
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed


@customer_bp.route("/dashboard")
@login_required
@role_required("customer")
def dashboard():
    reports = (
        Report.query.filter_by(customer_id=current_user.id)
        .order_by(Report.created_at.desc())
        .limit(5)
        .all()
    )
    total_scans = Report.query.filter_by(customer_id=current_user.id).count()
    reviewed = Report.query.filter_by(customer_id=current_user.id, status="reviewed").count()
    pending = total_scans - reviewed

    return render_template(
        "customer/dashboard.html",
        reports=reports,
        total_scans=total_scans,
        reviewed=reviewed,
        pending=pending,
    )


@customer_bp.route("/scan", methods=["GET", "POST"])
@login_required
@role_required("customer")
def scan():
    if request.method == "POST":
        # Handle file upload or base64 from camera
        image_data = None
        filename = None

        if "image_file" in request.files and request.files["image_file"].filename:
            file = request.files["image_file"]
            if not allowed_file(file.filename):
                flash("Invalid file type. Please upload PNG, JPG, or WEBP.", "danger")
                return redirect(url_for("customer.scan"))
            ext = file.filename.rsplit(".", 1)[1].lower()
            filename = f"{uuid.uuid4().hex}.{ext}"
            save_path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
            file.save(save_path)
            image_data = Image.open(save_path)

        elif request.form.get("camera_image"):
            import base64
            import re
            data_url = request.form.get("camera_image")
            # Strip data:image/...;base64, prefix
            match = re.match(r"data:image/(\w+);base64,(.*)", data_url, re.DOTALL)
            if not match:
                flash("Invalid camera image data.", "danger")
                return redirect(url_for("customer.scan"))
            ext = match.group(1)
            raw = base64.b64decode(match.group(2))
            filename = f"{uuid.uuid4().hex}.{ext}"
            save_path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
            with open(save_path, "wb") as f:
                f.write(raw)
            image_data = Image.open(save_path)
        else:
            flash("Please upload an image or capture one with your camera.", "warning")
            return redirect(url_for("customer.scan"))

        # Run prediction
        predictor = get_predictor()
        heatmap_filename = f"heatmap_{filename}"
        heatmap_path = os.path.join(current_app.config["UPLOAD_FOLDER"], heatmap_filename)
        result = predictor.predict(image_data, save_heatmap_path=heatmap_path)

        if "error" in result:
            flash(f"Prediction error: {result['error']}", "danger")
            return redirect(url_for("customer.scan"))

        # Save report
        report = Report(
            customer_id=current_user.id,
            image_filename=filename,
            predicted_class=result["class"],
            predicted_label=result["label"],
            confidence=result["confidence"],
            all_probabilities=json.dumps(result["all_probabilities"]),
            model_used=result["model_used"],
            status="pending",
        )
        db.session.add(report)
        db.session.commit()

        return redirect(url_for("customer.result", report_id=report.id))

    return render_template("customer/scan.html")


@customer_bp.route("/result/<int:report_id>")
@login_required
@role_required("customer")
def result(report_id):
    report = Report.query.filter_by(id=report_id, customer_id=current_user.id).first_or_404()
    all_probs = json.loads(report.all_probabilities) if report.all_probabilities else {}
    
    # Sort probabilities descending for chart display
    sorted_probs = sorted(all_probs.items(), key=lambda x: x[1], reverse=True)
    class_info = CLASS_INFO.get(report.predicted_class, {})
    notes = report.notes.order_by(DoctorNote.created_at.desc()).all()

    return render_template(
        "customer/result.html",
        report=report,
        all_probs=all_probs,
        sorted_probs=sorted_probs,
        class_info=class_info,
        notes=notes,
        classes=CLASSES,
        class_info_all=CLASS_INFO,
    )


@customer_bp.route("/history")
@login_required
@role_required("customer")
def history():
    page = request.args.get("page", 1, type=int)
    reports = (
        Report.query.filter_by(customer_id=current_user.id)
        .order_by(Report.created_at.desc())
        .paginate(page=page, per_page=10, error_out=False)
    )
    return render_template("customer/history.html", reports=reports, class_info_all=CLASS_INFO)
