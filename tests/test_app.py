"""Suíte de testes de integração — Marco 2 (MVC + SQLite WAL + HTMX + API REST).

Valida ponta a ponta:
1. Endpoints obrigatórios (`/health`, `/docs`, `/prototipo-original`) e cabeçalhos de segurança;
2. SQLite em modo WAL (`journal_mode=wal`) e chaves estrangeiras ativas (`foreign_keys=1`);
3. Fluxo completo das 5 etapas do protótipo base no banco (Fundamentação → Cartografia →
   Problematização + Snapshot v2 → Pistas-vivas → Partilha + Comparar);
4. Trava metodológica impedindo exclusão de pista com evidência vinculada;
5. Importação 100% compatível com JSON exportado pelo monolito original v1;
6. API REST (`/api/v1/projects`) e padrões de Modern Web Guidance.
"""

import json
import re

import pytest
from httpx import AsyncClient
from sqlalchemy import text

from app.controllers.web_controller import ORIGINAL_HTML_PATH
from app.core import database as db_module


@pytest.mark.asyncio
async def test_health_docs_original_and_security_headers(client: AsyncClient):
    """Garante contratos de infraestrutura, preservação do HTML v1 e headers modernos."""
    health = await client.get("/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["mode"] == "mvc-v1"
    assert health.headers.get("x-content-type-options") == "nosniff"
    assert health.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
    assert health.headers.get("x-frame-options") == "SAMEORIGIN"
    assert "camera=()" in (health.headers.get("permissions-policy") or "")

    docs = await client.get("/docs")
    assert docs.status_code == 200

    # O protótipo original dos colegas permanece acessível e intacto byte-a-byte
    orig = await client.get("/prototipo-original")
    assert orig.status_code == 200
    assert orig.content == ORIGINAL_HTML_PATH.read_bytes()


@pytest.mark.asyncio
async def test_sqlite_wal_and_foreign_keys_active(client: AsyncClient):
    """Confirma que o SQLite opera em modo WAL com chaves estrangeiras ativadas."""
    async with db_module.engine.connect() as conn:
        journal = (await conn.execute(text("PRAGMA journal_mode;"))).scalar_one()
        fk = (await conn.execute(text("PRAGMA foreign_keys;"))).scalar_one()
    assert str(journal).lower() == "wal"
    assert fk == 1


@pytest.mark.asyncio
async def test_full_five_step_cartography_flow_and_method_rules(client: AsyncClient):
    """Testa todas as 5 etapas da cartografia, trava de pista, HTMX, snapshot e comparação."""
    # 1. Criar cartografia pela interface web (sem login obrigatório)
    created = await client.post(
        "/projects",
        data={
            "title": "Cartografia da Rede Escolar",
            "kind": "Site",
            "target": "https://rede-escolar.exemplo.br",
            "actor_name": "Pesquisadora Ana",
        },
        follow_redirects=False,
    )
    assert created.status_code == 303
    match_pid = re.search(r"/projects/([^/]+)/foundation", created.headers["location"])
    assert match_pid
    pid = match_pid.group(1)

    # 2. Etapa 01: adicionar documento teórico e pista observável
    await client.post(
        f"/projects/{pid}/docs",
        data={
            "title": "Passos, Kastrup & Escóssia (2009)",
            "details": "Pistas do método da cartografia",
            "actor_name": "Pesquisadora Ana",
        },
        follow_redirects=True,
    )
    await client.post(
        f"/projects/{pid}/cues",
        data={
            "aspect": "Epistemologia reticular",
            "title": "Coautoria nas publicações da rede",
            "basis": "Derivada dos textos de fundamentação da dimensão.",
            "actor_name": "Pesquisadora Ana",
        },
        follow_redirects=True,
    )
    foundation = await client.get(f"/projects/{pid}/foundation")
    assert foundation.status_code == 200
    assert "Coautoria nas publicações da rede" in foundation.text
    match_cue = re.search(rf"/projects/{pid}/cues/([^/]+)/delete", foundation.text)
    assert match_cue
    cue_id = match_cue.group(1)

    # 3. Etapa 02: registrar evidência explícita e testar trava de exclusão da pista
    await client.post(
        f"/projects/{pid}/evidences",
        data={
            "cue_id": cue_id,
            "classification": "Explícita",
            "observation": "Relatórios assinados coletivamente por professores e estudantes.",
            "quote": "Construímos coletivamente o mapa de ações da rede.",
            "location": "Página Publicações > Cadernos 2026",
            "justification": "Demonstra produção compartilhada do conhecimento.",
            "actor_name": "Pesquisadora Ana",
        },
        follow_redirects=True,
    )
    blocked = await client.post(
        f"/projects/{pid}/cues/{cue_id}/delete",
        follow_redirects=True,
    )
    assert "evidência(s) vinculada(s)" in blocked.text

    # Parcial HTMX em modo tabela
    table_res = await client.get(f"/projects/{pid}/cartography/list?view=table")
    assert table_res.status_code == 200
    assert "<table" in table_res.text
    assert "Cadernos 2026" in table_res.text

    # 4. Etapa 03: problematização + nova leitura gerando Snapshot e avançando para v2
    await client.post(
        f"/projects/{pid}/problems",
        data={"text": "A assinatura coletiva reflete participação efetiva ou formalidade?"},
        follow_redirects=True,
    )
    prob_page = await client.get(f"/projects/{pid}/problems")
    match_prob = re.search(rf"/projects/{pid}/problems/([^/]+)/reply", prob_page.text)
    assert match_prob
    prob_id = match_prob.group(1)

    await client.post(
        f"/projects/{pid}/problems/{prob_id}/reply",
        data={
            "response": "As atas mostram oficinas abertas com revisões feitas pelos estudantes.",
            "new_version": "1",
        },
        follow_redirects=True,
    )

    # 5. Etapa 04: pista-viva + conferência do Snapshot v1 -> v2 e linha do tempo
    live_res = await client.post(
        f"/projects/{pid}/live",
        data={
            "title": "Oficinas abertas como dispositivo de coautoria",
            "problem_id": prob_id,
            "description": "A coautoria acontece nas oficinas presenciais refletidas no portal.",
            "rationale": "Emergiu do confronto entre a evidência explícita e a leitura v2.",
        },
        follow_redirects=True,
    )
    assert live_res.status_code == 200
    assert "VERSÃO 2" in live_res.text
    assert "Snapshots de versão (1)" in live_res.text
    assert "Oficinas abertas como dispositivo de coautoria" in live_res.text

    # 6. Etapa 05: colaborador + exportação Markdown e JSON compatível v1
    await client.post(
        f"/projects/{pid}/collaborators",
        data={"name": "Prof. Carlos", "role": "Revisão"},
        follow_redirects=True,
    )
    share_page = await client.get(f"/projects/{pid}/share")
    assert "Prof. Carlos" in share_page.text

    md_res = await client.get(f"/projects/{pid}/export/markdown")
    assert md_res.status_code == 200
    assert "Oficinas abertas como dispositivo de coautoria" in md_res.text

    json_res = await client.get(f"/projects/{pid}/export/json")
    assert json_res.status_code == 200
    exported = json_res.json()
    assert exported["format"] == "cartografia-reconectiva-local-v1"
    assert exported["version"] == 2
    assert len(exported["cues"]) == 1
    assert len(exported["evidences"]) == 1

    # 7. Demonstração fictícia não entra em /compare, mas projeto próprio sim
    demo_res = await client.post("/projects/demo", follow_redirects=True)
    assert demo_res.status_code == 200
    assert "Demonstração · Rede acadêmica" in demo_res.text

    compare_page = await client.get("/compare")
    assert compare_page.status_code == 200
    # Verifica especificamente o conteúdo principal (<main>), pois o seletor da sidebar lista todos os projetos
    compare_main = compare_page.text.split("<main", 1)[1]
    assert "Cartografia da Rede Escolar" in compare_main
    assert "Matriz cruzada de presença e ausência de pistas" in compare_main
    assert "Demonstração · Rede acadêmica" not in compare_main


@pytest.mark.asyncio
async def test_import_legacy_v1_json_and_rest_api(client: AsyncClient):
    """Valida importação do JSON exportado pelo monolito v1 e endpoints da API REST."""
    legacy_payload = {
        "format": "cartografia-reconectiva-local-v1",
        "title": "Projeto do Monolito Original",
        "kind": "Rede",
        "target": "https://coletivo.org",
        "dimension": "Fundamentos e Contextos",
        "aspects": ["Realidade hiperconectada"],
        "theoryVersion": "v1-local",
        "theoryNotes": "Exportado do navegador.",
        "version": 1,
        "demo": False,
        "docs": [{"id": "d1", "title": "Texto de Base", "details": "2025"}],
        "cues": [
            {
                "id": "c1",
                "aspect": "Realidade hiperconectada",
                "title": "Conexões entre coletivos",
                "basis": "Base teórica",
            }
        ],
        "evidences": [
            {
                "id": "e1",
                "cueId": "c1",
                "aspect": "Realidade hiperconectada",
                "classification": "Explícita",
                "observation": "Lista de coletivos parceiros.",
                "quote": "Rede colaborativa aberta",
                "location": "Rodapé",
                "justification": "Indica articulação em rede.",
            }
        ],
        "problems": [
            {
                "id": "p1",
                "text": "Os links de parceria estão ativos?",
                "linkedEvidence": "e1",
                "response": "",
                "status": "Em aberto",
                "version": 1,
            }
        ],
        "liveClues": [],
        "collaborators": [{"id": "col1", "name": "Beatriz", "role": "Cocriação"}],
    }

    imp = await client.post(
        "/projects/import",
        files={
            "file": (
                "legado.json",
                json.dumps(legacy_payload).encode("utf-8"),
                "application/json",
            )
        },
        follow_redirects=True,
    )
    assert imp.status_code == 200
    assert "Projeto do Monolito Original · importada" in imp.text
    assert "Conexões entre coletivos" in imp.text

    # API REST: listagem, criação, detalhamento e exclusão
    api_create = await client.post(
        "/api/v1/projects",
        json={"title": "Via API REST", "kind": "Conceito", "target": "Rizoma digital"},
    )
    assert api_create.status_code == 201
    created_id = api_create.json()["id"]

    api_list = await client.get("/api/v1/projects")
    assert api_list.status_code == 200
    assert any(p["id"] == created_id for p in api_list.json())

    api_del = await client.delete(f"/api/v1/projects/{created_id}")
    assert api_del.status_code == 204


@pytest.mark.asyncio
async def test_modern_web_guidance_markers(client: AsyncClient):
    """Confirma padrões modernos (Top Layer <dialog>, SRI, CSS Baseline) na interface."""
    home = await client.get("/")
    assert home.status_code == 200
    assert '<dialog id="dialog-new-project" closedby="any"' in home.text
    assert '<dialog id="dialog-confirm" closedby="any"' in home.text
    assert 'integrity="sha384-' in home.text

    css_res = await client.get("/static/app.css")
    assert css_res.status_code == 200
    assert "color-scheme: light dark" in css_res.text
    assert "scrollbar-width: thin" in css_res.text
    assert "field-sizing: content" in css_res.text
    assert "@view-transition" in css_res.text
