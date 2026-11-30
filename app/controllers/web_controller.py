"""Controlador Web/HTMX (camada Controller do MVC).

Responsável por renderizar as Views Jinja2 (`app/templates/`) e receber submissões
de formulários HTML seguindo o padrão **Post/Redirect/Get (PRG)**:
- Toda escrita (`POST`) delega a regra ao `CartographyService` e redireciona (`303 See Other`)
  com mensagem de retorno via query string (`?msg=...&kind=ok|error`), evitando duplicação
  de envio caso o pesquisador atualize a página;
- Filtros e alternância **Cards / Tabela** na Etapa 02 usam **HTMX** (`/cartography/list`),
  atualizando apenas a lista de evidências sem recarregar o restante da página;
- Preserva `/prototipo-original` servindo o arquivo HTML monolítico original intacto.
"""

import json
from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.templates import templates
from app.models.cartography import CartographyProject
from app.services.cartography_service import DomainError, cartography_service, slugify_filename

router = APIRouter(include_in_schema=False)

# Caminho canônico do protótipo original imutável (preservado como referência histórica)
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
ORIGINAL_HTML_PATH = ROOT_DIR / "original" / "cartografia_reconectiva_prototipo_corrigido.html"


def _redirect(url: str, msg: str = "", kind: str = "ok") -> RedirectResponse:
    """Monta redirecionamento PRG (303) com mensagem opcional para o toast da Top Layer."""
    if msg:
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}msg={quote(msg)}&kind={quote(kind)}"
    return RedirectResponse(url=url, status_code=status.HTTP_303_SEE_OTHER)


def _base_context(
    request: Request,
    *,
    page: str,
    projects: list[CartographyProject],
    active_project: CartographyProject | None = None,
    **extra,
) -> dict:
    """Prepara o contexto comum exigido pelo layout `base.html` em todas as telas."""
    return {
        "request": request,
        "page": page,
        "projects": projects,
        "active_project": active_project,
        "flash_msg": request.query_params.get("msg", ""),
        "flash_kind": request.query_params.get("kind", "ok"),
        **extra,
    }


