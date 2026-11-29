# Diretrizes do Projeto — Cartografia Reconectiva

## Stack de Ouro (Obrigatória — marcioserver)
- **Backend**: Python 3.12+, FastAPI assíncrono (`async/await`), Pydantic v2, Uvicorn, SQLAlchemy 2.0 async + Alembic.
- **Endpoints obrigatórios**: manter `GET /health` retornando `{"status": "ok", ...}` e Swagger ativo em `/docs`.
- **Frontend (Zero-Build)**: Jinja2 + Tailwind CSS (v3 Play CDN) + HTMX + Alpine.js + Lucide Icons + Cytoscape.js. **Não** introduzir `npm`, `node_modules` ou pipelines de compilação JS/CSS.
- **Banco e Recursos**: SQLite em modo WAL (`PRAGMA journal_mode=WAL`) com FTS5 em `/data`, mantendo portabilidade para PostgreSQL 16 (futuro datacenter universitário). Respeitar o limite rígido de recursos do container (`1.0` CPU / `512M` RAM).

## Qualidade, Idioma e Método
- **Legibilidade humana**: todo código novo ou alterado (Python, CSS, JS e templates Jinja2) deve conter comentários claros em **português (`pt-BR`)**.
- **Base epistemológica**: preservar a fidelidade às 8 Pistas do Método da Cartografia (Passos, Kastrup & Escóssia, 2009) e *A invenção de si e do mundo* (Kastrup, 2007/2019), incluindo entrada não-linear (`hódos-metá`), Plano das Formas vs. Forças, 4 gestos + 5 janelas atencionais, Dispositivos (3 movimentos-funções), Enigmas em aberto, Quarentena de IA e Restituição Coletiva.
- **Fork Histórico v1**: manter intactos `original/cartografia_reconectiva_prototipo_corrigido.html` e `app/static/prototipo_original.html` (`GET /prototipo-original`) como referência estática.

## Padrões de Interface (Modern Web Guidance)
- Usar `<dialog closedby="any">` nativo na Top Layer (via `app/static/modern-ui.js`), `popover="hint"` + CSS Anchor Positioning para balões `?`, `popover="manual"` para toasts e `<details class="carto-guide">` para guias recolhíveis pesquisáveis.
- Garantir contraste invertido nos balões `.carto-tip-popover` entre modo claro e escuro para nunca se camuflarem no fundo da janela/modal.
- Manter cabeçalhos de segurança/privacidade em `app/main.py` e hashes SRI verificados nos scripts CDN fixados.

## Privacidade e Ambiente Local (Windows)
- **Privacidade**: nunca versionar, expor na web nem sincronizar para produção a pasta `referências_privadas/` (livros protegidos por direitos autorais), nem subir `.venv/` do Windows ou `data/` local.
- **Shell local**: o terminal local usa **Windows PowerShell 5.1** — não usar o operador `&&`; encadear comandos com `;` ou `; if ($LASTEXITCODE -eq 0) { ... }`.
- **Testes locais**: executar `.venv\Scripts\pytest.exe -v` (usa SQLite isolado em `tmp_path`, sem tocar em `data/cartografia.db`).
