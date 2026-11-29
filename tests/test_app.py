"""Suíte de testes automatizados — Marco 1 (Protótipo Original v1 hospedado via FastAPI).

Cada teste aqui documenta e protege um contrato essencial da aplicação:
1. Saúde e documentação automática da API (`/health` e `/docs`);
2. Entrega fiel (byte-a-byte) do protótipo HTML original em `/` e `/prototipo-original`;
3. Presença dos cabeçalhos HTTP de segurança e privacidade.

Como executar localmente (Windows PowerShell):
    .venv\\Scripts\\pytest.exe -v
"""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import ORIGINAL_HTML_PATH, create_app


@pytest.mark.asyncio
async def test_health_and_docs():
    """Garante que `/health` e `/docs` respondem corretamente para monitoramento e inspeção."""
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        health = await client.get("/health")
        assert health.status_code == 200
        payload = health.json()
        assert payload["status"] == "ok"
        assert payload["mode"] == "original-v1"

        docs = await client.get("/docs")
        assert docs.status_code == 200


@pytest.mark.asyncio
async def test_root_serves_original_html_with_security_headers():
    """Valida que a raiz `/` entrega exatamente o protótipo HTML original com cabeçalhos seguros."""
    app = create_app()
    expected_bytes = ORIGINAL_HTML_PATH.read_bytes()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        res = await client.get("/")
        assert res.status_code == 200
        assert "text/html" in res.headers.get("content-type", "")
        # Compara bytes brutos para ser independente de quebra de linha (CRLF no Windows vs LF no Linux)
        assert res.content == expected_bytes

        # Verificação dos cabeçalhos de segurança e privacidade aplicados pelo middleware
        assert res.headers.get("x-content-type-options") == "nosniff"
        assert res.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
        assert res.headers.get("x-frame-options") == "SAMEORIGIN"
        assert "camera=()" in (res.headers.get("permissions-policy") or "")

        # O alias histórico `/prototipo-original` também deve entregar o mesmo HTML intacto
        alias = await client.get("/prototipo-original")
        assert alias.status_code == 200
        assert alias.content == expected_bytes
