"""Contratos de dados Pydantic v2 para a API REST (`/api/v1`) e exportação JSON.

Por que manter Schemas separados dos Models SQLAlchemy?
- Os `Models` (`app/models/`) representam tabelas do banco de dados;
- Os `Schemas` (`app/schemas/`) validam o que entra e padronizam o que sai em JSON
  (documentado automaticamente no Swagger em `/docs`), garantindo também compatibilidade
  com o formato `cartografia-reconectiva-local-v1` do protótipo original.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProjectCreateRequest(BaseModel):
    """Payload de criação de uma nova cartografia via API REST."""

    title: str = Field(..., min_length=2, max_length=200, description="Título da investigação")
    kind: str = Field(default="Site", max_length=40, description="Tipo: Site, Rede, Conceito, Outro")
    target: str = Field(..., min_length=1, max_length=500, description="URL ou objeto investigado")
    actor_name: str = Field(default="", max_length=120, description="Nome opcional do pesquisador")


class DocOut(BaseModel):
    """Representação pública de uma referência teórica."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    details: str
    created_at: datetime


class CueOut(BaseModel):
    """Representação pública de uma pista teórica observável."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    aspect: str
    title: str
    basis: str
    created_at: datetime


class EvidenceOut(BaseModel):
    """Representação pública de uma evidência empírica."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    cue_id: str | None
    aspect: str
    classification: str
    observation: str
    quote: str
    location: str
    justification: str
    created_at: datetime


class ProblemOut(BaseModel):
    """Representação pública de uma problematização e sua leitura revisada."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    linked_evidence_id: str | None
    text: str
    response: str
    status: str
    version: int
    created_at: datetime


class LiveClueOut(BaseModel):
    """Representação pública de uma pista-viva (descoberta situada)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    problem_id: str | None
    title: str
    description: str
    rationale: str
    version: int
    created_at: datetime


class CollaboratorOut(BaseModel):
    """Representação pública de um participante previsto."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    role: str


class ProjectSummaryOut(BaseModel):
    """Resumo enxuto de um projeto na listagem `GET /api/v1/projects`."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    kind: str
    target: str
    dimension: str
    theory_version: str
    version: int
    is_demo: bool
    cues_count: int = 0
    evidences_count: int = 0
    problems_count: int = 0
    live_clues_count: int = 0
    updated_at: datetime


class ProjectDetailOut(BaseModel):
    """Detalhamento completo de uma cartografia em `GET /api/v1/projects/{id}`."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    kind: str
    target: str
    dimension: str
    aspects: list[str]
    theory_version: str
    theory_notes: str
    version: int
    is_demo: bool
    created_at: datetime
    updated_at: datetime
    docs: list[DocOut] = Field(default_factory=list)
    cues: list[CueOut] = Field(default_factory=list)
    evidences: list[EvidenceOut] = Field(default_factory=list)
    problems: list[ProblemOut] = Field(default_factory=list)
    live_clues: list[LiveClueOut] = Field(default_factory=list)
    collaborators: list[CollaboratorOut] = Field(default_factory=list)