async def _require_project(db: AsyncSession, project_id: str) -> CartographyProject:
    """Busca o projeto completo ou lança 404 claro caso não exista."""
    project = await cartography_service.get_project_or_none(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Cartografia não encontrada.")
    return project


# ----------------------------------------------------------------------
# Início (Minhas cartografias), Comparação e Referência Histórica v1
# ----------------------------------------------------------------------
@router.get("/", response_class=HTMLResponse)
async def page_dashboard(request: Request, db: AsyncSession = Depends(get_db)):
    """Tela inicial: Hero, contadores dos projetos próprios e grade de cartografias."""
    projects = await cartography_service.list_projects(db)
    own_projects = [p for p in projects if not p.is_demo]
    stats = {
        "projects": len(own_projects),
        "evidences": sum(len(p.evidences) for p in own_projects),
        "problems": sum(len(p.problems) for p in own_projects),
    }
    return templates.TemplateResponse(
        request,
        "pages/dashboard.html",
        _base_context(request, page="dashboard", projects=projects, stats=stats),
    )


@router.get("/compare", response_class=HTMLResponse)
async def page_compare(request: Request, db: AsyncSession = Depends(get_db)):
    """Pesquisa em rede: quadro quantitativo + matriz cruzada de presença/ausência de pistas."""
    projects = await cartography_service.list_projects(db)
    comparison = await cartography_service.build_comparison(db)
    return templates.TemplateResponse(
        request,
        "pages/compare.html",
        _base_context(request, page="compare", projects=projects, comparison=comparison),
    )


@router.get("/prototipo-original")
async def serve_original_prototype_file() -> FileResponse:
    """Entrega o protótipo HTML monolítico original intacto para comparação histórica."""
    if not ORIGINAL_HTML_PATH.is_file():
        raise HTTPException(status_code=404, detail="Protótipo original não encontrado.")
    return FileResponse(
        path=ORIGINAL_HTML_PATH,
        media_type="text/html; charset=utf-8",
        headers={"Cache-Control": "no-cache"},
    )


# ----------------------------------------------------------------------
# Ações de Projeto (criar, abrir demonstração, importar JSON e excluir)
# ----------------------------------------------------------------------
@router.post("/projects")
async def action_create_project(
    title: str = Form(...),
    kind: str = Form("Site"),
    target: str = Form(...),
    actor_name: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    """Cria uma nova cartografia e redireciona direto para a Etapa 01 (Fundamentação)."""
    try:
        project = await cartography_service.create_project(
            db, title=title, kind=kind, target=target, actor_name=actor_name
        )
    except DomainError as exc:
        return _redirect("/", str(exc), "error")
    return _redirect(
        f"/projects/{project.id}/foundation",
        "Nova cartografia criada no banco de dados. Comece pela fundamentação.",
    )


@router.post("/projects/demo")
async def action_open_demo(
    actor_name: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    """Abre (ou cria na primeira vez) a demonstração fictícia fiel ao protótipo original."""
    demo = await cartography_service.get_or_create_demo_project(db, actor_name=actor_name)
    return _redirect(
        f"/projects/{demo.id}/foundation",
        "Demonstração aberta: dados inteiramente fictícios para explorar o fluxo.",
    )


@router.post("/projects/import")
async def action_import_project(
    file: UploadFile = File(...),
    actor_name: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    """Importa um arquivo JSON exportado pelo protótipo original v1 ou por este sistema MVC."""
    try:
        raw_bytes = await file.read()
        raw_data = json.loads(raw_bytes.decode("utf-8"))
        project = await cartography_service.import_json_payload(
            db, raw_data, actor_name=actor_name
        )
    except (UnicodeDecodeError, json.JSONDecodeError, DomainError) as exc:
        msg = str(exc) if isinstance(exc, DomainError) else "Arquivo JSON inválido ou corrompido."
        return _redirect("/", msg, "error")
    return _redirect(
        f"/projects/{project.id}/foundation",
        "Cartografia importada e salva no banco de dados com sucesso!",
    )


@router.post("/projects/{project_id}/delete")
async def action_delete_project(project_id: str, db: AsyncSession = Depends(get_db)):
    project = await _require_project(db, project_id)
    title = project.title
    await cartography_service.delete_project(db, project)
    return _redirect("/", f'Cartografia "{title}" excluída permanentemente.')


# ----------------------------------------------------------------------
# Etapa 01 — Fundamentação (Escopo, Documentos Teóricos e Pistas)
# ----------------------------------------------------------------------
@router.get("/projects/{project_id}/foundation", response_class=HTMLResponse)
async def page_foundation(
    project_id: str, request: Request, db: AsyncSession = Depends(get_db)
):
    projects = await cartography_service.list_projects(db)
    project = await _require_project(db, project_id)
    return templates.TemplateResponse(
        request,
        "pages/foundation.html",
        _base_context(request, page="foundation", projects=projects, active_project=project),
    )


@router.post("/projects/{project_id}/scope")
async def action_update_scope(
    project_id: str,
    title: str = Form(...),
    kind: str = Form("Site"),
    target: str = Form(...),
    dimension: str = Form(...),
    theory_version: str = Form(...),
    aspects_text: str = Form(...),
    theory_notes: str = Form(""),
    bump_version: str = Form(""),
    actor_name: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    project = await _require_project(db, project_id)
    try:
        updated = await cartography_service.update_scope(
            db,
            project,
            title=title,
            kind=kind,
            target=target,
            dimension=dimension,
            theory_version=theory_version,
            aspects_text=aspects_text,
            theory_notes=theory_notes,
            bump_version=bool(bump_version),
            actor_name=actor_name,
        )
    except DomainError as exc:
        return _redirect(f"/projects/{project_id}/foundation", str(exc), "error")
    return _redirect(
        f"/projects/{updated.id}/foundation",
        f"Escopo atualizado (Versão {updated.version}).",
    )


@router.post("/projects/{project_id}/docs")
async def action_add_doc(
    project_id: str,
    title: str = Form(...),
    details: str = Form(""),
    actor_name: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    project = await _require_project(db, project_id)
    try:
        await cartography_service.add_doc(
            db, project, title=title, details=details, actor_name=actor_name
        )
    except DomainError as exc:
        return _redirect(f"/projects/{project_id}/foundation", str(exc), "error")
    return _redirect(f"/projects/{project_id}/foundation", "Referência teórica registrada.")


@router.post("/projects/{project_id}/docs/{doc_id}/edit")
async def action_edit_doc(
    project_id: str,
    doc_id: str,
    title: str = Form(...),
    details: str = Form(""),
    actor_name: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    project = await _require_project(db, project_id)
    try:
        await cartography_service.update_doc(
            db, project, doc_id, title=title, details=details, actor_name=actor_name
        )
    except DomainError as exc:
        return _redirect(f"/projects/{project_id}/foundation", str(exc), "error")
    return _redirect(f"/projects/{project_id}/foundation", "Referência atualizada.")


@router.post("/projects/{project_id}/docs/{doc_id}/delete")
async def action_delete_doc(
    project_id: str,
    doc_id: str,
    actor_name: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    project = await _require_project(db, project_id)
    try:
        await cartography_service.delete_doc(db, project, doc_id, actor_name=actor_name)
    except DomainError as exc:
        return _redirect(f"/projects/{project_id}/foundation", str(exc), "error")
    return _redirect(f"/projects/{project_id}/foundation", "Referência removida.")


@router.post("/projects/{project_id}/cues")
async def action_add_cue(
    project_id: str,
    aspect: str = Form(...),
    title: str = Form(...),
    basis: str = Form(""),
    actor_name: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    project = await _require_project(db, project_id)
    try:
        await cartography_service.add_cue(
            db, project, aspect=aspect, title=title, basis=basis, actor_name=actor_name
        )
    except DomainError as exc:
        return _redirect(f"/projects/{project_id}/foundation", str(exc), "error")
    return _redirect(f"/projects/{project_id}/foundation", "Pista teórica registrada.")


@router.post("/projects/{project_id}/cues/{cue_id}/edit")
async def action_edit_cue(
    project_id: str,
    cue_id: str,
    aspect: str = Form(...),
    title: str = Form(...),
    basis: str = Form(""),
    actor_name: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    project = await _require_project(db, project_id)
    try:
        await cartography_service.update_cue(
            db, project, cue_id, aspect=aspect, title=title, basis=basis, actor_name=actor_name
        )
    except DomainError as exc:
        return _redirect(f"/projects/{project_id}/foundation", str(exc), "error")
    return _redirect(f"/projects/{project_id}/foundation", "Pista teórica atualizada.")


@router.post("/projects/{project_id}/cues/{cue_id}/delete")
async def action_delete_cue(
    project_id: str,
    cue_id: str,
    actor_name: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    project = await _require_project(db, project_id)
    try:
        await cartography_service.delete_cue(db, project, cue_id, actor_name=actor_name)
    except DomainError as exc:
        return _redirect(f"/projects/{project_id}/foundation", str(exc), "error")
    return _redirect(f"/projects/{project_id}/foundation", "Pista teórica removida.")


# ----------------------------------------------------------------------
# Etapa 02 — Cartografia Inicial (Evidências + Parcial HTMX Cards/Tabela)
# ----------------------------------------------------------------------
def _filter_evidences(
    project: CartographyProject, classification: str, aspect: str
) -> list:
    """Filtra a lista de evidências por classificação e/ou aspecto sem tocar no banco novamente."""
    items = list(project.evidences)
    if classification and classification != "all":
        items = [e for e in items if e.classification == classification]
    if aspect and aspect != "all":
        items = [e for e in items if e.aspect == aspect]
    return items


@router.get("/projects/{project_id}/cartography", response_class=HTMLResponse)
async def page_cartography(
    project_id: str,
    request: Request,
    view: str = "cards",
    classification: str = "all",
    aspect: str = "all",
    db: AsyncSession = Depends(get_db),
):
    projects = await cartography_service.list_projects(db)
    project = await _require_project(db, project_id)
    cues_by_id = {c.id: c for c in project.cues}
    used_cue_ids = {e.cue_id for e in project.evidences if e.cue_id}
    missing_cues = [c for c in project.cues if c.id not in used_cue_ids]
    filtered = _filter_evidences(project, classification, aspect)

    return templates.TemplateResponse(
        request,
        "pages/cartography.html",
        _base_context(
            request,
            page="cartography",
            projects=projects,
            active_project=project,
            evidences=filtered,
            cues_by_id=cues_by_id,
            missing_cues=missing_cues,
            explicit_count=sum(1 for e in project.evidences if e.classification == "Explícita"),
            inferred_count=sum(1 for e in project.evidences if e.classification == "Inferida"),
            view_mode="table" if view == "table" else "cards",
            filter_classification=classification,
            filter_aspect=aspect,
        ),
    )


@router.get("/projects/{project_id}/cartography/list", response_class=HTMLResponse)
async def partial_cartography_list(
    project_id: str,
    request: Request,
    view: str = "cards",
    classification: str = "all",
    aspect: str = "all",
    db: AsyncSession = Depends(get_db),
):
    """Fragmento parcial HTMX que alterna Cards/Tabela e aplica filtros sem reload."""
    project = await _require_project(db, project_id)
    cues_by_id = {c.id: c for c in project.cues}
    filtered = _filter_evidences(project, classification, aspect)
    return templates.TemplateResponse(
        request,
        "partials/evidence_list.html",
        {
            "request": request,
            "active_project": project,
            "evidences": filtered,
            "cues_by_id": cues_by_id,
            "view_mode": "table" if view == "table" else "cards",
        },
    )


@router.post("/projects/{project_id}/evidences")
async def action_add_evidence(
    project_id: str,
    cue_id: str = Form(...),
    classification: str = Form("Explícita"),
    observation: str = Form(...),
    quote: str = Form(""),
    location: str = Form(""),
    justification: str = Form(""),
    actor_name: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    project = await _require_project(db, project_id)
    try:
        await cartography_service.add_evidence(
            db,
            project,
            cue_id=cue_id,
            classification=classification,
            observation=observation,
            quote=quote,
            location=location,
            justification=justification,
            actor_name=actor_name,
        )
    except DomainError as exc:
        return _redirect(f"/projects/{project_id}/cartography", str(exc), "error")
    return _redirect(f"/projects/{project_id}/cartography", "Evidência registrada com sucesso.")


@router.post("/projects/{project_id}/evidences/{evidence_id}/edit")
async def action_edit_evidence(
    project_id: str,
    evidence_id: str,
    cue_id: str = Form(...),
    classification: str = Form("Explícita"),
    observation: str = Form(...),
    quote: str = Form(""),
    location: str = Form(""),
    justification: str = Form(""),
    actor_name: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    project = await _require_project(db, project_id)
    try:
        await cartography_service.update_evidence(
            db,
            project,
            evidence_id,
            cue_id=cue_id,
            classification=classification,
            observation=observation,
            quote=quote,
            location=location,
            justification=justification,
            actor_name=actor_name,
        )
    except DomainError as exc:
        return _redirect(f"/projects/{project_id}/cartography", str(exc), "error")
    return _redirect(f"/projects/{project_id}/cartography", "Evidência atualizada.")


@router.post("/projects/{project_id}/evidences/{evidence_id}/delete")
async def action_delete_evidence(
    project_id: str,
    evidence_id: str,
    actor_name: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    project = await _require_project(db, project_id)
    try:
        await cartography_service.delete_evidence(
            db, project, evidence_id, actor_name=actor_name
        )
    except DomainError as exc:
        return _redirect(f"/projects/{project_id}/cartography", str(exc), "error")
    return _redirect(f"/projects/{project_id}/cartography", "Evidência removida.")


# ----------------------------------------------------------------------
# Etapa 03 — Problematizações
# ----------------------------------------------------------------------
@router.get("/projects/{project_id}/problems", response_class=HTMLResponse)
async def page_problems(
    project_id: str, request: Request, db: AsyncSession = Depends(get_db)
):
    projects = await cartography_service.list_projects(db)
    project = await _require_project(db, project_id)
    cues_by_id = {c.id: c for c in project.cues}
    evidences_by_id = {e.id: e for e in project.evidences}
    return templates.TemplateResponse(
        request,
        "pages/problems.html",
        _base_context(
            request,
            page="problems",
            projects=projects,
            active_project=project,
            cues_by_id=cues_by_id,
            evidences_by_id=evidences_by_id,
        ),
    )


@router.post("/projects/{project_id}/problems")
async def action_add_problem(
    project_id: str,
    text: str = Form(...),
    linked_evidence_id: str = Form(""),
    actor_name: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    project = await _require_project(db, project_id)
    try:
        await cartography_service.add_problem(
            db,
            project,
            text=text,
            linked_evidence_id=linked_evidence_id,
            actor_name=actor_name,
        )
    except DomainError as exc:
        return _redirect(f"/projects/{project_id}/problems", str(exc), "error")
    return _redirect(f"/projects/{project_id}/problems", "Problematização registrada.")


@router.post("/projects/{project_id}/problems/{problem_id}/reply")
async def action_reply_problem(
    project_id: str,
    problem_id: str,
    response: str = Form(...),
    new_version: str = Form(""),
    actor_name: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    project = await _require_project(db, project_id)
    try:
        await cartography_service.reply_problem(
            db,
            project,
            problem_id,
            response=response,
            new_version=bool(new_version),
            actor_name=actor_name,
        )
    except DomainError as exc:
        return _redirect(f"/projects/{project_id}/problems", str(exc), "error")
    return _redirect(f"/projects/{project_id}/problems", "Nova leitura registrada.")


@router.post("/projects/{project_id}/problems/{problem_id}/delete")
async def action_delete_problem(
    project_id: str,
    problem_id: str,
    actor_name: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    project = await _require_project(db, project_id)
    try:
        await cartography_service.delete_problem(
            db, project, problem_id, actor_name=actor_name
        )
    except DomainError as exc:
        return _redirect(f"/projects/{project_id}/problems", str(exc), "error")
    return _redirect(f"/projects/{project_id}/problems", "Problematização removida.")


# ----------------------------------------------------------------------
# Etapa 04 — Pistas-vivas, Snapshots e Linha do Tempo
# ----------------------------------------------------------------------
@router.get("/projects/{project_id}/live", response_class=HTMLResponse)
async def page_live(
    project_id: str, request: Request, db: AsyncSession = Depends(get_db)
):
    projects = await cartography_service.list_projects(db)
    project = await _require_project(db, project_id)
    problems_by_id = {q.id: q for q in project.problems}
    return templates.TemplateResponse(
        request,
        "pages/live.html",
        _base_context(
            request,
            page="live",
            projects=projects,
            active_project=project,
            problems_by_id=problems_by_id,
        ),
    )


@router.post("/projects/{project_id}/live")
async def action_add_live(
    project_id: str,
    title: str = Form(...),
    problem_id: str = Form(...),
    description: str = Form(...),
    rationale: str = Form(""),
    actor_name: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    project = await _require_project(db, project_id)
    try:
        await cartography_service.add_live_clue(
            db,
            project,
            title=title,
            problem_id=problem_id,
            description=description,
            rationale=rationale,
            actor_name=actor_name,
        )
    except DomainError as exc:
        return _redirect(f"/projects/{project_id}/live", str(exc), "error")
    return _redirect(f"/projects/{project_id}/live", "Pista-viva registrada com sucesso.")


@router.post("/projects/{project_id}/live/{live_id}/delete")
async def action_delete_live(
    project_id: str,
    live_id: str,
    actor_name: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    project = await _require_project(db, project_id)
    try:
        await cartography_service.delete_live_clue(
            db, project, live_id, actor_name=actor_name
        )
    except DomainError as exc:
        return _redirect(f"/projects/{project_id}/live", str(exc), "error")
    return _redirect(f"/projects/{project_id}/live", "Pista-viva removida.")


# ----------------------------------------------------------------------
# Etapa 05 — Colaboração, Partilha e Exportação (JSON / Markdown)
# ----------------------------------------------------------------------
@router.get("/projects/{project_id}/share", response_class=HTMLResponse)
async def page_share(
    project_id: str, request: Request, db: AsyncSession = Depends(get_db)
):
    projects = await cartography_service.list_projects(db)
    project = await _require_project(db, project_id)
    return templates.TemplateResponse(
        request,
        "pages/share.html",
        _base_context(request, page="share", projects=projects, active_project=project),
    )


@router.post("/projects/{project_id}/collaborators")
async def action_add_collaborator(
    project_id: str,
    name: str = Form(...),
    role: str = Form("Leitura"),
    actor_name: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    project = await _require_project(db, project_id)
    try:
        await cartography_service.add_collaborator(
            db, project, name=name, role=role, actor_name=actor_name
        )
    except DomainError as exc:
        return _redirect(f"/projects/{project_id}/share", str(exc), "error")
    return _redirect(f"/projects/{project_id}/share", "Participante previsto registrado.")


@router.post("/projects/{project_id}/collaborators/{collab_id}/delete")
async def action_delete_collaborator(
    project_id: str,
    collab_id: str,
    actor_name: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    project = await _require_project(db, project_id)
    try:
        await cartography_service.delete_collaborator(
            db, project, collab_id, actor_name=actor_name
        )
    except DomainError as exc:
        return _redirect(f"/projects/{project_id}/share", str(exc), "error")
    return _redirect(f"/projects/{project_id}/share", "Participante removido.")


@router.get("/projects/{project_id}/export/json")
async def download_project_json(
    project_id: str, db: AsyncSession = Depends(get_db)
) -> Response:
    """Download direto do arquivo JSON compatível com o protótipo v1."""
    project = await _require_project(db, project_id)
    payload = cartography_service.export_json_payload(project)
    filename = f"{slugify_filename(project.title)}.json"
    return Response(
        content=json.dumps(payload, ensure_ascii=False, indent=2),
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/projects/{project_id}/export/markdown")
async def download_project_markdown(
    project_id: str, db: AsyncSession = Depends(get_db)
) -> Response:
    """Download direto do resumo em Markdown (`.md`) para discussão em grupo."""
    project = await _require_project(db, project_id)
    md_text = cartography_service.export_markdown_report(project)
    filename = f"{slugify_filename(project.title)}_resumo.md"
    return Response(
        content=md_text,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
