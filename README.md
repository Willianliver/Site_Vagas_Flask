# Job Source Tech

Site de vagas focado em tecnologia. Empresas publicam vagas; candidatos buscam, filtram,
candidatam-se e acompanham o status.

Projeto didático e de portfólio: reescrita de um TCC feito em Flask
([versão original](https://github.com/Willianliver/Site_Vagas_Flask/tree/v1-tcc)), que por sua vez partiu do
[Billy Social Network](https://github.com/Igor-Felipy/Billy_Social-Network).

## Funcionalidades

- Cadastro e login como candidato ou empresa
- Busca por cargo, tecnologia ou empresa, com filtros de nível, modalidade e contrato
- Empresa: publicar, editar, encerrar e excluir vagas; analisar candidatos
- Candidato: perfil com habilidades, candidatura e acompanhamento
- Página pública de cada empresa

## Tecnologias

Python 3.13 · Flask · SQLAlchemy · Flask-Migrate · Flask-Login · Flask-WTF · SQLite ·
Bootstrap 5 · pytest

## Como rodar (Windows / PowerShell)

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
Copy-Item .env.example .env   # e troque a SECRET_KEY
flask db upgrade
flask seed                    # opcional: dados fictícios; anote a senha exibida
flask run --debug
```

Acesse [http://127.0.0.1:5000](http://127.0.0.1:5000).

No Linux ou macOS, ative o ambiente com `source .venv/bin/activate` e use `cp`.

Se o PowerShell bloquear a ativação do ambiente, rode
`Set-ExecutionPolicy -Scope Process RemoteSigned` e tente de novo.

## Testes

```powershell
pytest
```

## O que mudou em relação ao original

| Antes                                   | Agora                                            |
| --------------------------------------- | ------------------------------------------------ |
| Flask 1.1 com Flask-Script (abandonado) | Flask 3 com a CLI nativa                         |
| Senhas em texto puro                    | Senhas com hash                                  |
| Qualquer visitante podia excluir vagas  | Verificação de login, papel e dono             |
| CSRF em apenas alguns formulários      | CSRF em todo `POST`                            |
| Um único tipo de usuário              | Candidato e empresa                              |
| Vaga como "post" de texto livre         | Vaga estruturada, com habilidades e candidaturas |
| Sem testes                              | Testes automatizados com pytest                  |

Instruções de desenvolvimento e próximos passos estão no [CLAUDE.md](CLAUDE.md).
