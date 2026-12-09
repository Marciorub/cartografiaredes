# Arquitetura do Sistema — Desmembramento MVC da Cartografia Reconectiva

Este documento descreve como o monolito HTML original (`original/cartografia_reconectiva_prototipo_corrigido.html`, com ~70 KB e persistência em `localStorage`) será desmembrado de forma gradual, legível e testável em uma arquitetura **MVC com camadas limpas**.

---

## 1. Visão Geral das Camadas (Marco 2)

```mermaid
flowchart TB
    Browser["Navegador do Pesquisador<br/>(HTML + Tailwind CDN + HTMX + Alpine.js)"]
    subgraph FastAPI["Aplicação FastAPI (Python 3.12 Async)"]
        WebCtrl["Controllers Web<br/>app/controllers/web_controller.py"]
        ApiCtrl["Controllers REST (/api/v1)<br/>app/controllers/api_controller.py"]
        Templates["Views Jinja2 + Parciais HTMX<br/>app/templates/ + app/static/"]
        Schemas["Contratos Pydantic v2<br/>app/schemas/"]
        Services["Regras de Negócio e Método<br/>app/services/"]
        Repos["Repositórios de Persistência<br/>app/repositories/"]
        Models["Modelos ORM SQLAlchemy 2.0<br/>app/models/"]
    end
    DB[("Banco de Dados<br/>SQLite WAL + FTS5 em /data<br/>(Portável p/ PostgreSQL 16)")]

    Browser <-->|HTML / HTMX| WebCtrl
    Browser <-->|JSON / OpenAPI| ApiCtrl
    WebCtrl --> Templates
    WebCtrl --> Services
    ApiCtrl --> Schemas
    ApiCtrl --> Services
    Services --> Repos
    Repos --> Models
    Models <--> DB
```

### Por que separar Controller, Service e Repository?
1. **Controller (`app/controllers/`)**: só entende HTTP (parâmetros de rota, formulários, códigos de status, templates). Não contém SQL nem regras metodológicas.
2. **Service (`app/services/`)**: concentra as regras da cartografia — por exemplo:
   - impedir exclusão de uma pista teórica que já possui evidências vinculadas;
   - gerar um *Snapshot* de versão automaticamente quando aspectos teóricos mudam ou uma nova leitura é registrada;
   - importar e exportar arquivos JSON no mesmo formato do protótipo original v1 (`cartografia-reconectiva-local-v1`).
3. **Repository (`app/repositories/`)**: executa exclusivamente consultas e gravações no banco de dados via SQLAlchemy assíncrono, facilitando a troca futura de SQLite para PostgreSQL 16 sem mexer nas regras de negócio.
4. **View (`app/templates/` e `app/static/`)**: separa estrutura (HTML/Jinja2), aparência (CSS/Tailwind CDN) e micro-interações (HTMX/Alpine.js), eliminando código misturado em um único arquivo gigante.

A escala de azuis da interface fica na configuração `brand` em `app/templates/base.html`. Ela serve à navegação, aos botões e aos destaques nos temas claro e escuro. Os avisos e as classificações do método mantêm suas cores de identificação e seus rótulos.

---

## 2. Modelo de Dados Relacional (Fiel ao Protótipo v1)

O diagrama abaixo mapeia diretamente os objetos que hoje existem no `localStorage` do protótipo original para tabelas relacionais versionadas com **Alembic**:

```mermaid
erDiagram
    PROJECTS ||--o{ DOCS : "fundamenta"
    PROJECTS ||--o{ CUES : "define"
    PROJECTS ||--o{ EVIDENCES : "registra"
    CUES ||--o{ EVIDENCES : "vincula"
    PROJECTS ||--o{ PROBLEMS : "problematiza"
    EVIDENCES ||--o{ PROBLEMS : "origina (opcional)"
    PROJECTS ||--o{ LIVE_CLUES : "descobre"
    PROBLEMS ||--o{ LIVE_CLUES : "desdobra"
    PROJECTS ||--o{ SNAPSHOTS : "versiona"
    PROJECTS ||--o{ HISTORY_EVENTS : "audita"
    PROJECTS ||--o{ COLLABORATORS : "compartilha"

    PROJECTS {
        string id PK
        string title
        string kind
        string target
        string dimension
        json aspects
        string theory_version
        text theory_notes
        int version
        bool is_demo
        datetime created_at
        datetime updated_at
    }
    DOCS {
        string id PK
        string project_id FK
        string title
        text details
    }
    CUES {
        string id PK
        string project_id FK
        string aspect
        string title
        text basis
    }
    EVIDENCES {
        string id PK
        string project_id FK
        string cue_id FK
        string classification
        text observation
        text quote
        string location
        text justification
    }
    PROBLEMS {
        string id PK
        string project_id FK
        string linked_evidence_id FK
        text text
        text response
        string status
        int version
    }
    LIVE_CLUES {
        string id PK
        string project_id FK
        string problem_id FK
        string title
        text description
        text rationale
        int version
    }
```

---

## 3. Fluxo de uma Requisição no Marco 2

1. O pesquisador clica em uma ação no navegador (ex.: salvar nova pista ou filtrar evidências por classificação).
2. Se for um filtro ou troca de visualização (Cards/Tabela), o **HTMX** envia uma requisição leve `GET` e o servidor devolve apenas o fragmento HTML atualizado, sem recarregar a página inteira.
3. O **Controller** valida os dados via **Pydantic v2** e chama o **Service** correspondente.
4. O **Service** aplica as invariantes metodológicas (ex.: registra evento na linha do tempo e cria *Snapshot* se a versão avançou) e persiste via **Repository** no SQLite em modo **WAL** (`PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON;`).
5. O FastAPI devolve a resposta HTML (ou JSON na API `/api/v1`) com cabeçalhos de segurança e privacidade aplicados pelo middleware central.

---

## 4. Evolução Gradual sem Quebrar o Passado

- **`/prototipo-original`** permanecerá sempre disponível servindo o monolito estático original para fins de comparação histórica.
- **Testes automatizados (`tests/`)** validam cada rota e regra em banco SQLite temporário isolado (`tmp_path`), garantindo que refatorações não quebrem funcionalidades existentes.
