"""Configurações centralizadas da aplicação (camada Core).

Por que este módulo existe?
Em vez de espalhar strings de conexão e opções pelo código, concentramos todas as
variáveis de ambiente aqui via `pydantic-settings`. Isso permite rodar exatamente o
mesmo código em três cenários diferentes apenas ajustando o arquivo `.env`:

1. Desenvolvimento local (Windows/Linux) com SQLite em `./data/cartografia.db`;
2. Servidor do grupo (`marcioserver`) em Docker com SQLite WAL montado em `/data`;
3. Futuro datacenter universitário com PostgreSQL 16 (`postgresql+asyncpg://...`).
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Parâmetros tipados carregados do ambiente e do arquivo `.env`."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        # Ignora variáveis extras que existam no container Docker ou no sistema operacional
        extra="ignore",
    )

    # Identidade da aplicação
    app_name: str = "Cartografia Reconectiva"
    app_version: str = "1.1.0-mvc"
    app_env: str = "development"  # "development" | "production"
    debug: bool = False

    # String de conexão assíncrona do banco de dados:
    # - Padrão leve: SQLite com driver assíncrono `aiosqlite`
    # - Migração futura: basta apontar para `postgresql+asyncpg://usuario:senha@host:5432/banco`
    database_url: str = "sqlite+aiosqlite:///./data/cartografia.db"

    @property
    def is_sqlite(self) -> bool:
        """Retorna True quando o banco configurado é SQLite."""
        return self.database_url.startswith("sqlite")

    @property
    def sync_database_url(self) -> str:
        """Converte a URL assíncrona para driver síncrono (exigido pelo Alembic).

        O Alembic executa migrações de esquema de forma síncrona; por isso removemos
        `+aiosqlite` (SQLite) ou trocamos `+asyncpg` por `+psycopg` (PostgreSQL).
        """
        url = self.database_url
        if "+aiosqlite" in url:
            return url.replace("+aiosqlite", "")
        if "+asyncpg" in url:
            return url.replace("+asyncpg", "+psycopg")
        return url

    @property
    def sqlite_file_path(self) -> Path | None:
        """Extrai o caminho físico do arquivo `.db` quando o SQLite roda em disco."""
        if not self.is_sqlite or ":memory:" in self.database_url:
            return None
        raw = self.database_url.split(":///", 1)[-1]
        return Path(raw)


@lru_cache
def get_settings() -> Settings:
    """Devolve instância única (em cache) das configurações da aplicação."""
    return Settings()
