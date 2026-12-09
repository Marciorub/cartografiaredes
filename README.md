# Cartografia Reconectiva (Cartografia em Redes)

Sistema web de apoio à elaboração de cartografias segundo o **Método da Cartografia (Pesquisa-Intervenção)**, inspirado em *Pistas do método da cartografia* (Passos, Kastrup & Escóssia, 2009) e *A invenção de si e do mundo* (Kastrup, 2007/2019).

- **Ambiente publicado (Live Preview)**: https://cartografia.marciorub.com.br
- **Saúde da aplicação**: https://cartografia.marciorub.com.br/health
- **Documentação interativa da API (Swagger)**: https://cartografia.marciorub.com.br/docs

---

## Objetivo e Evolução Planejada

Este repositório parte do **protótipo original** concebido pelo grupo de pesquisa (`original/cartografia_reconectiva_prototipo_corrigido.html`, um monolito HTML com persistência em `localStorage`) e o conduz de forma transparente, legível e documentada para uma aplicação web **MVC** com banco de dados compartilhado.

```mermaid
flowchart LR
    M1["Marco 1 (Concluído)<br/>Protótipo Original v1 hospedado<br/>+ Documentação, ADRs e CI"]
    M2["Marco 2 (Atual · v1.1)<br/>Desmembramento MVC fiel à v1<br/>+ SQLite WAL / Alembic + API REST"]
    M3["Marco 3 (Evolução)<br/>Melhorias decididas pelo grupo<br/>(Autenticação, FTS5, Diário, Rizoma, IA)"]
    M1 --> M2 --> M3
```

> **Nota sobre o arquivo experimental v2**: uma exploração antecipada das 3 Ondas Kastrup foi preservada integralmente na branch separada `archive/v2-kastrup` (tag `v2-kastrup-archive`), mantendo a branch `main` limpa e focada na evolução gradual a partir do protótipo base.

---

## Stack Tecnológica (Zero-Build e Baixo Consumo)

Projetada para rodar com estabilidade em servidor Linux enxuto (`1.0` CPU / `512M` RAM) e migrar futuramente para o datacenter da universidade sem reescrita:

| Camada | Tecnologia | Papel |
|---|---|---|
| **Backend & API** | Python 3.12+, FastAPI (async), Pydantic v2, Uvicorn | Rotas Web, API REST (`/api/v1`), `/health` e `/docs` |
| **Frontend (Zero-Build)** | Jinja2, Tailwind CSS (Play CDN), HTMX, Alpine.js, Lucide Icons | Interface reativa sem `npm`/`node_modules` nem etapas pesadas de build |
| **Banco de Dados (Marco 2)** | SQLAlchemy 2.0 (async) + Alembic + SQLite WAL/FTS5 | Persistência leve em `/data`, portável para PostgreSQL 16 |
| **Qualidade & CI** | `pytest`, `httpx`, `ruff`, GitHub Actions | Testes automatizados e lint a cada `push` e Pull Request |

---

## Estrutura do Repositório

```text
.
├── app/                         # Aplicação FastAPI MVC (comentada em pt-BR)
│   ├── main.py                  # App Factory, lifespan, cabeçalhos de segurança e rotas
│   ├── core/                    # Configurações (.env), SQLite WAL e templates Jinja2
│   ├── models/                  # Model: 9 tabelas SQLAlchemy 2.0 (portável p/ PostgreSQL)
│   ├── schemas/                 # Contratos Pydantic v2 para API REST (/api/v1)
│   ├── repositories/            # Acesso puro ao banco (queries assíncronas isoladas)
│   ├── services/                # Regras de negócio/método, snapshots, JSON v1 e Markdown
│   ├── controllers/             # Controller: rotas REST (/api/v1) e Web/HTMX separadas
│   ├── templates/               # View: layout base, 7 telas e parciais HTMX (Jinja2)
│   └── static/                  # CSS moderno (Baseline) e utilitários Top Layer (sem build)
├── alembic/                     # Migrações versionadas de banco de dados
├── original/                    # Protótipo HTML original dos colegas (preservado intacto)
├── tests/                       # Testes de integração (SQLite isolado em tmp_path)
├── docs/                        # Documentação técnica e pedagógica
│   ├── arquitetura.md           # Desenho detalhado do desmembramento MVC e diagrama ER
│   └── adr/                     # Registros de Decisão de Arquitetura (ADRs)
├── .github/                     # CI (ruff + pytest) e templates de Issue/PR
├── Dockerfile                   # Imagem enxuta python:3.12-slim (usuário não-root)
├── docker-compose.yml           # Execução isolada com limites rígidos de CPU/RAM
├── pyproject.toml               # Dependências e configuração do pytest e ruff
├── CONTRIBUTING.md              # Guia de contribuição e padrão de comentários em pt-BR
└── README.md
```

---

## Como Executar Localmente

### Pré-requisitos
- Python **3.12+**

### Passo a passo (Windows PowerShell)
```powershell
# 1. Criar e ativar o ambiente virtual
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Instalar dependências de execução e desenvolvimento
pip install -r requirements.txt
pip install pytest pytest-asyncio ruff

# 3. Subir o servidor de desenvolvimento com recarregamento automático
uvicorn app.main:app --reload
```

### Passo a passo (Linux / macOS)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install pytest pytest-asyncio ruff
uvicorn app.main:app --reload
```

Acesse:
- Aplicação: http://127.0.0.1:8000
- Saúde: http://127.0.0.1:8000/health
- Swagger UI: http://127.0.0.1:8000/docs

---

## Testes e Qualidade de Código

```bash
# Verificar estilo e boas práticas Python (Ruff)
ruff check .

# Executar a suíte de testes automatizados
pytest -v
```

---

## Documentação Complementar

- [Guia do Grupo: Desenvolvendo com Codex e GitHub](docs/guia_codex_e_github.md)
- [Arquitetura MVC e Modelo de Dados](docs/arquitetura.md)
- [ADR-001: Stack Zero-Build com FastAPI, Jinja2, HTMX e Alpine.js](docs/adr/ADR-001-stack-zero-build.md)
- [ADR-002: SQLite em Modo WAL com Portabilidade para PostgreSQL 16](docs/adr/ADR-002-sqlite-wal-e-portabilidade-postgresql.md)
- [ADR-003: Preservação do Protótipo Original v1 e Compatibilidade JSON](docs/adr/ADR-003-preservacao-prototipo-v1-e-compatibilidade-json.md)
- [Guia de Contribuição e Padrão de Legibilidade (`pt-BR`)](CONTRIBUTING.md)
