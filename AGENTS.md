# Diretrizes do Projeto — Cartografia Reconectiva (`AGENTS.md`)

> Este arquivo orienta agentes de programação (como **OpenAI Codex**, **Antigravity** e similares) e colaboradores humanos que trabalham neste repositório (`https://github.com/Marciorub/cartografiaredes`).

## Arquitetura e Stack Obrigatória (Zero-Build)
- **Backend**: Python 3.12+, FastAPI assíncrono (`async/await`), Pydantic v2, Uvicorn, SQLAlchemy 2.0 async + Alembic.
- **Separação MVC em camadas**:
  - `app/core/`: configurações (`.env` via `pydantic-settings`), conexão SQLite WAL (`PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON;`) e motor Jinja2;
  - `app/models/`: 9 tabelas relacionais SQLAlchemy 2.0 (portáveis para PostgreSQL 16);
  - `app/schemas/`: contratos Pydantic v2 da API REST (`/api/v1/...`);
  - `app/repositories/`: consultas e operações CRUD puras no banco (sem lógica HTTP);
  - `app/services/`: regras de negócio e método (trava de exclusão de pista com evidência, snapshots automáticos, matriz comparativa, importação/exportação JSON v1 e resumo Markdown);
  - `app/controllers/`: rotas REST (`api_controller.py`) separadas das rotas Web/HTMX (`web_controller.py`);
  - `app/templates/` e `app/static/`: Views Jinja2, `app.css` e `modern-ui.js`.
- **Endpoints obrigatórios**: manter `GET /health` retornando `{"status": "ok", "database": "ok", ...}` e Swagger ativo em `/docs`.
- **Frontend (Zero-Build)**: Jinja2 + Tailwind CSS (v3 Play CDN) + HTMX + Alpine.js + Lucide Icons. **Não** introduzir `npm`, `node_modules` ou pipelines de compilação JS/CSS.
- **Banco e Recursos**: SQLite em modo WAL em `/data` (ou `./data/cartografia.db` localmente), mantendo portabilidade para PostgreSQL 16. Respeitar baixo consumo de recursos (`<= 512M` RAM).

## Qualidade, Idioma e Fidelidade Metodológica
- **Legibilidade humana (prioridade máxima)**: todo código novo ou alterado (Python, CSS, JS e templates Jinja2) deve conter **comentários claros e didáticos em português (`pt-BR`)** explicando o papel do arquivo, das funções e das regras do método.
- **Fidelidade à versão-base (Marco 2 · `v1.1.0-mvc-base`)**:
  - Preservar as 5 etapas (`01 Fundamentação` → `02 Cartografia inicial` → `03 Problematização` → `04 Pistas-vivas` → `05 Partilha`) e a página `Comparar cartografias` (`/compare`).
  - Manter o acesso direto **sem tela de login** enquanto o grupo não aprovar a ativação do Marco 3 (usando o campo opcional `actor_name` na barra lateral para registrar autoria na linha do tempo).
  - Manter retrocompatibilidade de importação/exportação com o formato JSON `cartografia-reconectiva-local-v1`.
  - **Não editar** `original/cartografia_reconectiva_prototipo_corrigido.html` (preservado intacto em `GET /prototipo-original`).

## Padrões de Interface (Modern Web Guidance)
- Usar `<dialog closedby="any">` nativo na Top Layer (via `app/static/modern-ui.js`), confirmação não-bloqueante (`data-confirm` + `#dialog-confirm`, nunca `window.confirm()`), toasts `popover="manual"` e `field-sizing: content` em textareas.
- Manter cabeçalhos HTTP de segurança/privacidade em `app/main.py` (`X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options`, `Permissions-Policy`) e hashes SRI (`integrity="sha384-..."`) + `crossorigin="anonymous"` nos scripts CDN fixados.

## Privacidade, Testes e Fluxo GitHub
- **Repositório público**: **nunca** fazer commit de `.env`, chaves SSH, senhas, endereços internos de servidor, `data/`, `*.db`, `.venv/`, `.agents/` ou `referências_privadas/` (textos protegidos por direitos autorais).
- **Verificação obrigatória antes de abrir Pull Request**:
  - Lint: `ruff check .`
  - Testes: `pytest -v` (usa SQLite isolado em `tmp_path`, sem tocar em `data/cartografia.db`)
  - Migrações: ao alterar modelos em `app/models/`, criar nova revisão Alembic (`alembic revision --autogenerate -m "..."`) e testar `alembic upgrade head`.
- **Workflow Git**: trabalhar sempre em branch dedicada (`feat/...`, `fix/...`, `docs/...`) a partir da `main` e abrir Pull Request no GitHub para revisão e validação automática pelo GitHub Actions CI.
