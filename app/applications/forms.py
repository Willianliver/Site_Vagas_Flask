from flask_wtf import FlaskForm
from wtforms import SubmitField, TextAreaField
from wtforms.validators import Length


class ApplyForm(FlaskForm):
    message = TextAreaField("Mensagem para a empresa (opcional)", validators=[Length(max=2000)])
    submit = SubmitField("Candidatar-se")
