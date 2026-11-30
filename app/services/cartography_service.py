"""Serviço de domínio da Cartografia Reconectiva (camada Service).

Concentra todas as regras metodológicas herdadas do protótipo original dos colegas,
agora garantidas de forma consistente no servidor (tanto para Views HTML quanto para
a API REST `/api/v1`):

1. **Criação padrão e demonstração fictícia**: reproduz fielmente a estrutura inicial
   e o caso demonstrativo "Demonstração · Rede acadêmica" do monolito v1;
2. **Trava de integridade metodológica**: impede excluir uma pista teórica que já
   possui evidências vinculadas (exige revisar ou remover as evidências antes);
3. **Versionamento e Snapshots**: preserva retratos históricos automaticamente quando
   aspectos são alterados com evidências existentes ou ao registrar uma nova leitura;
4. **Comparação cruzada**: oculta demonstrações fictícias e monta a matriz de presença
   (Explícitas/Inferidas) e ausência de pistas entre cartografias próprias;
5. **Interoperabilidade JSON v1 e Resumo Markdown**: exporta e importa exatamente o
   formato `cartografia-reconectiva-local-v1`, permitindo migrar projetos do navegador.
"""

import re
import unicodedata
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.templates import (
    COLLABORATOR_ROLES,
    DEFAULT_ASPECTS,
    DEFAULT_DIMENSION,
    DEFAULT_THEORY_VERSION,
    EVIDENCE_CLASSIFICATIONS,
    PROJECT_KINDS,
)
from app.models.cartography import (
    CartographyProject,
    Collaborator,
    Evidence,
    HistoryEvent,
    LiveClue,
    Problem,
    ProjectSnapshot,
    TheoreticalCue,
    TheoreticalDoc,
)
from app.repositories.cartography_repo import cartography_repo


class DomainError(ValueError):
    """Exceção de regra de negócio/método traduzida em aviso amigável na interface."""


def _utcnow() -> datetime:
    return datetime.now(UTC)


def slugify_filename(text: str) -> str:
    """Normaliza o título do projeto para gerar nomes de arquivos seguros (`.json` / `.md`)."""
    norm = unicodedata.normalize("NFD", str(text or "cartografia"))
    ascii_only = "".join(ch for ch in norm if unicodedata.category(ch) != "Mn")
    clean = re.sub(r"[^a-zA-Z0-9]+", "_", ascii_only).strip("_").lower()
    return (clean or "cartografia")[:50]


