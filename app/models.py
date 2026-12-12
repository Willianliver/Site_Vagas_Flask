from datetime import datetime, timezone

from flask_login import UserMixin
from sqlalchemy import ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager

# Valor gravado no banco -> texto exibido na interface
ROLES = {"candidate": "Candidato", "company": "Empresa"}
LEVELS = {"intern": "Estágio", "junior": "Júnior", "mid": "Pleno", "senior": "Sênior"}
WORK_MODES = {"remote": "Remoto", "hybrid": "Híbrido", "onsite": "Presencial"}
CONTRACTS = {"clt": "CLT", "pj": "PJ", "internship": "Estágio"}
APPLICATION_STATUSES = {
    "sent": "Enviada",
    "review": "Em análise",
    "approved": "Aprovada",
    "rejected": "Recusada",
}


def utcnow():
    return datetime.now(timezone.utc)


user_skills = db.Table(
    "user_skills",
    db.Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    db.Column("skill_id", ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True),
)

job_skills = db.Table(
    "job_skills",
    db.Column("job_id", ForeignKey("jobs.id", ondelete="CASCADE"), primary_key=True),
    db.Column("skill_id", ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True),
)


class Skill(db.Model):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(40), unique=True)

    @staticmethod
    def from_csv(text):
        """Converte "Python, Flask" em objetos Skill, reaproveitando os existentes."""
        names = {}
        for raw in (text or "").split(","):
            name = " ".join(raw.split())[:40]
            if name:
                names.setdefault(name.lower(), name)

        skills = []
        for key, name in names.items():
            skill = db.session.execute(
                db.select(Skill).where(db.func.lower(Skill.name) == key)
            ).scalar_one_or_none()
            skills.append(skill or Skill(name=name))
        return skills


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    role: Mapped[str] = mapped_column(String(20))
    name: Mapped[str] = mapped_column(String(120))  # nome da pessoa ou da empresa
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(256))
    headline: Mapped[str] = mapped_column(String(160), default="")
    about: Mapped[str] = mapped_column(Text, default="")
    location: Mapped[str] = mapped_column(String(120), default="")
    website: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(default=utcnow)

    skills: Mapped[list[Skill]] = relationship(secondary=user_skills, order_by=Skill.name)
    jobs: Mapped[list["Job"]] = relationship(
        back_populates="company", cascade="all, delete-orphan"
    )
    applications: Mapped[list["Application"]] = relationship(
        back_populates="candidate", cascade="all, delete-orphan"
    )

    @property
    def is_company(self):
        return self.role == "company"

    @property
    def is_candidate(self):
        return self.role == "candidate"

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


class Job(db.Model):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text)
    level: Mapped[str] = mapped_column(String(20))
    work_mode: Mapped[str] = mapped_column(String(20))
    contract: Mapped[str] = mapped_column(String(20))
    location: Mapped[str] = mapped_column(String(120), default="")
    salary_min: Mapped[int | None]
    salary_max: Mapped[int | None]
    is_open: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(default=utcnow, index=True)

    company: Mapped[User] = relationship(back_populates="jobs")
    skills: Mapped[list[Skill]] = relationship(secondary=job_skills, order_by=Skill.name)
    applications: Mapped[list["Application"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )

    def is_owned_by(self, user):
        return user.is_authenticated and user.id == self.company_id

    def application_of(self, user):
        if not (user.is_authenticated and user.is_candidate):
            return None
        return db.session.execute(
            db.select(Application).filter_by(job_id=self.id, candidate_id=user.id)
        ).scalar_one_or_none()


class Application(db.Model):
    __tablename__ = "applications"
    __table_args__ = (UniqueConstraint("job_id", "candidate_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"))
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    message: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="sent")
    created_at: Mapped[datetime] = mapped_column(default=utcnow)

    job: Mapped[Job] = relationship(back_populates="applications")
    candidate: Mapped[User] = relationship(back_populates="applications")
