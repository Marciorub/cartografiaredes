"""Modelos ORM da Cartografia Reconectiva (camada Model do MVC).

Este módulo traduz diretamente as estruturas de dados que antes ficavam em um único
objeto JSON dentro do `localStorage` do protótipo original para tabelas relacionais
normalizadas com integridade referencial:

- `CartographyProject`: projeto de investigação (escopo, dimensão, aspectos, versão);
- `TheoreticalDoc`: referências bibliográficas que fundamentam a dimensão;
- `TheoreticalCue`: pistas teóricas observáveis derivadas dos documentos;
- `Evidence`: evidências empíricas (`Explícita` ou `Inferida`) ligadas a uma pista;
- `Problem`: problematizações registradas e suas novas leituras/revisões;
- `LiveClue`: pistas-vivas (descobertas situadas derivadas de problematizações);
- `ProjectSnapshot`: retratos imutáveis das versões anteriores da cartografia;
- `HistoryEvent`: linha do tempo de eventos e alterações do projeto;
- `Collaborator`: participantes previstos para a pesquisa (Leitura, Revisão, Cocriação).

Todos os tipos de coluna foram escolhidos para funcionarem sem alteração tanto no
SQLite (WAL) quanto no PostgreSQL 16.
"""

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _new_id() -> str:
    """Gera um identificador UUID4 textual portável entre SQLite e PostgreSQL."""
    return str(uuid4())


def _utcnow() -> datetime:
    """Retorna o timestamp atual em UTC (timezone-aware)."""
    return datetime.now(UTC)


class CartographyProject(Base):
    """Entidade raiz de uma investigação cartográfica."""

    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(40), nullable=False, default="Site")
    target: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    dimension: Mapped[str] = mapped_column(
        String(200), nullable=False, default="Fundamentos e Contextos"
    )
    # Lista JSON de aspectos teóricos (ex.: ["Realidade hiperconectada", ...])
    aspects: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    theory_version: Mapped[str] = mapped_column(
        String(200), nullable=False, default="Versão de trabalho · não validada"
    )
    theory_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    # Projetos de demonstração ficam sinalizados e nunca entram na matriz comparativa
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    # Relacionamentos 1:N com exclusão em cascata quando o projeto é removido
    docs: Mapped[list["TheoreticalDoc"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="TheoreticalDoc.created_at",
    )
    cues: Mapped[list["TheoreticalCue"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="TheoreticalCue.created_at",
    )
    evidences: Mapped[list["Evidence"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="Evidence.created_at.desc()",
    )
    problems: Mapped[list["Problem"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="Problem.created_at.desc()",
    )
    live_clues: Mapped[list["LiveClue"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="LiveClue.created_at.desc()",
    )
    snapshots: Mapped[list["ProjectSnapshot"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="ProjectSnapshot.version.desc()",
    )
    history: Mapped[list["HistoryEvent"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="HistoryEvent.created_at.desc()",
    )
    collaborators: Mapped[list["Collaborator"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="Collaborator.created_at",
    )


class TheoreticalDoc(Base):
    """Referência bibliográfica ou material teórico cadastrado na Etapa 01."""

    __tablename__ = "theoretical_docs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(250), nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    project: Mapped["CartographyProject"] = relationship(back_populates="docs")


class TheoreticalCue(Base):
    """Pista teórica observável derivada dos documentos antes da análise do campo/site."""

    __tablename__ = "theoretical_cues"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    aspect: Mapped[str] = mapped_column(String(200), nullable=False)
    title: Mapped[str] = mapped_column(String(250), nullable=False)
    basis: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    project: Mapped["CartographyProject"] = relationship(back_populates="cues")
    evidences: Mapped[list["Evidence"]] = relationship(back_populates="cue")


class Evidence(Base):
    """Evidência empírica identificada no objeto/site na Etapa 02 (Cartografia inicial)."""

    __tablename__ = "evidences"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    cue_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("theoretical_cues.id", ondelete="SET NULL"), nullable=True, index=True
    )
    aspect: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    classification: Mapped[str] = mapped_column(
        String(40), nullable=False, default="Explícita"
    )  # "Explícita" | "Inferida"
    observation: Mapped[str] = mapped_column(Text, nullable=False)
    quote: Mapped[str] = mapped_column(Text, nullable=False, default="")
    location: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    justification: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    project: Mapped["CartographyProject"] = relationship(back_populates="evidences")
    cue: Mapped["TheoreticalCue | None"] = relationship(back_populates="evidences")


class Problem(Base):
    """Problematização registrada na Etapa 03 e sua respectiva nova leitura."""

    __tablename__ = "problems"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    linked_evidence_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("evidences.id", ondelete="SET NULL"), nullable=True
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    response: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(
        String(40), nullable=False, default="Em aberto"
    )  # "Em aberto" | "Registrada"
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    project: Mapped["CartographyProject"] = relationship(back_populates="problems")


class LiveClue(Base):
    """Pista-viva: descoberta situada que emerge a partir de uma problematização (Etapa 04)."""

    __tablename__ = "live_clues"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    problem_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("problems.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(250), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False, default="")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    project: Mapped["CartographyProject"] = relationship(back_populates="live_clues")


class ProjectSnapshot(Base):
    """Retrato histórico congelado automaticamente quando a cartografia muda de versão."""

    __tablename__ = "project_snapshots"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    summary: Mapped[str] = mapped_column(String(300), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    project: Mapped["CartographyProject"] = relationship(back_populates="snapshots")


class HistoryEvent(Base):
    """Linha do tempo de eventos da cartografia (com registro opcional do autor)."""

    __tablename__ = "history_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event: Mapped[str] = mapped_column(String(400), nullable=False)
    actor_name: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    project: Mapped["CartographyProject"] = relationship(back_populates="history")


class Collaborator(Base):
    """Participante previsto anotado na Etapa 05 (Colaboração e partilha)."""

    __tablename__ = "collaborators"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    role: Mapped[str] = mapped_column(
        String(40), nullable=False, default="Leitura"
    )  # "Leitura" | "Revisão" | "Cocriação"
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    project: Mapped["CartographyProject"] = relationship(back_populates="collaborators")
