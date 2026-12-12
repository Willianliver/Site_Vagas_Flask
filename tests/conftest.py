import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models import Job, User

PASSWORD = "senha-de-teste"


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def make_user(app):
    def _make(role, email, name="Pessoa Teste"):
        with app.app_context():
            user = User(role=role, email=email, name=name)
            user.set_password(PASSWORD)
            db.session.add(user)
            db.session.commit()
            return user.id

    return _make


@pytest.fixture
def make_job(app):
    def _make(company_id, **fields):
        data = {
            "title": "Dev Python",
            "description": "Descrição",
            "level": "junior",
            "work_mode": "remote",
            "contract": "clt",
        } | fields
        with app.app_context():
            job = Job(company_id=company_id, **data)
            db.session.add(job)
            db.session.commit()
            return job.id

    return _make


@pytest.fixture
def login(client):
    def _login(email):
        client.post("/sair")
        return client.post("/entrar", data={"email": email, "password": PASSWORD})

    return _login


@pytest.fixture
def company(make_user):
    return make_user("company", "empresa@teste.example", "Empresa Teste")


@pytest.fixture
def candidate(make_user):
    return make_user("candidate", "candidato@teste.example", "Candidatura Teste")
