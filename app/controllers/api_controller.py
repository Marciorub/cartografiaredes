"""Controlador da API REST (`/health` e `/api/v1/...`).

Separar o controlador REST do controlador Web permite:
- Documentação automática e interativa no Swagger (`/docs`) com contratos Pydantic v2;
- Integração futura com scripts de análise, notebooks Python ou agentes de IA sem
  depender de parsing de HTML;
- Monitoramento padronizado do servidor em `GET /health` testando a conexão com o banco.
"""

import json

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import check_db_health, get_db
from app.schemas.cartography import ProjectCreateRequest, ProjectDetailOut, ProjectSummaryOut
from app.services.cartography_service import DomainError, cartography_service, slugify_filename

router = APIRouter()


@router.get("/health", tags=["Infraestrutura"])
async def health_check() -> dict[str, str]:
    """Verifica a saúde da aplicação e do banco de dados (SQLite WAL / PostgreSQL)."""
    settings = get_settings()
    db_ok = await check_db_health()
    return {
        "status": "ok" if db_ok else "degraded",
        "database": "ok" if db_ok else "error",
        "mode": "mvc-v1",
        "version": settings.app_version,
    }


@router.get("/api/v1/projects", response_model=list[ProjectSummaryOut], tags=["Cartografias"])
async def api_list_projects(db: AsyncSession = Depends(get_db)) -> list[ProjectSummaryOut]:
    """Lista todas as cartografias cadastradas no banco com seus contadores resumidos."""
    projects = await cartography_service.list_projects(db)
    return [
        ProjectSummaryOut(
            id=p.id,
            title=p.title,
            kind=p.kind,
            target=p.target,
            dimension=p.dimension,
            theory_version=p.theory_version,
            version=p.version,
            is_demo=p.is_demo,
            cues_count=len(p.cues),
            evidences_count=len(p.evidences),
            problems_count=len(p.problems),
            live_clues_count=len(p.live_clues),
            updated_at=p.updated_at,
        )
        for p in projects
    ]


@router.post(
    "/api/v1/projects",
    response_model=ProjectDetailOut,
    status_code=status.HTTP_201_CREATED,
    tags=["Cartografias"],
)
async def api_create_project(
    payload: ProjectCreateRequest,
    db: AsyncSession = Depends(get_db),
) -> ProjectDetailOut:
    """Cria uma nova cartografia via JSON e retorna sua estrutura completa."""
    try:
        project = await cartography_service.create_project(
            db,
            title=payload.title,
            kind=payload.kind,
            target=payload.target,
            actor_name=payload.actor_name,
        )
    except DomainError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ProjectDetailOut.model_validate(project)


@router.get("/api/v1/projects/{project_id}", response_model=ProjectDetailOut, tags=["Cartografias"])
async def api_get_project(
    project_id: str,
    db: AsyncSession = Depends(get_db),
) -> ProjectDetailOut:
    """Retorna todos os dados de uma cartografia específica (escopo, pistas, evidências, etc.)."""
    project = await cartography_service.get_project_or_none(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Cartografia não encontrada.")
    return ProjectDetailOut.model_validate(project)


@router.delete(
    "/api/v1/projects/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Cartografias"],
)
async def api_delete_project(
    project_id: str,
    db: AsyncSession = Depends(get_db),
) -> Response:
    """Remove permanentemente uma cartografia e seus registros dependentes."""
    project = await cartography_service.get_project_or_none(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Cartografia não encontrada.")
    await cartography_service.delete_project(db, project)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/api/v1/projects/{project_id}/export/json", tags=["Exportação"])
async def api_export_project_json(
    project_id: str,
    db: AsyncSession = Depends(get_db),
) -> Response:
    """Exporta a cartografia no formato JSON retrocompatível `cartografia-reconectiva-local-v1`."""
    project = await cartography_service.get_project_or_none(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Cartografia não encontrada.")
    payload = cartography_service.export_json_payload(project)
    filename = f"{slugify_filename(project.title)}.json"
    return Response(
        content=json.dumps(payload, ensure_ascii=False, indent=2),
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/api/v1/projects/{project_id}/export/markdown", tags=["Exportação"])
async def api_export_project_markdown(
    project_id: str,
    db: AsyncSession = Depends(get_db),
) -> Response:
    """Exporta o resumo estruturado da cartografia em Markdown (`.md`) para discussão no grupo."""
    project = await cartography_service.get_project_or_none(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Cartografia não encontrada.")
    md_text = cartography_service.export_markdown_report(project)
    filename = f"{slugify_filename(project.title)}_resumo.md"
    return Response(
        content=md_text,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
