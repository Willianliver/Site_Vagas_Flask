from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from ..extensions import db
from ..models import User
from ..utils import is_safe_next
from .forms import LoginForm, RegisterForm

bp = Blueprint("auth", __name__)


@bp.route("/cadastro", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))
    form = RegisterForm()
    if form.validate_on_submit():
        user = User(role=form.role.data, name=form.name.data.strip(), email=form.email.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash("Conta criada! Complete o seu perfil.", "success")
        return redirect(url_for("profile.edit"))
    return render_template("auth/register.html", form=form)


@bp.route("/entrar", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))
    form = LoginForm()
    if form.validate_on_submit():
        user = db.session.execute(
            db.select(User).filter_by(email=form.email.data)
        ).scalar_one_or_none()
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember_me.data)
            target = request.args.get("next")
            return redirect(target if is_safe_next(target) else url_for("main.home"))
        # Mensagem genérica: não revela se o e-mail existe.
        flash("E-mail ou senha inválidos.", "danger")
    return render_template("auth/login.html", form=form)


@bp.post("/sair")
@login_required
def logout():
    logout_user()
    flash("Você saiu da sua conta.", "info")
    return redirect(url_for("main.home"))