class CartographyService:
    """Orquestra as operações de domínio sobre projetos cartográficos."""

    def _record_event(
        self,
        db: AsyncSession,
        project: CartographyProject,
        event: str,
        actor_name: str = "",
    ) -> None:
        """Adiciona um marco na linha do tempo e atualiza `updated_at` do projeto."""
        project.updated_at = _utcnow()
        db.add(
            HistoryEvent(
                project_id=project.id,
                event=event,
                actor_name=actor_name.strip()[:120],
                version=project.version,
            )
        )

    def _create_snapshot(
        self,
        db: AsyncSession,
        project: CartographyProject,
        summary: str,
    ) -> None:
        """Congela um retrato da versão atual antes que a cartografia avance de versão."""
        db.add(
            ProjectSnapshot(
                project_id=project.id,
                version=project.version,
                summary=summary[:300],
                payload=self.export_json_payload(project),
            )
        )

    # ------------------------------------------------------------------
    # Projetos (listagem, criação, demonstração, escopo e exclusão)
    # ------------------------------------------------------------------
    async def list_projects(self, db: AsyncSession) -> list[CartographyProject]:
        return await cartography_repo.list_projects(db)

    async def get_project_or_none(
        self, db: AsyncSession, project_id: str
    ) -> CartographyProject | None:
        return await cartography_repo.get_project_full(db, project_id)

    async def create_project(
        self,
        db: AsyncSession,
        *,
        title: str,
        kind: str,
        target: str,
        actor_name: str = "",
    ) -> CartographyProject:
        """Cria uma nova cartografia vazia com os 3 aspectos padrão do protótipo v1."""
        clean_title = title.strip()
        clean_target = target.strip()
        if not clean_title:
            raise DomainError("Informe um título para a cartografia.")
        if not clean_target:
            raise DomainError("Informe a URL ou descrição do objeto a cartografar.")

        safe_kind = kind if kind in PROJECT_KINDS else "Site"
        project = CartographyProject(
            title=clean_title[:200],
            kind=safe_kind,
            target=clean_target[:500],
            dimension=DEFAULT_DIMENSION,
            aspects=list(DEFAULT_ASPECTS),
            theory_version=DEFAULT_THEORY_VERSION,
            theory_notes="",
            version=1,
            is_demo=False,
        )
        db.add(project)
        await db.flush()
        self._record_event(db, project, "Cartografia criada (estrutura inicial).", actor_name)
        await db.commit()
        return await cartography_repo.get_project_full(db, project.id)  # type: ignore[return-value]

    async def get_or_create_demo_project(
        self, db: AsyncSession, actor_name: str = ""
    ) -> CartographyProject:
        """Abre (ou cria sob demanda) a demonstração fictícia fiel ao protótipo original."""
        existing = await cartography_repo.find_demo_project(db)
        if existing:
            return await cartography_repo.get_project_full(db, existing.id)  # type: ignore[return-value]

        project = CartographyProject(
            title="Demonstração · Rede acadêmica",
            kind="Site",
            target="https://exemplo.org/rede",
            dimension=DEFAULT_DIMENSION,
            aspects=list(DEFAULT_ASPECTS),
            theory_version="Demonstração · critérios não validados",
            theory_notes=(
                "Este projeto é inteiramente fictício e existe apenas para demonstrar "
                "a interface. As pistas e evidências abaixo não foram extraídas de um site real."
            ),
            version=1,
            is_demo=True,
        )
        db.add(project)
        await db.flush()

        # 3 pistas ilustrativas idênticas às do protótipo original
        c1 = TheoreticalCue(
            project_id=project.id,
            aspect=DEFAULT_ASPECTS[0],
            title="Articulação entre instituições e territórios",
            basis="Hipótese ilustrativa; validar com os documentos teóricos antes de usar em pesquisa.",
        )
        c2 = TheoreticalCue(
            project_id=project.id,
            aspect=DEFAULT_ASPECTS[1],
            title="Produção coletiva do conhecimento",
            basis="Hipótese ilustrativa; validar com os documentos teóricos antes de usar em pesquisa.",
        )
        c3 = TheoreticalCue(
            project_id=project.id,
            aspect=DEFAULT_ASPECTS[2],
            title="Integração entre ambientes físicos e digitais",
            basis="Hipótese ilustrativa; validar com os documentos teóricos antes de usar em pesquisa.",
        )
        db.add_all([c1, c2, c3])
        await db.flush()

        # 2 evidências fictícias (deixando a 3ª pista sem evidência para demonstrar o painel lateral)
        ev1 = Evidence(
            project_id=project.id,
            cue_id=c1.id,
            aspect=DEFAULT_ASPECTS[0],
            classification="Inferida",
            observation="Exemplo fictício: uma lista de instituições de diferentes lugares aparece na mesma página.",
            quote="",
            location="Seção de instituições participantes (fictícia)",
            justification=(
                "Essa configuração pode sugerir articulação territorial, mas não comprova "
                "interação efetiva entre as instituições."
            ),
        )
        ev2 = Evidence(
            project_id=project.id,
            cue_id=c2.id,
            aspect=DEFAULT_ASPECTS[1],
            classification="Explícita",
            observation="Exemplo fictício de texto sobre uma ação conjunta.",
            quote="[Citação fictícia, apenas para demonstrar o campo de evidência textual.]",
            location="Seção de atividades (fictícia)",
            justification=(
                "Uma declaração de produção coletiva poderia ser uma pista, caso aparecesse "
                "realmente na fonte."
            ),
        )
        db.add_all([ev1, ev2])
        await db.flush()

        db.add(
            Problem(
                project_id=project.id,
                linked_evidence_id=ev1.id,
                text="A presença de instituições na mesma página basta para afirmar que existe uma rede colaborativa?",
                response="",
                status="Em aberto",
                version=1,
            )
        )
        self._record_event(
            db, project, "Demonstração fictícia criada para exploração da interface.", actor_name
        )
        await db.commit()
        return await cartography_repo.get_project_full(db, project.id)  # type: ignore[return-value]

    async def update_scope(
        self,
        db: AsyncSession,
        project: CartographyProject,
        *,
        title: str,
        kind: str,
        target: str,
        dimension: str,
        theory_version: str,
        aspects_text: str,
        theory_notes: str,
        bump_version: bool = False,
        actor_name: str = "",
    ) -> CartographyProject:
        """Atualiza o escopo e gera snapshot automático se aspectos mudarem com evidências."""
        aspects = [line.strip() for line in aspects_text.splitlines() if line.strip()]
        if not aspects:
            raise DomainError("Informe ao menos um aspecto para a dimensão de análise.")

        aspects_changed = aspects != (project.aspects or [])
        should_bump = bump_version or (aspects_changed and len(project.evidences) > 0)

        if should_bump:
            reason = (
                "Alteração de aspectos teóricos com evidências existentes"
                if aspects_changed
                else "Nova versão solicitada na revisão do escopo"
            )
            self._create_snapshot(db, project, reason)
            project.version += 1

        project.title = title.strip()[:200] or project.title
        project.kind = kind if kind in PROJECT_KINDS else project.kind
        project.target = target.strip()[:500] or project.target
        project.dimension = dimension.strip()[:200] or project.dimension
        project.theory_version = theory_version.strip()[:200] or project.theory_version
        project.aspects = aspects
        project.theory_notes = theory_notes.strip()

        msg = (
            f"Escopo revisado e cartografia avançada para versão {project.version}."
            if should_bump
            else "Escopo e fundamentação revisados."
        )
        self._record_event(db, project, msg, actor_name)
        await db.commit()
        return await cartography_repo.get_project_full(db, project.id)  # type: ignore[return-value]

    async def delete_project(self, db: AsyncSession, project: CartographyProject) -> None:
        """Exclui o projeto e todas as entidades dependentes via cascata."""
        await db.delete(project)
        await db.commit()

    # ------------------------------------------------------------------
    # Etapa 01 — Documentos teóricos e Pistas observáveis
    # ------------------------------------------------------------------
    async def add_doc(
        self,
        db: AsyncSession,
        project: CartographyProject,
        *,
        title: str,
        details: str,
        actor_name: str = "",
    ) -> TheoreticalDoc:
        clean_title = title.strip()
        if not clean_title:
            raise DomainError("Informe o título da referência teórica.")
        doc = TheoreticalDoc(
            project_id=project.id, title=clean_title[:250], details=details.strip()
        )
        db.add(doc)
        self._record_event(db, project, f"Referência registrada: {clean_title[:80]}.", actor_name)
        await db.commit()
        return doc

    async def update_doc(
        self,
        db: AsyncSession,
        project: CartographyProject,
        doc_id: str,
        *,
        title: str,
        details: str,
        actor_name: str = "",
    ) -> None:
        doc = await cartography_repo.get_doc(db, project.id, doc_id)
        if not doc:
            raise DomainError("Referência não encontrada.")
        doc.title = title.strip()[:250] or doc.title
        doc.details = details.strip()
        self._record_event(db, project, f"Referência atualizada: {doc.title[:80]}.", actor_name)
        await db.commit()

    async def delete_doc(
        self, db: AsyncSession, project: CartographyProject, doc_id: str, actor_name: str = ""
    ) -> None:
        doc = await cartography_repo.get_doc(db, project.id, doc_id)
        if not doc:
            raise DomainError("Referência não encontrada.")
        await db.delete(doc)
        self._record_event(db, project, "Referência teórica removida.", actor_name)
        await db.commit()

    async def add_cue(
        self,
        db: AsyncSession,
        project: CartographyProject,
        *,
        aspect: str,
        title: str,
        basis: str,
        actor_name: str = "",
    ) -> TheoreticalCue:
        clean_title = title.strip()
        if not clean_title:
            raise DomainError("Informe o nome da pista observável.")
        cue = TheoreticalCue(
            project_id=project.id,
            aspect=aspect.strip()[:200] or (project.aspects[0] if project.aspects else DEFAULT_ASPECTS[0]),
            title=clean_title[:250],
            basis=basis.strip(),
        )
        db.add(cue)
        self._record_event(db, project, f"Pista teórica registrada: {clean_title[:80]}.", actor_name)
        await db.commit()
        return cue

    async def update_cue(
        self,
        db: AsyncSession,
        project: CartographyProject,
        cue_id: str,
        *,
        aspect: str,
        title: str,
        basis: str,
        actor_name: str = "",
    ) -> None:
        cue = await cartography_repo.get_cue(db, project.id, cue_id)
        if not cue:
            raise DomainError("Pista teórica não encontrada.")
        cue.aspect = aspect.strip()[:200] or cue.aspect
        cue.title = title.strip()[:250] or cue.title
        cue.basis = basis.strip()
        self._record_event(db, project, f"Pista teórica atualizada: {cue.title[:80]}.", actor_name)
        await db.commit()

    async def delete_cue(
        self, db: AsyncSession, project: CartographyProject, cue_id: str, actor_name: str = ""
    ) -> None:
        """Regra metodológica v1: bloqueia exclusão se houver evidências ligadas à pista."""
        cue = await cartography_repo.get_cue(db, project.id, cue_id)
        if not cue:
            raise DomainError("Pista teórica não encontrada.")
        ev_count = await cartography_repo.count_evidences_for_cue(db, cue.id)
        if ev_count > 0:
            raise DomainError(
                f"Esta pista possui {ev_count} evidência(s) vinculada(s). "
                "Remova ou reclassifique as evidências antes de excluí-la."
            )
        await db.delete(cue)
        self._record_event(db, project, f"Pista teórica removida: {cue.title[:80]}.", actor_name)
        await db.commit()

    # ------------------------------------------------------------------
    # Etapa 02 — Evidências (Cartografia inicial)
    # ------------------------------------------------------------------
    async def add_evidence(
        self,
        db: AsyncSession,
        project: CartographyProject,
        *,
        cue_id: str,
        classification: str,
        observation: str,
        quote: str,
        location: str,
        justification: str,
        actor_name: str = "",
    ) -> Evidence:
        cue = await cartography_repo.get_cue(db, project.id, cue_id)
        if not cue:
            raise DomainError("Selecione uma pista teórica válida antes de registrar a evidência.")
        if not observation.strip():
            raise DomainError("Descreva o que foi observado no site ou objeto.")

        safe_cls = classification if classification in EVIDENCE_CLASSIFICATIONS else "Explícita"
        ev = Evidence(
            project_id=project.id,
            cue_id=cue.id,
            aspect=cue.aspect,
            classification=safe_cls,
            observation=observation.strip(),
            quote=quote.strip(),
            location=location.strip()[:300],
            justification=justification.strip(),
        )
        db.add(ev)
        self._record_event(
            db, project, f"Evidência ({safe_cls}) registrada para '{cue.title[:60]}'.", actor_name
        )
        await db.commit()
        return ev

    async def update_evidence(
        self,
        db: AsyncSession,
        project: CartographyProject,
        evidence_id: str,
        *,
        cue_id: str,
        classification: str,
        observation: str,
        quote: str,
        location: str,
        justification: str,
        actor_name: str = "",
    ) -> None:
        ev = await cartography_repo.get_evidence(db, project.id, evidence_id)
        if not ev:
            raise DomainError("Evidência não encontrada.")
        cue = await cartography_repo.get_cue(db, project.id, cue_id)
        if not cue:
            raise DomainError("Pista teórica selecionada não existe neste projeto.")

        ev.cue_id = cue.id
        ev.aspect = cue.aspect
        ev.classification = (
            classification if classification in EVIDENCE_CLASSIFICATIONS else ev.classification
        )
        ev.observation = observation.strip() or ev.observation
        ev.quote = quote.strip()
        ev.location = location.strip()[:300]
        ev.justification = justification.strip()
        self._record_event(db, project, "Evidência empírica atualizada.", actor_name)
        await db.commit()

    async def delete_evidence(
        self, db: AsyncSession, project: CartographyProject, evidence_id: str, actor_name: str = ""
    ) -> None:
        ev = await cartography_repo.get_evidence(db, project.id, evidence_id)
        if not ev:
            raise DomainError("Evidência não encontrada.")
        await db.delete(ev)
        self._record_event(db, project, "Evidência removida da cartografia.", actor_name)
        await db.commit()

    # ------------------------------------------------------------------
    # Etapa 03 — Problematizações e Nova Leitura (com Snapshot)
    # ------------------------------------------------------------------
    async def add_problem(
        self,
        db: AsyncSession,
        project: CartographyProject,
        *,
        text: str,
        linked_evidence_id: str = "",
        actor_name: str = "",
    ) -> Problem:
        clean_text = text.strip()
        if not clean_text:
            raise DomainError("Escreva a questão ou problematização.")

        valid_ev_id: str | None = None
        if linked_evidence_id:
            ev = await cartography_repo.get_evidence(db, project.id, linked_evidence_id)
            if ev:
                valid_ev_id = ev.id

        problem = Problem(
            project_id=project.id,
            linked_evidence_id=valid_ev_id,
            text=clean_text,
            response="",
            status="Em aberto",
            version=project.version,
        )
        db.add(problem)
        self._record_event(db, project, "Nova problematização registrada.", actor_name)
        await db.commit()
        return problem

    async def reply_problem(
        self,
        db: AsyncSession,
        project: CartographyProject,
        problem_id: str,
        *,
        response: str,
        new_version: bool = True,
        actor_name: str = "",
    ) -> None:
        """Registra uma nova leitura e, opcionalmente, salva snapshot e avança a versão."""
        problem = await cartography_repo.get_problem(db, project.id, problem_id)
        if not problem:
            raise DomainError("Problematização não encontrada.")
        if not response.strip():
            raise DomainError("Descreva o que mudou na nova leitura.")

        if new_version:
            self._create_snapshot(
                db,
                project,
                f"Nova leitura após problematização: {problem.text[:90]}",
            )
            project.version += 1

        problem.response = response.strip()
        problem.status = "Registrada"
        msg = (
            f"Nova leitura registrada (cartografia avançou para versão {project.version})."
            if new_version
            else "Registro da nova leitura atualizado."
        )
        self._record_event(db, project, msg, actor_name)
        await db.commit()

    async def delete_problem(
        self, db: AsyncSession, project: CartographyProject, problem_id: str, actor_name: str = ""
    ) -> None:
        problem = await cartography_repo.get_problem(db, project.id, problem_id)
        if not problem:
            raise DomainError("Problematização não encontrada.")
        await db.delete(problem)
        self._record_event(db, project, "Problematização removida.", actor_name)
        await db.commit()

    # ------------------------------------------------------------------
    # Etapa 04 — Pistas-vivas
    # ------------------------------------------------------------------
    async def add_live_clue(
        self,
        db: AsyncSession,
        project: CartographyProject,
        *,
        title: str,
        problem_id: str,
        description: str,
        rationale: str,
        actor_name: str = "",
    ) -> LiveClue:
        if not title.strip() or not description.strip():
            raise DomainError("Informe o nome e a descrição da pista-viva.")
        problem = await cartography_repo.get_problem(db, project.id, problem_id)
        if not problem:
            raise DomainError("Vincule a pista-viva a uma problematização existente.")

        live = LiveClue(
            project_id=project.id,
            problem_id=problem.id,
            title=title.strip()[:250],
            description=description.strip(),
            rationale=rationale.strip(),
            version=project.version,
        )
        db.add(live)
        self._record_event(db, project, f"Pista-viva registrada: {live.title[:80]}.", actor_name)
        await db.commit()
        return live

    async def delete_live_clue(
        self, db: AsyncSession, project: CartographyProject, live_id: str, actor_name: str = ""
    ) -> None:
        live = await cartography_repo.get_live_clue(db, project.id, live_id)
        if not live:
            raise DomainError("Pista-viva não encontrada.")
        await db.delete(live)
        self._record_event(db, project, "Pista-viva removida.", actor_name)
        await db.commit()

    # ------------------------------------------------------------------
    # Etapa 05 — Participantes previstos
    # ------------------------------------------------------------------
    async def add_collaborator(
        self,
        db: AsyncSession,
        project: CartographyProject,
        *,
        name: str,
        role: str,
        actor_name: str = "",
    ) -> Collaborator:
        clean_name = name.strip()
        if not clean_name:
            raise DomainError("Informe o nome do participante.")
        safe_role = role if role in COLLABORATOR_ROLES else "Leitura"
        collab = Collaborator(project_id=project.id, name=clean_name[:150], role=safe_role)
        db.add(collab)
        self._record_event(
            db, project, f"Participante anotado: {clean_name} ({safe_role}).", actor_name
        )
        await db.commit()
        return collab

    async def delete_collaborator(
        self, db: AsyncSession, project: CartographyProject, collab_id: str, actor_name: str = ""
    ) -> None:
        collab = await cartography_repo.get_collaborator(db, project.id, collab_id)
        if not collab:
            raise DomainError("Participante não encontrado.")
        await db.delete(collab)
        self._record_event(db, project, "Participante removido da lista.", actor_name)
        await db.commit()

    # ------------------------------------------------------------------
    # Comparação em rede (excluindo demonstrações fictícias)
    # ------------------------------------------------------------------
    async def build_comparison(self, db: AsyncSession) -> dict:
        """Constrói quadro quantitativo e matriz cruzada de presença/ausência de pistas."""
        all_projects = await cartography_repo.list_projects(db)
        own_projects = [p for p in all_projects if not p.is_demo]

        # Normaliza (aspecto, título) para cruzar pistas equivalentes entre cartografias
        matrix_map: dict[tuple[str, str], dict] = {}
        for proj in own_projects:
            ev_by_cue: dict[str, list[Evidence]] = {}
            for ev in proj.evidences:
                if ev.cue_id:
                    ev_by_cue.setdefault(ev.cue_id, []).append(ev)

            for cue in proj.cues:
                key = (cue.aspect.strip().lower(), cue.title.strip().lower())
                row = matrix_map.setdefault(
                    key, {"aspect": cue.aspect, "title": cue.title, "cells": {}}
                )
                evs = ev_by_cue.get(cue.id, [])
                row["cells"][proj.id] = {
                    "total": len(evs),
                    "explicit": sum(1 for e in evs if e.classification == "Explícita"),
                    "inferred": sum(1 for e in evs if e.classification == "Inferida"),
                }

        matrix_rows = sorted(
            matrix_map.values(),
            key=lambda r: (r["aspect"].lower(), r["title"].lower()),
        )
        return {"projects": own_projects, "matrix_rows": matrix_rows}

    # ------------------------------------------------------------------
    # Exportação e Importação (100% compatível com o monolito v1!)
    # ------------------------------------------------------------------
    def export_json_payload(self, project: CartographyProject) -> dict:
        """Gera dicionário no formato exato `cartografia-reconectiva-local-v1`."""
        return {
            "format": "cartografia-reconectiva-local-v1",
            "exportedAt": _utcnow().isoformat(),
            "id": project.id,
            "title": project.title,
            "kind": project.kind,
            "target": project.target,
            "dimension": project.dimension,
            "aspects": list(project.aspects or []),
            "theoryVersion": project.theory_version,
            "theoryNotes": project.theory_notes,
            "version": project.version,
            "demo": project.is_demo,
            "createdAt": project.created_at.isoformat() if project.created_at else _utcnow().isoformat(),
            "updatedAt": project.updated_at.isoformat() if project.updated_at else _utcnow().isoformat(),
            "docs": [
                {"id": d.id, "title": d.title, "details": d.details} for d in project.docs
            ],
            "cues": [
                {"id": c.id, "aspect": c.aspect, "title": c.title, "basis": c.basis}
                for c in project.cues
            ],
            "evidences": [
                {
                    "id": e.id,
                    "cueId": e.cue_id or "",
                    "aspect": e.aspect,
                    "classification": e.classification,
                    "observation": e.observation,
                    "quote": e.quote,
                    "location": e.location,
                    "justification": e.justification,
                    "date": e.created_at.isoformat() if e.created_at else _utcnow().isoformat(),
                }
                for e in project.evidences
            ],
            "problems": [
                {
                    "id": q.id,
                    "text": q.text,
                    "linkedEvidence": q.linked_evidence_id or "",
                    "response": q.response,
                    "status": q.status,
                    "version": q.version,
                    "date": q.created_at.isoformat() if q.created_at else _utcnow().isoformat(),
                }
                for q in project.problems
            ],
            "liveClues": [
                {
                    "id": lc.id,
                    "problemId": lc.problem_id or "",
                    "title": lc.title,
                    "description": lc.description,
                    "rationale": lc.rationale,
                    "version": lc.version,
                    "date": lc.created_at.isoformat() if lc.created_at else _utcnow().isoformat(),
                }
                for lc in project.live_clues
            ],
            "collaborators": [
                {"id": col.id, "name": col.name, "role": col.role}
                for col in project.collaborators
            ],
            "history": [
                {
                    "id": h.id,
                    "date": h.created_at.isoformat() if h.created_at else _utcnow().isoformat(),
                    "event": h.event,
                    "actor": h.actor_name,
                }
                for h in project.history
            ],
        }

    def export_markdown_report(self, project: CartographyProject) -> str:
        """Gera resumo em Markdown (`.md`) fiel à estrutura do protótipo v1."""
        cues_by_id = {c.id: c for c in project.cues}
        used_cue_ids = {e.cue_id for e in project.evidences if e.cue_id}
        missing_cues = [c for c in project.cues if c.id not in used_cue_ids]

        lines = [
            f"# {project.title}",
            "",
            (
                "> Exportação da Cartografia Reconectiva (MVC + SQLite WAL). "
                + ("PROJETO FICTÍCIO DE DEMONSTRAÇÃO." if project.is_demo else "")
            ).strip(),
            "",
            f"- **Objeto / Alvo**: {project.target or 'Não informado'}",
            f"- **Tipo**: {project.kind}",
            f"- **Dimensão**: {project.dimension}",
            f"- **Versão do referencial**: {project.theory_version}",
            f"- **Versão da cartografia**: v{project.version}",
            "",
            "## Aspectos da dimensão",
            *([f"- {asp}" for asp in (project.aspects or [])] or ["Nenhum aspecto registrado."]),
            "",
            "## Documentos teóricos",
            *(
                [f"- **{d.title}** — {d.details or 'Sem observações'}" for d in project.docs]
                or ["Nenhum documento registrado."]
            ),
            "",
            "## Pistas teóricas observáveis",
            *(
                [f"- **{c.title}** ({c.aspect}): {c.basis}" for c in project.cues]
                or ["Nenhuma pista cadastrada."]
            ),
            "",
            "## Evidências registradas",
        ]

        if project.evidences:
            for ev in project.evidences:
                cue_title = cues_by_id[ev.cue_id].title if ev.cue_id in cues_by_id else "Sem vínculo"
                lines.extend(
                    [
                        f"### {cue_title} — {ev.classification}",
                        f"- **Observação**: {ev.observation}",
                        f"- **Trecho textual**: {ev.quote or 'Não informado'}",
                        f"- **Localização**: {ev.location or 'Não informada'}",
                        f"- **Justificativa**: {ev.justification or 'Não informada'}",
                        "",
                    ]
                )
        else:
            lines.extend(["Nenhuma evidência cadastrada.", ""])

        lines.extend(
            [
                "## Pistas sem evidência",
                *(
                    [
                        f"- **{c.title}**: Não foi identificada evidência suficiente para afirmar a presença desta pista."
                        for c in missing_cues
                    ]
                    or ["Todas as pistas registradas possuem ao menos uma evidência."]
                ),
                "",
                "## Problematizações",
                *(
                    [
                        f"- **{q.text}** (v{q.version} · {q.status})\n  - Nova leitura: {q.response or 'Em aberto'}"
                        for q in project.problems
                    ]
                    or ["Nenhuma problematização registrada."]
                ),
                "",
                "## Pistas-vivas",
                *(
                    [
                        f"- **{lc.title}** (v{lc.version}): {lc.description}\n  - Como emergiu: {lc.rationale}"
                        for lc in project.live_clues
                    ]
                    or ["Nenhuma pista-viva registrada."]
                ),
                "",
                "## Nota metodológica",
                (
                    "Pistas e conceitos devem ser fundamentados nos documentos antes da leitura do site. "
                    "Evidências explícitas e inferências devem permanecer distintas. Em comparações, "
                    "mantenha os mesmos critérios e registre alterações de versão."
                ),
                "",
            ]
        )
        return "\n".join(lines)

    async def import_json_payload(
        self, db: AsyncSession, raw: dict, actor_name: str = ""
    ) -> CartographyProject:
        """Importa um arquivo JSON exportado pelo protótipo v1 (ou por este sistema MVC).

        Todos os IDs internos são remapeados para novos UUIDs para evitar colisões quando
        um mesmo arquivo é importado mais de uma vez.
        """
        if (
            not isinstance(raw, dict)
            or not isinstance(raw.get("title"), str)
            or not isinstance(raw.get("aspects"), list)
            or not isinstance(raw.get("cues"), list)
            or not isinstance(raw.get("evidences"), list)
            or not isinstance(raw.get("problems"), list)
            or not isinstance(raw.get("liveClues"), list)
        ):
            raise DomainError("JSON inválido ou incompatível com o formato da Cartografia Reconectiva.")

        aspects = [str(a).strip() for a in raw["aspects"] if str(a).strip()] or list(DEFAULT_ASPECTS)
        project = CartographyProject(
            title=f"{raw['title'].strip()[:175]} · importada",
            kind=raw.get("kind") if raw.get("kind") in PROJECT_KINDS else "Site",
            target=str(raw.get("target") or "")[:500],
            dimension=str(raw.get("dimension") or DEFAULT_DIMENSION)[:200],
            aspects=aspects,
            theory_version=str(raw.get("theoryVersion") or DEFAULT_THEORY_VERSION)[:200],
            theory_notes=str(raw.get("theoryNotes") or ""),
            version=max(1, int(raw.get("version") or 1)),
            is_demo=bool(raw.get("demo", False)),
        )
        db.add(project)
        await db.flush()

        # Documentos teóricos
        for item in raw.get("docs") or []:
            if isinstance(item, dict) and str(item.get("title") or "").strip():
                db.add(
                    TheoreticalDoc(
                        project_id=project.id,
                        title=str(item["title"]).strip()[:250],
                        details=str(item.get("details") or ""),
                    )
                )

        # Pistas (preservando mapa old_id -> new_id para religar evidências)
        cue_id_map: dict[str, str] = {}
        for item in raw.get("cues") or []:
            if isinstance(item, dict) and str(item.get("title") or "").strip():
                cue = TheoreticalCue(
                    project_id=project.id,
                    aspect=str(item.get("aspect") or aspects[0])[:200],
                    title=str(item["title"]).strip()[:250],
                    basis=str(item.get("basis") or ""),
                )
                db.add(cue)
                await db.flush()
                if item.get("id"):
                    cue_id_map[str(item["id"])] = cue.id

        # Evidências (mapa old_id -> new_id para religar problematizações)
        ev_id_map: dict[str, str] = {}
        for item in raw.get("evidences") or []:
            if isinstance(item, dict) and str(item.get("observation") or "").strip():
                mapped_cue = cue_id_map.get(str(item.get("cueId") or ""))
                cls_val = str(item.get("classification") or "Explícita")
                ev = Evidence(
                    project_id=project.id,
                    cue_id=mapped_cue,
                    aspect=str(item.get("aspect") or aspects[0])[:200],
                    classification=cls_val if cls_val in EVIDENCE_CLASSIFICATIONS else "Explícita",
                    observation=str(item["observation"]).strip(),
                    quote=str(item.get("quote") or ""),
                    location=str(item.get("location") or "")[:300],
                    justification=str(item.get("justification") or ""),
                )
                db.add(ev)
                await db.flush()
                if item.get("id"):
                    ev_id_map[str(item["id"])] = ev.id

        # Problematizações (mapa old_id -> new_id para religar pistas-vivas)
        prob_id_map: dict[str, str] = {}
        for item in raw.get("problems") or []:
            if isinstance(item, dict) and str(item.get("text") or "").strip():
                response_txt = str(item.get("response") or "")
                prob = Problem(
                    project_id=project.id,
                    linked_evidence_id=ev_id_map.get(str(item.get("linkedEvidence") or "")),
                    text=str(item["text"]).strip(),
                    response=response_txt,
                    status="Registrada" if response_txt else str(item.get("status") or "Em aberto"),
                    version=max(1, int(item.get("version") or project.version)),
                )
                db.add(prob)
                await db.flush()
                if item.get("id"):
                    prob_id_map[str(item["id"])] = prob.id

        # Pistas-vivas
        for item in raw.get("liveClues") or []:
            if isinstance(item, dict) and str(item.get("title") or "").strip():
                db.add(
                    LiveClue(
                        project_id=project.id,
                        problem_id=prob_id_map.get(str(item.get("problemId") or "")),
                        title=str(item["title"]).strip()[:250],
                        description=str(item.get("description") or ""),
                        rationale=str(item.get("rationale") or ""),
                        version=max(1, int(item.get("version") or project.version)),
                    )
                )

        # Colaboradores previstos
        for item in raw.get("collaborators") or []:
            if isinstance(item, dict) and str(item.get("name") or "").strip():
                role_val = str(item.get("role") or "Leitura")
                db.add(
                    Collaborator(
                        project_id=project.id,
                        name=str(item["name"]).strip()[:150],
                        role=role_val if role_val in COLLABORATOR_ROLES else "Leitura",
                    )
                )

        self._record_event(
            db, project, "Cartografia importada a partir de arquivo JSON.", actor_name
        )
        await db.commit()
        return await cartography_repo.get_project_full(db, project.id)  # type: ignore[return-value]


cartography_service = CartographyService()
