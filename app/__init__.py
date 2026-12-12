"""Application factory do Job Source Tech."""

import os

from flask import Flask, render_template
from sqlalchemy import event
from sqlalchemy.engine import Engine

from .config import Config
from .extensions import csrf, db, login_manager, migrate


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _record):
    """O SQLite ignora chaves estrangeiras (e o ON DELETE CASCADE) por padrão."""
    if type(dbapi_connection).__module__.startswith("sqlite3"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def create_app(config_object=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_object)

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("Defina SECRET_KEY no arquivo .env (veja .env.example).")

    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db, render_as_batch=True)  # batch: ALTER TABLE no SQLite
    login_manager.init_app(app)
    csrf.init_app(app)

    from . import cli, models, utils
    from .applications.routes import bp as applications_bp
    from .auth.routes import bp as auth_bp
    from .jobs.routes import bp as jobs_bp
    from .main.routes import bp as main_bp
    from .profile.routes import bp as profile_bp

    for blueprint in (main_bp, auth_bp, jobs_bp, applications_bp, profile_bp):
        app.register_blueprint(blueprint)

    utils.register_template_filters(app)
    cli.register_commands(app)

    for code, message in (
        (403, "Você não tem permissão para acessar esta página."),
        (404, "Página não encontrada."),
    ):
        app.register_error_handler(
            code,
            lambda error, code=code, message=message: (
                render_template("error.html", code=code, message=message),
                code,
            ),
        )

    return app
