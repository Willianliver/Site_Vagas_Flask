from datetime import datetime

import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models import Application, Job, Skill, User
from app.utils import date_br

JOB_FORM = {
    "title": "Back-end",
    "description": "Fazer APIs",
    "level": "mid",
    "work_mode": "remote",
    "contract": "pj",
    "location": "",
    "salary_min": "5000",
    "salary_max": "8000",
    "skills_text": "Python, Flask, python",
}


def count(app, model):
    with app.app_context():
        return db.session.scalar(db.select(db.func.count()).select_from(model))


# --- autenticação -----------------------------------------------------------

def test_register_stores_hashed_password(app, client):
    response = client.post("/cadastro", data={
        "role": "candidate", "name": "Ana", "email": " ANA@Teste.example ",
        "password": "segredo123", "confirm": "segredo123",
    })
    assert response.status_code == 302
    with app.app_context():
        user = db.session.scalar(db.select(User))
        assert user.email == "ana@teste.example"
        assert user.password_hash != "segredo123"
        assert user.check_password("segredo123")


def test_register_rejects_duplicate_email(app, client, candidate):
    response = client.post("/cadastro", data={
        "role": "company", "name": "Outra", "email": "candidato@teste.example",
        "password": "segredo123", "confirm": "segredo123",
    })
    assert "já está cadastrado" in response.text
    assert count(app, User) == 1


def test_wrong_password(client, candidate):
    response = client.post(
        "/entrar", data={"email": "candidato@teste.example", "password": "errada"}
    )
    assert "E-mail ou senha inválidos" in response.text


@pytest.mark.parametrize("target, expected", [
    ("/vagas/", "/vagas/"),
    ("https://malicioso.example", "/"),
    ("//malicioso.example", "/"),
    ("/\\malicioso.example", "/"),
])
def test_login_only_redirects_to_internal_paths(client, candidate, target, expected):
    response = client.post(
        "/entrar",
        query_string={"next": target},
        data={"email": "candidato@teste.example", "password": "senha-de-teste"},
    )
    assert response.headers["Location"] == expected


def test_post_without_csrf_token_is_rejected():
    class CsrfConfig(TestConfig):
        WTF_CSRF_ENABLED = True

    client = create_app(CsrfConfig).test_client()
    assert client.post("/sair").status_code == 400


# --- vagas ------------------------------------------------------------------

def test_company_publishes_job(app, client, company, login):
    login("empresa@teste.example")
    response = client.post("/vagas/nova", data=JOB_FORM)
    assert response.status_code == 302
    with app.app_context():
        job = db.session.scalar(db.select(Job))
        assert job.company_id == company
        assert [skill.name for skill in job.skills] == ["Flask", "Python"]
    page = client.get(response.headers["Location"]).text
    assert "R$ 5.000 a R$ 8.000" in page


def test_skills_are_reused_between_jobs(app, client, company, login):
    login("empresa@teste.example")
    client.post("/vagas/nova", data=JOB_FORM)
    client.post("/vagas/nova", data=JOB_FORM | {"skills_text": "PYTHON"})
    assert count(app, Skill) == 2


def test_salary_range_is_validated(app, client, company, login):
    login("empresa@teste.example")
    response = client.post("/vagas/nova", data=JOB_FORM | {"salary_max": "100"})
    assert "maior ou igual" in response.text
    assert count(app, Job) == 0


def test_candidate_cannot_publish(client, candidate, login):
    login("candidato@teste.example")
    assert client.post("/vagas/nova", data=JOB_FORM).status_code == 403


def test_anonymous_cannot_delete(app, client, company, make_job):
    job_id = make_job(company)
    response = client.post(f"/vagas/{job_id}/excluir")
    assert "/entrar" in response.headers["Location"]
    assert count(app, Job) == 1


@pytest.mark.parametrize("action", ["editar", "alternar", "excluir"])
def test_other_company_cannot_change_job(app, client, company, make_user, make_job, login, action):
    job_id = make_job(company)
    make_user("company", "outra@teste.example")
    login("outra@teste.example")
    assert client.post(f"/vagas/{job_id}/{action}", data=JOB_FORM).status_code == 403
    with app.app_context():
        job = db.session.get(Job, job_id)
        assert job.title == "Dev Python" and job.is_open


def test_owner_edits_job(app, client, company, make_job, login):
    job_id = make_job(company)
    login("empresa@teste.example")
    assert client.get(f"/vagas/{job_id}/editar").status_code == 200
    client.post(f"/vagas/{job_id}/editar", data=JOB_FORM)
    with app.app_context():
        assert db.session.get(Job, job_id).title == "Back-end"


