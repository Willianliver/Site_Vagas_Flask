from flask import Blueprint, abort, render_template

from ..extensions import db
from ..models import Job, User

bp = Blueprint("main", __name__)


@bp.get("/")
def home():
    jobs = db.session.execute(
        db.select(Job).where(Job.is_open).order_by(Job.created_at.desc()).limit(5)
    ).scalars().all()
    return render_template("main/home.html", jobs=jobs)


@bp.get("/empresas/<int:company_id>")
def company(company_id):
    # Perfis de candidatos não são públicos.
    user = db.session.get(User, company_id)
    if user is None or not user.is_company:
        abort(404)
    jobs = db.session.execute(
        db.select(Job)
        .where(Job.company_id == user.id, Job.is_open)
        .order_by(Job.created_at.desc())
    ).scalars().all()
    return render_template("main/company.html", company=user, jobs=jobs)
