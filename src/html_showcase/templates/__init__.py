"""Templates package: modularized 8 consulting & tech-keynote HTML templates."""

from .documents import (
    render_client_proposal,
    render_comparison_matrix,
    render_diagnostic_report,
    render_executive_brief,
    render_freeform,
    render_kpi_dashboard,
    render_roadmap_blueprint,
)
from .schemas import TEMPLATE_REGISTRY
from .slide_deck import render_slide_deck

__all__ = [
    "TEMPLATE_REGISTRY",
    "render_client_proposal",
    "render_comparison_matrix",
    "render_diagnostic_report",
    "render_executive_brief",
    "render_freeform",
    "render_kpi_dashboard",
    "render_roadmap_blueprint",
    "render_slide_deck",
]
