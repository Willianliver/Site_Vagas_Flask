import secrets

import click

from .extensions import db
from .models import Application, Job, Skill, User

DEMO_COMPANIES = [
    ("Nuvem Azul Sistemas", "contato@nuvemazul.example", "Recife, PE"),
    ("Pixel Forja", "vagas@pixelforja.example", "São Paulo, SP"),
]

# empresa, título, nível, modalidade, contrato, mínimo, máximo, habilidades
DEMO_JOBS = [
    (0, "Desenvolvedor(a) Back-end Python", "mid", "remote", "clt", 7000, 9500, "Python, Flask, SQL"),
    (0, "Estágio em Desenvolvimento Web", "intern", "hybrid", "internship", 1500, 1800, "HTML, CSS, Python"),
    (0, "Pessoa Engenheira de Dados", "senior", "remote", "pj", 14000, 18000, "Python, SQL, Airflow"),
    (1, "Front-end React Júnior", "junior", "onsite", "clt", 3500, 4500, "JavaScript, React, CSS"),
    (1, "DevOps Pleno", "mid", "hybrid", "pj", None, None, "Docker, Linux, AWS"),
]


def register_commands(app):
    @app.cli.command("seed")
    def seed():
        """Cria dados fictícios em um banco vazio."""
        if db.session.execute(db.select(User.id).limit(1)).first():
            raise click.ClickException("O banco já tem usuários; nada foi alterado.")

        # Senha aleatória por execução: nenhuma senha conhecida fica no repositório.
        password = secrets.token_urlsafe(9)

        def make_user(role, name, email, **fields):
            user = User(role=role, name=name, email=email, **fields)
            user.set_password(password)
            db.session.add(user)
            return user

        companies = [
            make_user("company", name, email, location=city, about=f"{name} é uma empresa fictícia.")
            for name, email, city in DEMO_COMPANIES
        ]
        candidate = make_user(
            "candidate",
            "Alex Demo",
            "alex@candidato.example",
            headline="Desenvolvedor(a) Python Júnior",
        )
        candidate.skills = Skill.from_csv("Python, Flask, SQL")

        jobs = []
        for company, title, level, mode, contract, low, high, skills in DEMO_JOBS:
            job = Job(
                company=companies[company],
                title=title,
                level=level,
                work_mode=mode,
                contract=contract,
                salary_min=low,
                salary_max=high,
                location=companies[company].location,
                description=f"Vaga fictícia para {title}.\n\nTrabalhe com {skills}.",
            )
            db.session.add(job)
            job.skills = Skill.from_csv(skills)
            jobs.append(job)

        db.session.add(
            Application(job=jobs[0], candidate=candidate, message="Tenho interesse na vaga!")
        )
        db.session.commit()

        click.echo("Dados de demonstração criados. Contas:")
        for user in [*companies, candidate]:
            click.echo(f"  {user.email}")
        click.echo(f"Senha de todas: {password}")
