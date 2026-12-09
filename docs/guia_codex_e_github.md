# Guia do Grupo de Pesquisa — Desenvolvendo com Codex e GitHub

Este guia explica, passo a passo, como os membros do grupo podem evoluir a **Cartografia Reconectiva** com auxílio do **OpenAI Codex** (ou outros assistentes de código) e usar o **GitHub** como fonte única da verdade e documentação viva do projeto.

---

## 1. Como o Codex entende automaticamente este projeto

A raiz do repositório possui o arquivo [`AGENTS.md`](../AGENTS.md). O **Codex** lê esse arquivo automaticamente antes de sugerir ou alterar código, garantindo que ele siga:
- a arquitetura **MVC** (`models`, `schemas`, `repositories`, `services`, `controllers`, `templates`);
- o frontend **Zero-Build** (sem `npm`/`node_modules`);
- **comentários extensivos e didáticos em português (`pt-BR`)**;
- preservação do protótipo original em `original/` e compatibilidade com o JSON v1;
- testes com `pytest` e padronização com `ruff`.

> **Dica para bons prompts no Codex**: cite o objetivo metodológico da mudança e peça explicitamente para ele atualizar a documentação (`docs/` ou `README.md`) e criar/atualizar testes em `tests/test_app.py`.

---

## 2. Fluxo de Trabalho Recomendado (Local → GitHub → Servidor)

```mermaid
flowchart LR
    Local["1. Máquina Local<br/>Branch feat/... + Codex"]
    Checks["2. Validação Local<br/>ruff check . & pytest -v"]
    PR["3. Pull Request no GitHub<br/>CI automático + Revisão"]
    Main["4. Merge na main<br/>Documentação atualizada"]
    Prod["5. Servidor de Preview<br/>git pull + alembic + restart"]

    Local --> Checks --> PR --> Main --> Prod
```

### Passo 1 — Clonar o repositório e preparar o ambiente local
```bash
git clone https://github.com/Marciorub/cartografiaredes.git
cd cartografiaredes

# Criar ambiente virtual Python 3.12+
python3 -m venv .venv
source .venv/bin/activate          # Linux / macOS
# .\.venv\Scripts\Activate.ps1     # Windows PowerShell

pip install -r requirements.txt
pip install pytest pytest-asyncio ruff
```

### Passo 2 — Criar uma branch para sua tarefa (nunca editar direto na `main`)
```bash
git checkout main
git pull origin main
git checkout -b feat/nome-curto-da-melhoria
```

### Passo 3 — Desenvolver com o Codex e testar localmente
Suba a aplicação local para ver as mudanças em tempo real:
```bash
uvicorn app.main:app --reload
```
Acesse http://127.0.0.1:8000 (e o Swagger em http://127.0.0.1:8000/docs).

Antes de salvar no Git, rode sempre os dois verificadores:
```bash
ruff check .
pytest -v
```
*(Os testes usam um banco SQLite temporário isolado e nunca apagam seus dados locais.)*

### Passo 4 — Registrar no GitHub (Commit + Pull Request)
```bash
git status
git add -A
git commit -m "feat: descreva de forma clara o que foi adicionado"
git push -u origin feat/nome-curto-da-melhoria
```
Depois, acesse **https://github.com/Marciorub/cartografiaredes**, abra um **Pull Request** para a branch `main` e aguarde o selo verde do **GitHub Actions (CI — Qualidade e Testes)**.

---

## 3. Cuidados Essenciais de Segurança e Dados

1. **Este repositório no GitHub é PÚBLICO**:
   - **Nunca** envie chaves SSH, senhas, arquivos `.env`, bancos de dados (`.db`) ou PDFs/textos protegidos por direitos autorais (`referências_privadas/`).
2. **Não faça upload direto de pastas inteiras para o servidor**:
   - Evite sobrescrever arquivos diretamente via SFTP/SCP de várias máquinas diferentes — isso pode apagar o trabalho de colegas ou substituir `data/cartografia.db` (o banco compartilhado do grupo) e `.venv/`.
   - Atualize o servidor sempre a partir do código aprovado no GitHub (`git pull origin main`), conforme as instruções privadas de acesso SSH fornecidas pela coordenação do grupo.
3. **Mudanças no banco de dados**:
   - Sempre que alterar colunas ou criar tabelas em `app/models/`, gere uma migração com `alembic revision --autogenerate -m "descricao"` e valide com `alembic upgrade head` antes de abrir o Pull Request.
