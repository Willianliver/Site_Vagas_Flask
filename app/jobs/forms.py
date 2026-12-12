from flask_wtf import FlaskForm
from wtforms import IntegerField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, NumberRange, Optional, ValidationError

from ..models import CONTRACTS, LEVELS, WORK_MODES


class JobForm(FlaskForm):
    title = StringField("Título da vaga", validators=[DataRequired(), Length(max=120)])
    description = TextAreaField("Descrição", validators=[DataRequired(), Length(max=10000)])
    level = SelectField("Nível", choices=list(LEVELS.items()))
    work_mode = SelectField("Modalidade", choices=list(WORK_MODES.items()))
    contract = SelectField("Contrato", choices=list(CONTRACTS.items()))
    location = StringField("Local", validators=[Length(max=120)])
    salary_min = IntegerField(
        "Salário mínimo (R$)", validators=[Optional(), NumberRange(min=1, max=1_000_000)]
    )
    salary_max = IntegerField(
        "Salário máximo (R$)", validators=[Optional(), NumberRange(min=1, max=1_000_000)]
    )
    skills_text = StringField("Habilidades (separadas por vírgula)", validators=[Length(max=400)])
    submit = SubmitField("Salvar")

    def validate_salary_max(self, field):
        if field.data and self.salary_min.data and field.data < self.salary_min.data:
            raise ValidationError("O máximo deve ser maior ou igual ao mínimo.")
