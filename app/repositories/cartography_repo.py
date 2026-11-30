"""Repositório de persistência da Cartografia Reconectiva (camada Repository).

Regra de ouro desta camada:
- Contém APENAS consultas e operações CRUD no SQLAlchemy;
- NÃO conhece HTTP, formulários, templates nem regras complexas de negócio (isso pertence
  aos Controllers e Services);
- Usa `selectinload` para carregar relacionamentos de forma assíncrona e explícita,
  evitando erros de lazy-loading fora da sessão async.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.cartography import (
    CartographyProject,
    Collaborator,
    Evidence,
    LiveClue,
    Problem,
    TheoreticalCue,
    TheoreticalDoc,
)


class CartographyRepository:
    """Encapsula todas as leituras e gravações das entidades cartográficas."""

    async def list_projects(self, db: AsyncSession) -> list[CartographyProject]:
        """Lista todos os projetos ordenados da última atualização para a mais antiga."""
        stmt = (
            select(CartographyProject)
            .options(
                selectinload(CartographyProject.cues),
                selectinload(CartographyProject.evidences),
                selectinload(CartographyProject.problems),
                selectinload(CartographyProject.live_clues),
            )
            .order_by(CartographyProject.updated_at.desc())
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def get_project_full(
        self, db: AsyncSession, project_id: str
    ) -> CartographyProject | None:
        """Carrega um projeto completo com todas as suas coleções relacionadas."""
        stmt = (
            select(CartographyProject)
            .where(CartographyProject.id == project_id)
            .options(
                selectinload(CartographyProject.docs),
                selectinload(CartographyProject.cues),
                selectinload(CartographyProject.evidences),
                selectinload(CartographyProject.problems),
                selectinload(CartographyProject.live_clues),
                selectinload(CartographyProject.snapshots),
                selectinload(CartographyProject.history),
                selectinload(CartographyProject.collaborators),
            )
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    async def find_demo_project(self, db: AsyncSession) -> CartographyProject | None:
        """Localiza o projeto de demonstração fictícia caso já tenha sido criado."""
        stmt = (
            select(CartographyProject)
            .where(CartographyProject.is_demo.is_(True))
            .order_by(CartographyProject.created_at.desc())
            .limit(1)
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_doc(
        self, db: AsyncSession, project_id: str, doc_id: str
    ) -> TheoreticalDoc | None:
        stmt = select(TheoreticalDoc).where(
            TheoreticalDoc.id == doc_id, TheoreticalDoc.project_id == project_id
        )
        return (await db.execute(stmt)).scalar_one_or_none()

    async def get_cue(
        self, db: AsyncSession, project_id: str, cue_id: str
    ) -> TheoreticalCue | None:
        stmt = select(TheoreticalCue).where(
            TheoreticalCue.id == cue_id, TheoreticalCue.project_id == project_id
        )
        return (await db.execute(stmt)).scalar_one_or_none()

    async def count_evidences_for_cue(self, db: AsyncSession, cue_id: str) -> int:
        """Conta quantas evidências dependem de uma pista (usado na trava de exclusão)."""
        stmt = select(Evidence.id).where(Evidence.cue_id == cue_id)
        return len((await db.execute(stmt)).scalars().all())

    async def get_evidence(
        self, db: AsyncSession, project_id: str, evidence_id: str
    ) -> Evidence | None:
        stmt = select(Evidence).where(
            Evidence.id == evidence_id, Evidence.project_id == project_id
        )
        return (await db.execute(stmt)).scalar_one_or_none()

    async def get_problem(
        self, db: AsyncSession, project_id: str, problem_id: str
    ) -> Problem | None:
        stmt = select(Problem).where(
            Problem.id == problem_id, Problem.project_id == project_id
        )
        return (await db.execute(stmt)).scalar_one_or_none()

    async def get_live_clue(
        self, db: AsyncSession, project_id: str, live_id: str
    ) -> LiveClue | None:
        stmt = select(LiveClue).where(
            LiveClue.id == live_id, LiveClue.project_id == project_id
        )
        return (await db.execute(stmt)).scalar_one_or_none()

    async def get_collaborator(
        self, db: AsyncSession, project_id: str, collab_id: str
    ) -> Collaborator | None:
        stmt = select(Collaborator).where(
            Collaborator.id == collab_id, Collaborator.project_id == project_id
        )
        return (await db.execute(stmt)).scalar_one_or_none()


cartography_repo = CartographyRepository()
