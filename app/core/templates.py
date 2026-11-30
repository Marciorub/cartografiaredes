"""Motor de templates Jinja2, filtros de formatação e vocabulário base da Cartografia.

Mantém centralizados os termos canônicos herdados diretamente do protótipo original
dos colegas (`original/cartografia_reconectiva_prototipo_corrigido.html`), evitando
duplicação entre Controllers, Services e Views HTML.
"""

from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi.templating import Jinja2Templates

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# Aspectos padrão da dimensão "Fundamentos e Contextos" (idênticos ao protótipo v1)
DEFAULT_DIMENSION = "Fundamentos e Contextos"
DEFAULT_THEORY_VERSION = "Versão de trabalho · não validada"
DEFAULT_ASPECTS = [
    "Realidade hiperconectada",
    "Epistemologia reticular",
    "Superação de binarismos",
]

# Opções padronizadas dos formulários (idênticas ao protótipo v1)
PROJECT_KINDS = ["Site", "Rede", "Conceito", "Outro"]
EVIDENCE_CLASSIFICATIONS = ["Explícita", "Inferida"]
COLLABORATOR_ROLES = ["Leitura", "Revisão", "Cocriação"]

# As 5 etapas da barra de fluxo do protótipo original
WORKFLOW_STEPS = [
    ("foundation", "01", "Fundamentação"),
    ("cartography", "02", "Cartografia inicial"),
    ("problems", "03", "Problematização"),
    ("live", "04", "Pistas-vivas"),
    ("share", "05", "Partilha"),
]


def fmt_date(value: datetime | str | None) -> str:
    """Formata datas no padrão brasileiro `DD/MM/AAAA` para exibição nas telas."""
    if not value:
        return "—"
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return value
    return value.strftime("%d/%m/%Y")


def fmt_datetime(value: datetime | str | None) -> str:
    """Formata data e hora no padrão brasileiro `DD/MM/AAAA HH:MM`."""
    if not value:
        return "—"
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return value
    return value.strftime("%d/%m/%Y %H:%M")


def short_text(value: str | None, limit: int = 85) -> str:
    """Encurta textos longos com reticências sem quebrar tabelas ou seletores."""
    text = str(value or "")
    if len(text) <= limit:
        return text
    return text[: max(1, limit - 1)].rstrip() + "…"


# Registro de filtros e variáveis globais disponíveis em todos os templates Jinja2
templates.env.filters["fmt_date"] = fmt_date
templates.env.filters["fmt_datetime"] = fmt_datetime
templates.env.filters["short_text"] = short_text

templates.env.globals["PROJECT_KINDS"] = PROJECT_KINDS
templates.env.globals["EVIDENCE_CLASSIFICATIONS"] = EVIDENCE_CLASSIFICATIONS
templates.env.globals["COLLABORATOR_ROLES"] = COLLABORATOR_ROLES
templates.env.globals["WORKFLOW_STEPS"] = WORKFLOW_STEPS
templates.env.globals["uid"] = lambda: uuid4().hex[:8]
