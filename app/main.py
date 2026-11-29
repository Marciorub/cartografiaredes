"""Ponto de entrada da aplicação FastAPI — Cartografia Reconectiva (Marco 1: Base v1).

Este módulo inicia o servidor web que hospeda o protótipo HTML original criado pelo
grupo de pesquisa, preparando o terreno para o desmembramento gradual em MVC com
persistência em banco de dados (SQLite WAL + FTS5, portável para PostgreSQL 16).

Por que manter este arquivo tão enxuto nesta etapa?
- Garante que `https://cartografia.marciorub.com.br` entregue imediatamente a versão
  original intacta sem exigir login durante a validação inicial com o grupo;
- Preserva os contratos obrigatórios de infraestrutura:
  * `GET /health` -> monitorado por Docker healthcheck e Uptime Kuma;
  * `GET /docs`   -> documentação automática OpenAPI/Swagger;
- Aplica cabeçalhos modernos de segurança e privacidade em todas as respostas HTTP.

Referências:
- Código HTML original preservado: `original/cartografia_reconectiva_prototipo_corrigido.html`
- Plano de arquitetura MVC: `docs/arquitetura.md`
- Protótipo experimental v2 arquivado: branch Git `archive/v2-kastrup` (tag `v2-kastrup-archive`)
"""

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse

# Diretório raiz do repositório, calculado a partir de `app/main.py`
ROOT_DIR = Path(__file__).resolve().parent.parent

# Arquivo HTML original fornecido pelos colegas (mantido intocado como referência)
ORIGINAL_HTML_PATH = ROOT_DIR / "original" / "cartografia_reconectiva_prototipo_corrigido.html"


def create_app() -> FastAPI:
    """Fábrica da aplicação FastAPI (App Factory).

    Usar uma função fábrica facilita os testes automatizados em `tests/test_app.py`,
    permitindo instanciar a aplicação de forma isolada a cada caso de teste.
    """
    app = FastAPI(
        title="Cartografia Reconectiva",
        description=(
            "Sistema web de apoio à elaboração de cartografias segundo o Método da "
            "Cartografia (Pesquisa-Intervenção — Passos, Kastrup & Escóssia). "
            "Marco 1: hospedagem do protótipo original v1 com endpoints padrão /health e /docs."
        ),
        version="1.0.0-original",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    @app.middleware("http")
    async def security_privacy_headers_middleware(request: Request, call_next):
        """Adiciona cabeçalhos padrão de segurança e privacidade (Modern Web Guidance).

        - `X-Content-Type-Options: nosniff`: impede interpretação indevida de MIME types;
        - `Referrer-Policy`: limita vazamento de URL em links externos;
        - `X-Frame-Options: SAMEORIGIN`: protege contra clickjacking mantendo iframes internos;
        - `Permissions-Policy`: desativa APIs sensíveis do navegador não utilizadas pelo app.
        """
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
        )
        return response

    @app.get("/health", tags=["Infraestrutura"])
    async def health_check() -> dict[str, str]:
        """Endpoint obrigatório de verificação de saúde (Uptime Kuma e Docker)."""
        return {
            "status": "ok",
            "mode": "original-v1",
            "version": "1.0.0-original",
        }

    @app.get("/", include_in_schema=False)
    @app.get("/prototipo-original", include_in_schema=False)
    async def serve_original_prototype() -> FileResponse:
        """Entrega o protótipo HTML original intacto diretamente na raiz do site.

        Nota de cache: enviamos `Cache-Control: no-cache` para que o navegador sempre
        revalide o arquivo quando publicarmos atualizações no servidor.
        """
        if not ORIGINAL_HTML_PATH.is_file():
            raise HTTPException(
                status_code=500,
                detail="Arquivo do protótipo original não encontrado em original/.",
            )
        return FileResponse(
            path=ORIGINAL_HTML_PATH,
            media_type="text/html; charset=utf-8",
            headers={"Cache-Control": "no-cache"},
        )

    return app


# Instância ASGI usada pelo Uvicorn (`uvicorn app.main:app --host 0.0.0.0 --port 8000`)
app = create_app()
