"""Ponto de entrada da aplicação FastAPI — Cartografia Reconectiva (Marco 2: MVC + SQLite WAL).

Este módulo monta a aplicação seguindo o padrão **App Factory** (`create_app()`):
1. Inicializa o banco de dados relacional no evento `lifespan` (`init_db()`);
2. Serve arquivos estáticos enxutos em `/static` (`app.css` e `modern-ui.js`, sem npm/build);
3. Aplica cabeçalhos modernos de segurança e privacidade em todas as respostas HTTP;
4. Registra separadamente:
   - `api_controller`: `GET /health` e API REST `/api/v1/...` (documentada em `/docs`);
   - `web_controller`: interface HTML/HTMX fiel às 5 etapas do protótipo dos colegas
     + referência estática preservada em `/prototipo-original`.
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles

from app.controllers import api_controller, web_controller
from app.core.config import get_settings
from app.core.database import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Gerencia inicialização do banco de dados no startup do servidor ASGI."""
    await init_db()
    yield


def create_app() -> FastAPI:
    """Fábrica da instância FastAPI (permite criar instâncias isoladas nos testes)."""
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        description=(
            "Sistema web MVC com SQLite WAL (portável para PostgreSQL 16) para apoio à "
            "Cartografia Reconectiva, fiel às 5 etapas do protótipo base do grupo de pesquisa."
        ),
        version=settings.app_version,
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # Arquivos estáticos locais (CSS complementar ao Tailwind CDN e utilitários Top Layer)
    static_dir = Path(__file__).resolve().parent / "static"
    static_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    @app.middleware("http")
    async def security_privacy_headers_middleware(request: Request, call_next):
        """Aplica cabeçalhos padrão de segurança e privacidade (Modern Web Guidance)."""
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
        )
        return response

    # Controladores MVC: API REST (/health + /api/v1) e Interface Web/HTMX
    app.include_router(api_controller.router)
    app.include_router(web_controller.router)

    return app


# Instância ASGI usada pelo Uvicorn (`uvicorn app.main:app --host 0.0.0.0 --port 8000`)
app = create_app()
