from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, TextAreaField
from wtforms.validators import URL, DataRequired, Length, Optional


class ProfileForm(FlaskForm):
    name = StringField("Nome", validators=[DataRequired(), Length(max=120)])
    headline = StringField("Título profissional / slogan", validators=[Length(max=160)])
    about = TextAreaField("Sobre", validators=[Length(max=5000)])
    location = StringField("Cidade", validators=[Length(max=120)])
    # URL() não aceita "javascript:", que viraria um link perigoso no perfil
    website = StringField(
        "Site ou portfólio",
        validators=[Optional(), URL(message="Informe uma URL completa (https://...)."), Length(max=200)],
    )
    skills_text = StringField("Habilidades (separadas por vírgula)", validators=[Length(max=400)])
    submit = SubmitField("Salvar")
