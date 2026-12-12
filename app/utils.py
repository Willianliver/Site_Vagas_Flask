from datetime import timedelta, timezone
from functools import wraps
from urllib.parse import urlsplit

from flask import abort
from flask_login import current_user, login_required

from . import models

# Horário de Brasília (sem horário de verão desde 2019)
BRASILIA = timezone(timedelta(hours=-3))


def role_required(role):
    """Exige login e um papel específico ("company" ou "candidate")."""

    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if current_user.role != role:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator


def is_safe_next(target):
    """Aceita apenas caminhos internos no ?next=, evitando redirecionamento aberto."""
    if not target or not target.startswith("/") or target.startswith("//"):
        return False
    if "\\" in target or any(ord(char) < 32 for char in target):
        return False
    parts = urlsplit(target)
    return not parts.scheme and not parts.netloc


def format_money(value):
    return f"R$ {value:,}".replace(",", ".")


def salary_range(job):
    low, high = job.salary_min, job.salary_max
    if low and high:
        return f"{format_money(low)} a {format_money(high)}"
    if low:
        return f"A partir de {format_money(low)}"
    if high:
        return f"Até {format_money(high)}"
    return "A combinar"


def date_br(value):
    """O banco guarda UTC; a tela mostra a data de Brasília."""
    return value.replace(tzinfo=timezone.utc).astimezone(BRASILIA).strftime("%d/%m/%Y")


def register_template_filters(app):
    app.add_template_filter(salary_range)
    app.add_template_filter(date_br)
    app.context_processor(
        lambda: {
            "LEVELS": models.LEVELS,
            "WORK_MODES": models.WORK_MODES,
            "CONTRACTS": models.CONTRACTS,
            "APPLICATION_STATUSES": models.APPLICATION_STATUSES,
        }
    )
