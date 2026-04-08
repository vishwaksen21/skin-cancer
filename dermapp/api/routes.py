import os
import uuid
from flask import request, jsonify, current_app
from flask_login import login_required, current_user
from PIL import Image

from dermapp.api import api_bp
from dermapp.ml.predictor import get_predictor


def allowed_file(filename):
    allowed = current_app.config["ALLOWED_EXTENSIONS"]
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed


@api_bp.route("/predict", methods=["POST"])
@login_required
def predict():
    """REST endpoint: POST multipart/form-data with 'image' field."""
    if "image" not in request.files:
        return jsonify({"error": "No image file provided"}), 400

    file = request.files["image"]
    if not file.filename or not allowed_file(file.filename):
        return jsonify({"error": "Invalid file type"}), 400

    try:
        ext = file.filename.rsplit(".", 1)[1].lower()
        filename = f"{uuid.uuid4().hex}.{ext}"
        save_path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
        file.save(save_path)

        img = Image.open(save_path)
        predictor = get_predictor()
        heatmap_filename = f"heatmap_{filename}"
        heatmap_path = os.path.join(current_app.config["UPLOAD_FOLDER"], heatmap_filename)
        result = predictor.predict(img, save_heatmap_path=heatmap_path)

        if "error" in result:
            return jsonify({"error": result["error"]}), 500

        return jsonify({
            "class": result["class"],
            "label": result["label"],
            "risk": result["risk"],
            "confidence": result["confidence"],
            "confidence_pct": result["confidence_pct"],
            "all_probabilities": result["all_probabilities"],
            "description": result["description"],
            "causes": result["causes"],
            "recommendation": result["recommendation"],
            "model_used": result["model_used"],
            "saved_filename": filename,
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@api_bp.route("/report/<int:report_id>")
@login_required
def get_report(report_id):
    from dermapp.db_models import Report
    import json

    report = Report.query.get_or_404(report_id)
    if not current_user.is_doctor() and report.customer_id != current_user.id:
        return jsonify({"error": "Access denied"}), 403

    return jsonify({
        "id": report.id,
        "predicted_class": report.predicted_class,
        "predicted_label": report.predicted_label,
        "confidence": report.confidence,
        "all_probabilities": json.loads(report.all_probabilities) if report.all_probabilities else {},
        "status": report.status,
        "created_at": report.created_at.isoformat(),
    })


@api_bp.route("/health")
def health():
    return jsonify({"status": "ok"})


@api_bp.route("/report/<int:report_id>/pdf")
@login_required
def download_pdf(report_id):
    from dermapp.db_models import Report
    from dermapp.ml.predictor import CLASS_INFO
    from weasyprint import HTML
    from flask import render_template, Response
    from datetime import datetime
    import os

    report = Report.query.get_or_404(report_id)
    if not current_user.is_doctor() and report.customer_id != current_user.id:
        return jsonify({"error": "Access denied"}), 403

    class_info = CLASS_INFO.get(report.predicted_class, {})
    notes = report.notes.all()
    
    # Needs absolute path for local file rendering in WeasyPrint
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    original_img_path = f"file://{os.path.join(upload_dir, report.image_filename)}"
    heatmap_img_path = f"file://{os.path.join(upload_dir, 'heatmap_' + report.image_filename)}"

    rendered_html = render_template(
        "report_pdf.html",
        report=report,
        class_info=class_info,
        notes=notes,
        current_time=datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
        original_img_path=original_img_path,
        heatmap_img_path=heatmap_img_path
    )
    
    pdf_bytes = HTML(string=rendered_html).write_pdf()
    
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": f"attachment;filename=DermAI_Report_{report.id}.pdf"}
    )

