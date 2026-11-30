"""Fixtures Pytest com banco SQLite temporário isolado por teste (`tmp_path`).

Por que isolar o banco nos testes?
- Nunca toca nem polui o banco real de desenvolvimento em `data/cartografia.db`;
- Cada teste começa com um banco limpo, validando inclusive a ativação real do
  modo WAL (`PRAGMA journal_mode=WAL`) e das chaves estrangeiras (`foreign_keys=ON`).
"""

from pathlib import Path

import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.core import database as db_module
from app.main import create_app


@pytest_asyncio.fixture
async def client(tmp_path: Path):
    """Fornece um cliente HTTP assíncrono ligado a uma instância limpa da aplicação."""
    db_path = tmp_path / "test_cartografia.db"
    db_module.configure_engine(f"sqlite+aiosqlite:///{db_path.as_posix()}")
    await db_module.init_db()

    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac

    await db_module.engine.dispose()
