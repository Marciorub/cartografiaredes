"""Conexão assíncrona com o banco de dados (SQLite WAL e portabilidade PostgreSQL).

Responsabilidades deste módulo:
- Criar o motor assíncrono (`AsyncEngine`) do SQLAlchemy 2.0;
- Ativar automaticamente no SQLite os pragmas essenciais de confiabilidade:
  * `PRAGMA journal_mode=WAL` (Write-Ahead Logging): permite leituras simultâneas
    enquanto uma gravação ocorre, reduzindo travamentos de arquivo;
  * `PRAGMA foreign_keys=ON`: garante integridade referencial das chaves estrangeiras;
  * `PRAGMA busy_timeout=5000`: aguarda até 5s em caso de concorrência breve;
- Disponibilizar a dependência `get_db()` para injeção de sessão nas rotas FastAPI;
- Permitir reconfiguração limpa do motor durante testes automatizados (`configure_engine`).
"""

from collections.abc import AsyncGenerator

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Classe-base declarativa da qual herdam todos os modelos ORM em `app/models/`."""


# Instâncias globais inicializadas com base em `Settings.database_url`
engine: AsyncEngine
async_session_factory: async_sessionmaker[AsyncSession]


def _create_engine_for_url(database_url: str) -> AsyncEngine:
    """Constrói o `AsyncEngine` aplicando ajustes específicos de SQLite ou PostgreSQL."""
    is_sqlite = database_url.startswith("sqlite")
    connect_args = {"check_same_thread": False} if is_sqlite else {}

    # Garante que a pasta onde o arquivo `.db` residirá exista antes de abrir conexão
    if is_sqlite and ":memory:" not in database_url:
        db_file = database_url.split(":///", 1)[-1]
        from pathlib import Path

        Path(db_file).parent.mkdir(parents=True, exist_ok=True)

    eng = create_async_engine(
        database_url,
        echo=False,
        future=True,
        connect_args=connect_args,
        pool_pre_ping=True,
    )

    if is_sqlite:
        # Evento disparado em toda nova conexão SQLite para ativar WAL e chaves estrangeiras
        @event.listens_for(eng.sync_engine, "connect")
        def _set_sqlite_pragmas(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA journal_mode=WAL;")
            cursor.execute("PRAGMA synchronous=NORMAL;")
            cursor.execute("PRAGMA foreign_keys=ON;")
            cursor.execute("PRAGMA busy_timeout=5000;")
            cursor.close()

    return eng


def configure_engine(database_url: str | None = None) -> None:
    """Inicializa (ou reconfigura em testes) o motor assíncrono e a fábrica de sessões."""
    global engine, async_session_factory
    url = database_url or get_settings().database_url
    engine = _create_engine_for_url(url)
    async_session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )


# Configura o motor padrão ao importar o módulo
configure_engine()


async def init_db() -> None:
    """Garante que todas as tabelas do modelo existam no banco ao iniciar o servidor.

    Em produção com alterações estruturais futuras, utilizamos migrações Alembic;
    o `create_all` aqui funciona como rede de segurança para ambientes novos e testes.
    """
    # Importa os modelos para registrá-los nos metadados de `Base`
    from app.models import cartography as _models  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def check_db_health() -> bool:
    """Executa uma consulta mínima (`SELECT 1`) para o endpoint `/health`."""
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependência FastAPI que abre uma sessão assíncrona por requisição e a fecha ao final."""
    async with async_session_factory() as session:
        yield session
