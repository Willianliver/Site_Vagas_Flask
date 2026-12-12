from flask_wtf import FlaskForm
from wtforms import BooleanField, PasswordField, RadioField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError

from ..extensions import db
from ..models import ROLES, User


def normalize_email(value):
    return value.strip().lower() if value else value


class LoginForm(FlaskForm):
    email = StringField("E-mail", validators=[DataRequired()], filters=[normalize_email])
    password = PasswordField("Senha", validators=[DataRequired()])
    remember_me = BooleanField("Manter conectado")
    submit = SubmitField("Entrar")


class RegisterForm(FlaskForm):
    role = RadioField("Quero usar como", choices=list(ROLES.items()), default="candidate")
    name = StringField("Nome (ou nome da empresa)", validators=[DataRequired(), Length(max=120)])
    email = StringField(
        "E-mail",
        validators=[DataRequired(), Email(message="E-mail inválido."), Length(max=254)],
        filters=[normalize_email],
    )
    password = PasswordField(
        "Senha",
        validators=[DataRequired(), Length(min=8, max=128, message="Use de 8 a 128 caracteres.")],
    )
    confirm = PasswordField(
        "Repita a senha",
        validators=[DataRequired(), EqualTo("password", message="As senhas não conferem.")],
    )
    submit = SubmitField("Criar conta")

    def validate_email(self, field):
        if db.session.execute(db.select(User.id).filter_by(email=field.data)).first():
            raise ValidationError("Este e-mail já está cadastrado.")
