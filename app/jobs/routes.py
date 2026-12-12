from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user

from ..applications.forms import ApplyForm
from ..extensions import db
from ..models import CONTRACTS, LEVELS, WORK_MODES, Job, Skill, User
from ..utils import role_required
from .forms import JobForm

bp = Blueprint("jobs", __name__, url_prefix="/vagas")


def get_own_job_or_abort(job_id):
    job = db.get_or_404(Job, job_id)
    if not job.is_owned_by(current_user):
        abort(403)
    return job


def fill_job(job, form):
    for field in ("title", "description", "level", "work_mode", "contract",
                  "location", "salary_min", "salary_max"):
        value = getattr(form, field).data
        setattr(job, field, value.strip() if isinstance(value, str) else value)
    job.skills = Skill.from_csv(form.skills_text.data)


@bp.get("/")
def index():
    query = db.select(Job).join(Job.company).where(Job.is_open)

    term = request.args.get("q", "").strip()
    if term:
        # autoescape: "%" e "_" digitados são tratados como texto, não como curinga
        query = query.where(
            db.or_(
                Job.title.icontains(term, autoescape=True),
                Job.description.icontains(term, autoescape=True),
                User.name.icontains(term, autoescape=True),
                Job.skills.any(Skill.name.icontains(term, autoescape=True)),
            )
        )

    for param, column, options in (
        ("nivel", Job.level, LEVELS),
        ("modalidade", Job.work_mode, WORK_MODES),
        ("contrato", Job.contract, CONTRACTS),
    ):
        value = request.args.get(param)
        if value in options:
            query = query.where(column == value)

    pagination = db.paginate(
        query.order_by(Job.created_at.desc(), Job.id.desc()),
        per_page=current_app.config["JOBS_PER_PAGE"],
        max_per_page=current_app.config["JOBS_PER_PAGE"],
        error_out=False,
    )
    filters = {
        key: value
        for key, value in request.args.items()
        if key in ("q", "nivel", "modalidade", "contrato") and value
    }
    return render_template("jobs/index.html", pagination=pagination, filters=filters)


@bp.get("/<int:job_id>")
def detail(job_id):
    job = db.get_or_404(Job, job_id)
    application = job.application_of(current_user)
    # Vaga encerrada: só a dona e quem já se candidatou continuam vendo.
    if not (job.is_open or job.is_owned_by(current_user) or application):
        abort(404)
    return render_template(
        "jobs/detail.html", job=job, application=application, apply_form=ApplyForm()
    )


@bp.get("/minhas")
@role_required("company")
def mine():
    jobs = db.session.execute(
        db.select(Job).filter_by(company_id=current_user.id).order_by(Job.created_at.desc())
    ).scalars().all()
    return render_template("jobs/mine.html", jobs=jobs)


@bp.route("/nova", methods=["GET", "POST"])
@role_required("company")
def create():
    form = JobForm()
    if form.validate_on_submit():
        job = Job(company_id=current_user.id)
        with db.session.no_autoflush:  # a vaga ainda está incompleta
            db.session.add(job)
            fill_job(job, form)
        db.session.commit()
        flash("Vaga publicada.", "success")
        return redirect(url_for("jobs.detail", job_id=job.id))
    return render_template("jobs/form.html", form=form, heading="Publicar vaga")


@bp.route("/<int:job_id>/editar", methods=["GET", "POST"])
@role_required("company")
def edit(job_id):
    job = get_own_job_or_abort(job_id)
    form = JobForm(obj=job)
    if form.validate_on_submit():
        fill_job(job, form)
        db.session.commit()
        flash("Vaga atualizada.", "success")
        return redirect(url_for("jobs.detail", job_id=job.id))
    if request.method == "GET":
        form.skills_text.data = ", ".join(skill.name for skill in job.skills)
    return render_template("jobs/form.html", form=form, heading="Editar vaga")


@bp.post("/<int:job_id>/alternar")
@role_required("company")
def toggle(job_id):
    job = get_own_job_or_abort(job_id)
    job.is_open = not job.is_open
    db.session.commit()
    flash("Vaga reaberta." if job.is_open else "Vaga encerrada.", "info")
    return redirect(url_for("jobs.mine"))


@bp.post("/<int:job_id>/excluir")
@role_required("company")
def delete(job_id):
    job = get_own_job_or_abort(job_id)
    db.session.delete(job)
    db.session.commit()
    flash("Vaga excluída.", "info")
    return redirect(url_for("jobs.mine"))
