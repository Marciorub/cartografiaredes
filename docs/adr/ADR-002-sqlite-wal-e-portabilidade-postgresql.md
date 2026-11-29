# ADR-002: SQLite em Modo WAL com Portabilidade para PostgreSQL 16

- **Status**: Aceita
- **Data**: 2026-11-29

## Contexto
O protótipo original armazenava os dados no `localStorage` do navegador, impedindo colaboração real entre pesquisadores do grupo e persistência centralizada. Precisamos de um banco relacional leve para a hospedagem inicial (SQLite em volume `/data`) que permita migrar futuramente para PostgreSQL 16 no datacenter universitário sem reescrever a aplicação.

## Decisão
- Utilizar **SQLAlchemy 2.0 assíncrono** + **Alembic** para migrações versionadas.
- Operar o SQLite em modo **WAL** (`PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON;`) para permitir leituras concorrentes estáveis com baixo uso de memória.
- Isolar consultas específicas de busca (como FTS5 no SQLite) na camada `app/repositories/`, mantendo fallback portátil para PostgreSQL (`ILIKE` / `tsvector`).
- Configurar o banco exclusivamente via variável de ambiente `DATABASE_URL` (`.env`).

## Consequências
- **Positivas**: backup trivial em um único arquivo `.db` durante a fase piloto, zero container extra obrigatório para iniciar e caminho limpo para PostgreSQL 16 quando o volume de usuários crescer.
- **Atenções**: arquivos `.db` locais nunca devem ser versionados no Git nem sobrescritos em produção durante sincronizações de código.