def test_search_and_filters(client, company, make_job):
    make_job(company, title="Analista Java", level="senior")
    make_job(company, title="Dev Python", level="junior")

    page = client.get("/vagas/?q=java").text
    assert "Analista Java" in page and "Dev Python" not in page

    page = client.get("/vagas/?nivel=junior").text
    assert "Dev Python" in page and "Analista Java" not in page

    assert "0 vaga(s)" in client.get("/vagas/?q=%25").text  # "%" não é curinga


def test_pagination_keeps_filters(client, company, make_job):
    for _ in range(11):
        make_job(company)
    page = client.get("/vagas/?nivel=junior").text
    assert "1 de 2" in page
    assert "page=2" in page and "nivel=junior" in page


def test_closed_job_is_hidden(client, company, make_job):
    job_id = make_job(company, title="Vaga Fechada", is_open=False)
    assert "Vaga Fechada" not in client.get("/vagas/").text
    assert client.get(f"/vagas/{job_id}").status_code == 404


# --- candidaturas -----------------------------------------------------------

def test_application_flow(app, client, company, candidate, make_job, login):
    job_id = make_job(company)
    login("candidato@teste.example")
    for _ in range(2):  # a segunda tentativa não duplica
        client.post(f"/vagas/{job_id}/candidatar", data={"message": "Oi"})
    assert count(app, Application) == 1
    assert "Enviada" in client.get("/candidaturas").text

    login("empresa@teste.example")
    assert "candidato@teste.example" in client.get(f"/vagas/{job_id}/candidatos").text
    with app.app_context():
        application_id = db.session.scalar(db.select(Application.id))
    client.post(f"/candidaturas/{application_id}/status", data={"status": "approved"})

    login("candidato@teste.example")
    assert "Aprovada" in client.get("/candidaturas").text


def test_cannot_apply_to_closed_job(app, client, company, candidate, make_job, login):
    job_id = make_job(company, is_open=False)
    login("candidato@teste.example")
    assert client.post(f"/vagas/{job_id}/candidatar").status_code == 404
    assert count(app, Application) == 0


def test_applications_are_private(app, client, company, candidate, make_user, make_job, login):
    job_id = make_job(company)
    login("candidato@teste.example")
    client.post(f"/vagas/{job_id}/candidatar")
    with app.app_context():
        application_id = db.session.scalar(db.select(Application.id))

    make_user("company", "outra@teste.example")
    login("outra@teste.example")
    assert client.get(f"/vagas/{job_id}/candidatos").status_code == 403
    response = client.post(f"/candidaturas/{application_id}/status", data={"status": "rejected"})
    assert response.status_code == 403

    make_user("candidate", "outro@teste.example")
    login("outro@teste.example")
    assert client.post(f"/candidaturas/{application_id}/cancelar").status_code == 403
    assert count(app, Application) == 1


def test_deleting_job_removes_applications(app, client, company, candidate, make_job, login):
    job_id = make_job(company)
    login("candidato@teste.example")
    client.post(f"/vagas/{job_id}/candidatar")
    login("empresa@teste.example")
    client.post(f"/vagas/{job_id}/excluir")
    assert count(app, Job) == 0
    assert count(app, Application) == 0


# --- perfil e páginas -------------------------------------------------------

def test_profile_update_rejects_javascript_url(app, client, candidate, login):
    login("candidato@teste.example")
    data = {"name": "Novo Nome", "website": "javascript:alert(1)", "skills_text": "Go"}
    assert "URL completa" in client.post("/perfil/", data=data).text

    client.post("/perfil/", data=data | {"website": "https://portfolio.example"})
    with app.app_context():
        user = db.session.get(User, candidate)
        assert user.name == "Novo Nome"
        assert [skill.name for skill in user.skills] == ["Go"]


def test_candidate_profile_is_not_public(client, company, candidate):
    assert client.get(f"/empresas/{company}").status_code == 200
    assert client.get(f"/empresas/{candidate}").status_code == 404


def test_pages_render_for_each_role(client, company, candidate, make_job, login):
    job_id = make_job(company)
    for url in ("/", "/vagas/", f"/vagas/{job_id}", "/entrar", "/cadastro"):
        assert client.get(url).status_code == 200, url
    login("empresa@teste.example")
    for url in ("/", "/vagas/minhas", "/vagas/nova", f"/vagas/{job_id}", "/perfil/"):
        assert client.get(url).status_code == 200, url
    login("candidato@teste.example")
    for url in ("/", "/candidaturas", f"/vagas/{job_id}", "/perfil/"):
        assert client.get(url).status_code == 200, url


def test_seed_command_runs_once(app):
    runner = app.test_cli_runner()
    assert runner.invoke(args=["seed"]).exit_code == 0
    assert count(app, Job) == 5
    assert runner.invoke(args=["seed"]).exit_code != 0


def test_dates_are_shown_in_brasilia_time():
    assert date_br(datetime(2026, 1, 2, 1, 0)) == "01/01/2026"
