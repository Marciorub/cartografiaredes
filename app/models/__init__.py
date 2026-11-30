"""Camada Model (MVC) — Entidades relacionais persistidas via SQLAlchemy 2.0."""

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

__all__ = [
    "CartographyProject",
    "Collaborator",
    "Evidence",
    "HistoryEvent",
    "LiveClue",
    "Problem",
    "ProjectSnapshot",
    "TheoreticalCue",
    "TheoreticalDoc",
]
