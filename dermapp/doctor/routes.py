import json
from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from dermapp.doctor import doctor_bp
from dermapp.auth.routes import role_required
from dermapp.extensions import db
from dermapp.db_models import Report, DoctorNote, User
from dermapp.ml.predictor import CLASS_INFO, CLASSES


@doctor_bp.route("/dashboard")
@login_required
@role_required("doctor")
def dashboard():
    # Doctor sees reports assigned to them
    assigned_reports = (
        Report.query.filter_by(assigned_doctor_id=current_user.id)
        .order_by(Report.created_at.desc())
        .all()
    )
    # Unassigned reports (doctor can pick up)
    unassigned = (
        Report.query.filter_by(assigned_doctor_id=None)
        .order_by(Report.created_at.desc())
        .limit(10)
        .all()
    )

    total_assigned = len(assigned_reports)
    pending = sum(1 for r in assigned_reports if r.status == "pending")
    reviewed = total_assigned - pending

    return render_template(
        "doctor/dashboard.html",
        assigned_reports=assigned_reports[:5],
        unassigned=unassigned,
        total_assigned=total_assigned,
        pending=pending,
        reviewed=reviewed,
    )


@doctor_bp.route("/patients")
@login_required
@role_required("doctor")
def patients():
    page = request.args.get("page", 1, type=int)
    filter_status = request.args.get("status", "all")

    query = Report.query.filter_by(assigned_doctor_id=current_user.id)
    if filter_status == "pending":
        query = query.filter_by(status="pending")
    elif filter_status == "reviewed":
        query = query.filter_by(status="reviewed")

    reports = query.order_by(Report.created_at.desc()).paginate(page=page, per_page=10, error_out=False)
    return render_template(
        "doctor/patients.html",
        reports=reports,
        filter_status=filter_status,
        class_info_all=CLASS_INFO,
    )


@doctor_bp.route("/assign/<int:report_id>", methods=["POST"])
@login_required
@role_required("doctor")
def assign_report(report_id):
    report = Report.query.get_or_404(report_id)
    if report.assigned_doctor_id is None:
        report.assigned_doctor_id = current_user.id
        db.session.commit()
        flash("Patient report assigned to you.", "success")
    else:
        flash("This report is already assigned.", "warning")
    return redirect(url_for("doctor.review", report_id=report_id))


@doctor_bp.route("/review/<int:report_id>", methods=["GET", "POST"])
@login_required
@role_required("doctor")
def review(report_id):
    report = Report.query.get_or_404(report_id)

    # Doctor must be assigned or unassigned (can self-assign via review)
    if report.assigned_doctor_id and report.assigned_doctor_id != current_user.id:
        flash("This report is assigned to another doctor.", "danger")
        return redirect(url_for("doctor.dashboard"))

    if request.method == "POST":
        comment = request.form.get("comment", "").strip()
        override = request.form.get("override_class", "").strip()

        if not comment:
            flash("Please enter a comment before submitting.", "warning")
        else:
            # Auto-assign if unassigned
            if report.assigned_doctor_id is None:
                report.assigned_doctor_id = current_user.id

            override_label = CLASS_INFO.get(override, {}).get("label") if override else None

            note = DoctorNote(
                report_id=report.id,
                doctor_id=current_user.id,
                comment=comment,
                override_class=override if override else None,
                override_label=override_label,
            )
            db.session.add(note)
            report.status = "reviewed"
            db.session.commit()
            flash("Medical note submitted successfully.", "success")
            return redirect(url_for("doctor.review", report_id=report_id))

    all_probs = json.loads(report.all_probabilities) if report.all_probabilities else {}
    sorted_probs = sorted(all_probs.items(), key=lambda x: x[1], reverse=True)
    class_info = CLASS_INFO.get(report.predicted_class, {})
    notes = report.notes.order_by(DoctorNote.created_at.desc()).all()

    return render_template(
        "doctor/review.html",
        report=report,
        all_probs=all_probs,
        sorted_probs=sorted_probs,
        class_info=class_info,
        notes=notes,
        classes=CLASSES,
        class_info_all=CLASS_INFO,
    )
