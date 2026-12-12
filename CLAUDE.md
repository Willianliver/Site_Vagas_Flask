# Job Source Tech

Site de vagas focado em tecnologia, inspirado no [programathor.com.br](https://programathor.com.br/).

## Objetivo

Projeto **didático e de portfólio**: praticar Claude Code e aprender como um sistema real é
construído. Por isso, clareza vale mais que esperteza: ao mudar algo, explique o porquê.

## Origem

- [Site_Vagas_Flask](https://github.com/Willianliver/Site_Vagas_Flask): este repositório; o TCC original (2023) está na tag
  [`v1-tcc`](https://github.com/Willianliver/Site_Vagas_Flask/tree/v1-tcc).
- [Billy Social Network](https://github.com/Igor-Felipy/Billy_Social-Network): base do TCC.
- O briefing está em `instructions.md`.

Esta versão é uma **reescrita**: aproveita o domínio (usuários, vagas, busca, perfil), não o
código. O banco antigo não foi migrado.

Problemas do original que **não podem voltar**:

| No original | Regra agora |
|---|---|
| Senha em texto puro | Apenas hash (`werkzeug.security`) |
| Excluir/editar vaga sem login nem checagem de dono | Toda ação verifica login, papel e dono |
| Formulários sem CSRF | Todo `POST` tem token CSRF |
| `SECRET_KEY` e `DEBUG=True` no código | Configuração por variável de ambiente (`.env`) |
| Banco com dados de usuários no Git | `.env` e `instance/` ficam no `.gitignore` |

## Stack

Python 3.13 · Flask 3 · SQLAlchemy 2 (Flask-SQLAlchemy) · Flask-Migrate · Flask-Login ·
Flask-WTF · SQLite · Jinja2 · Bootstrap 5 (arquivos locais em `app/static/vendor`) · pytest

## Comandos (PowerShell)

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
Copy-Item .env.example .env
flask db upgrade            # cria/atualiza o banco
flask seed                  # dados fictícios (só em banco vazio)
flask run --debug           # http://127.0.0.1:5000
pytest                      # testes
flask db migrate -m "..."   # após mudar app/models.py
```

## Arquitetura

```
app/
  __init__.py      application factory (create_app)
  config.py        configuração por ambiente
  extensions.py    db, migrate, login, csrf
  models.py        User, Job, Skill, Application
  utils.py         decorators de permissão e filtros de template
  cli.py           comando `flask seed`
  main/            home e perfil público da empresa
  auth/            cadastro, login, logout
  jobs/            listagem, filtros, CRUD de vagas
  applications/    candidaturas
  profile/         edição do próprio perfil
  templates/       um diretório por blueprint
migrations/        Alembic (versionado)
tests/             pytest, banco em memória
```

Cada blueprint tem `routes.py` e, se precisar, `forms.py`.

## Domínio

Dois papéis, escolhidos no cadastro (não mudam depois):

- **Candidato**: perfil com habilidades, candidata-se, acompanha e cancela candidaturas.
- **Empresa**: publica, edita, encerra/reabre e exclui as próprias vagas; vê candidatos e muda o
  status da candidatura (`enviada` → `em análise` → `aprovada` ou `recusada`).

Vaga: título, descrição, nível, modalidade, contrato, local, faixa salarial (opcional),
habilidades. Vaga encerrada sai da listagem e não aceita candidatura, mas continua visível para a
empresa dona e para quem já se candidatou.

O e-mail do candidato só aparece para empresas em cujas vagas ele se candidatou.

## Convenções

- **Código** (nomes, funções, tabelas) em inglês; **interface, URLs e documentação** em português.
- Rotas finas; regra reutilizável vai para o modelo ou `utils.py`.
- Ação que altera dados é sempre `POST`.
- Consultas no estilo SQLAlchemy 2 (`db.session.execute(db.select(...))`).
- Mudou o modelo: gere e revise a migration.
- Toda funcionalidade ou correção vem com teste; rode `pytest` antes de concluir.
- Dependências com versão fixada nos `requirements*.txt`.
- Nunca versionar `.env`, banco de dados ou dados pessoais reais.

## Fluxo de Git

- `main` sempre funcionando; cada mudança em uma branch (`feat/...`, `fix/...`, `docs/...`).
- Mensagens de commit no padrão [Conventional Commits](https://www.conventionalcommits.org/pt-br/).
- A branch entra na `main` por pull request, depois de `pytest` passar.

## Decisões em aberto (revisar juntos)

Assumidas na primeira versão por falta de detalhe no briefing:

1. Aplicação renderizada no servidor (Jinja), sem API REST nem framework de front-end.
2. SQLite no desenvolvimento; PostgreSQL só quando houver deploy.
3. Contato é feito pela candidatura no site (o campo "contato" da vaga original saiu).

## Próximos passos (backlog)

- [ ] CI no GitHub Actions rodando `pytest` em cada pull request
- [ ] Upload de foto/logo e currículo (com validação de tipo e tamanho)
- [ ] Recuperação de senha e confirmação de e-mail
- [ ] Limite de tentativas de login
- [ ] Docker e deploy (PostgreSQL, gunicorn)
- [ ] Vagas salvas/favoritas
- [ ] Identidade visual (logo, cores)
