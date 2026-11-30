"""Esquema inicial MVC da Cartografia Reconectiva (Marco 2 · fiel ao protótipo v1).

Revision ID: 0001_initial_v1_mvc
Revises:
Create Date: 2026-11-30
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0001_initial_v1_mvc"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Cria de forma idempotente as 9 tabelas relacionais da cartografia base."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing = set(inspector.get_table_names())

    if "projects" not in existing:
        op.create_table(
            "projects",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("title", sa.String(length=200), nullable=False),
            sa.Column("kind", sa.String(length=40), nullable=False, server_default="Site"),
            sa.Column("target", sa.String(length=500), nullable=False, server_default=""),
            sa.Column(
                "dimension",
                sa.String(length=200),
                nullable=False,
                server_default="Fundamentos e Contextos",
            ),
            sa.Column("aspects", sa.JSON(), nullable=False),
            sa.Column(
                "theory_version",
                sa.String(length=200),
                nullable=False,
                server_default="Versão de trabalho · não validada",
            ),
            sa.Column("theory_notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        )
        op.create_index("ix_projects_title", "projects", ["title"])

    if "theoretical_docs" not in existing:
        op.create_table(
            "theoretical_docs",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("title", sa.String(length=250), nullable=False),
            sa.Column("details", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        )
        op.create_index("ix_theoretical_docs_project_id", "theoretical_docs", ["project_id"])

    if "theoretical_cues" not in existing:
        op.create_table(
            "theoretical_cues",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("aspect", sa.String(length=200), nullable=False),
            sa.Column("title", sa.String(length=250), nullable=False),
            sa.Column("basis", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        )
        op.create_index("ix_theoretical_cues_project_id", "theoretical_cues", ["project_id"])

    if "evidences" not in existing:
        op.create_table(
            "evidences",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "cue_id",
                sa.String(length=36),
                sa.ForeignKey("theoretical_cues.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("aspect", sa.String(length=200), nullable=False, server_default=""),
            sa.Column(
                "classification",
                sa.String(length=40),
                nullable=False,
                server_default="Explícita",
            ),
            sa.Column("observation", sa.Text(), nullable=False),
            sa.Column("quote", sa.Text(), nullable=False, server_default=""),
            sa.Column("location", sa.String(length=300), nullable=False, server_default=""),
            sa.Column("justification", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        )
        op.create_index("ix_evidences_project_id", "evidences", ["project_id"])
        op.create_index("ix_evidences_cue_id", "evidences", ["cue_id"])

    if "problems" not in existing:
        op.create_table(
            "problems",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "linked_evidence_id",
                sa.String(length=36),
                sa.ForeignKey("evidences.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("text", sa.Text(), nullable=False),
            sa.Column("response", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=40), nullable=False, server_default="Em aberto"),
            sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        )
        op.create_index("ix_problems_project_id", "problems", ["project_id"])

    if "live_clues" not in existing:
        op.create_table(
            "live_clues",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "problem_id",
                sa.String(length=36),
                sa.ForeignKey("problems.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("title", sa.String(length=250), nullable=False),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("rationale", sa.Text(), nullable=False, server_default=""),
            sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        )
        op.create_index("ix_live_clues_project_id", "live_clues", ["project_id"])

    if "project_snapshots" not in existing:
        op.create_table(
            "project_snapshots",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("version", sa.Integer(), nullable=False),
            sa.Column("summary", sa.String(length=300), nullable=False),
            sa.Column("payload", sa.JSON(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        )
        op.create_index("ix_project_snapshots_project_id", "project_snapshots", ["project_id"])

    if "history_events" not in existing:
        op.create_table(
            "history_events",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("event", sa.String(length=400), nullable=False),
            sa.Column("actor_name", sa.String(length=120), nullable=False, server_default=""),
            sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        )
        op.create_index("ix_history_events_project_id", "history_events", ["project_id"])

    if "collaborators" not in existing:
        op.create_table(
            "collaborators",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("name", sa.String(length=150), nullable=False),
            sa.Column("role", sa.String(length=40), nullable=False, server_default="Leitura"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        )
        op.create_index("ix_collaborators_project_id", "collaborators", ["project_id"])


def downgrade() -> None:
    """Reverte as tabelas iniciais na ordem inversa das dependências."""
    for table in (
        "collaborators",
        "history_events",
        "project_snapshots",
        "live_clues",
        "problems",
        "evidences",
        "theoretical_cues",
        "theoretical_docs",
        "projects",
    ):
        op.drop_table(table)
