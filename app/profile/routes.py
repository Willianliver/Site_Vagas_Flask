from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..models import Skill
from .forms import ProfileForm

bp = Blueprint("profile", __name__, url_prefix="/perfil")


@bp.route("/", methods=["GET", "POST"])
@login_required
def edit():
    # A rota não recebe id: cada pessoa só edita o próprio perfil.
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        for field in ("name", "headline", "about", "location", "website"):
            setattr(current_user, field, (getattr(form, field).data or "").strip())
        if current_user.is_candidate:
            current_user.skills = Skill.from_csv(form.skills_text.data)
        db.session.commit()
        flash("Perfil atualizado.", "success")
        return redirect(url_for("profile.edit"))
    if request.method == "GET":
        form.skills_text.data = ", ".join(skill.name for skill in current_user.skills)
    return render_template("profile/edit.html", form=form)
