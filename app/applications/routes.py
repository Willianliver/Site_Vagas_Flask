from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import APPLICATION_STATUSES, Application, Job
from ..utils import role_required
from .forms import ApplyForm

bp = Blueprint("applications", __name__)


@bp.post("/vagas/<int:job_id>/candidatar")
@role_required("candidate")
def apply(job_id):
    job = db.get_or_404(Job, job_id)
    if not job.is_open:
        abort(404)
    form = ApplyForm()
    if not form.validate_on_submit():
        flash("Não foi possível enviar: a mensagem tem no máximo 2000 caracteres.", "danger")
    elif job.application_of(current_user):
        flash("Você já se candidatou a esta vaga.", "warning")
    else:
        db.session.add(
            Application(
                job_id=job.id,
                candidate_id=current_user.id,
                message=(form.message.data or "").strip(),
            )
        )
        try:
            db.session.commit()
            flash("Candidatura enviada!", "success")
        except IntegrityError:  # dois cliques quase simultâneos
            db.session.rollback()
            flash("Você já se candidatou a esta vaga.", "warning")
    return redirect(url_for("jobs.detail", job_id=job_id))


@bp.get("/candidaturas")
@role_required("candidate")
def mine():
    applications = db.session.execute(
        db.select(Application)
        .filter_by(candidate_id=current_user.id)
        .order_by(Application.created_at.desc())
    ).scalars().all()
    return render_template("applications/mine.html", applications=applications)


@bp.post("/candidaturas/<int:application_id>/cancelar")
@role_required("candidate")
def cancel(application_id):
    application = db.get_or_404(Application, application_id)
    if application.candidate_id != current_user.id:
        abort(403)
    db.session.delete(application)
    db.session.commit()
    flash("Candidatura cancelada.", "info")
    return redirect(url_for("applications.mine"))


@bp.get("/vagas/<int:job_id>/candidatos")
@role_required("company")
def for_job(job_id):
    job = db.get_or_404(Job, job_id)
    if not job.is_owned_by(current_user):
        abort(403)
    applications = db.session.execute(
        db.select(Application).filter_by(job_id=job.id).order_by(Application.created_at)
    ).scalars().all()
    return render_template("applications/for_job.html", job=job, applications=applications)


@bp.post("/candidaturas/<int:application_id>/status")
@role_required("company")
def set_status(application_id):
    application = db.get_or_404(Application, application_id)
    if not application.job.is_owned_by(current_user):
        abort(403)
    status = request.form.get("status")
    if status not in APPLICATION_STATUSES:
        abort(400)
    application.status = status
    db.session.commit()
    flash("Status atualizado.", "success")
    return redirect(url_for("applications.for_job", job_id=application.job_id))
