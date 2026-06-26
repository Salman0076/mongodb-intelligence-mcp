import json
import shutil
import logging
from pathlib import Path

from src import config
from src.models import DatabaseProfile

logger = logging.getLogger(__name__)


def generate_markdown_bundle(profile: DatabaseProfile, run_dir: Path) -> None:
    """Generates the Markdown documentation files inside run_dir/docs/."""
    docs_dir = run_dir / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)

    # ── architecture.md ─────────────────────────────────────────────────
    (docs_dir / "architecture.md").write_text(
        f"""# Architecture: {profile.name}

## Application Type
{profile.reverse_engineer.application_type.value}
(Confidence: {profile.reverse_engineer.application_type.confidence.score * 100:.0f}%)

## Summary
{profile.reverse_engineer.architecture_explanation}

## Entity Relationship Diagram
```mermaid
{profile.reverse_engineer.er_diagram_mermaid}
```
""",
        encoding="utf-8",
    )

    # ── onboarding.md ───────────────────────────────────────────────────
    onboarding = f"# Developer Onboarding: {profile.name}\n\n{profile.reverse_engineer.onboarding_summary}\n\n## Key Business Entities\n"
    for entity in profile.reverse_engineer.business_entities:
        onboarding += f"- **{entity['entity']}** (Collection: `{entity['collection']}`)\n"
    (docs_dir / "onboarding.md").write_text(onboarding, encoding="utf-8")

    # ── business_summary.md ─────────────────────────────────────────────
    summary = f"# Business Summary: {profile.name}\n\n"
    summary += f"- **Application Type**: {profile.reverse_engineer.application_type.value}\n"
    summary += f"- **Health Score**: {profile.health.score}/100 ({profile.health.grade})\n"
    summary += f"- **Collections**: {len(profile.collections)}\n"
    summary += f"- **Relationships**: {len(profile.relationships)}\n"
    (docs_dir / "business_summary.md").write_text(summary, encoding="utf-8")

    # ── qa_checklist.md ─────────────────────────────────────────────────
    qa = "# QA Checklist\n\n"
    for insight in profile.insights:
        qa += f"## {insight.title}\n"
        qa += f"**Severity**: {insight.severity} | **Confidence**: {insight.confidence * 100:.0f}%\n\n"
        qa += f"{insight.explanation}\n\n"
        qa += f"**Recommendation**: {insight.recommendation}\n\n---\n\n"
    (docs_dir / "qa_checklist.md").write_text(qa, encoding="utf-8")

    # ── dba_recommendations.md ──────────────────────────────────────────
    dba = "# DBA Recommendations\n\n"
    for rec in profile.health.recommendations:
        dba += f"- {rec}\n"
    (docs_dir / "dba_recommendations.md").write_text(dba, encoding="utf-8")

    logger.info(f"Markdown docs bundle written to {docs_dir}")


def export_demo_package(profile: DatabaseProfile, run_dir: Path | None = None) -> str:
    """
    Exports a complete, presentation-ready package into the run directory.
    Structure:
        run_dir/
            dashboard.html          (generated separately)
            executive_report.pdf    (generated separately)
            docs/
                architecture.md
                onboarding.md
                business_summary.md
                qa_checklist.md
                dba_recommendations.md
            charts/
                er_diagram.mmd
                er_diagram.svg
                er_diagram.png
            insights.json
            knowledge_graph.json
    """
    target = run_dir or config.create_run_dir()
    target.mkdir(parents=True, exist_ok=True)

    # Markdown documentation bundle
    generate_markdown_bundle(profile, target)

    # JSON exports
    (target / "insights.json").write_text(
        json.dumps([i.model_dump() for i in profile.insights], indent=2, default=str),
        encoding="utf-8",
    )
    (target / "knowledge_graph.json").write_text(
        json.dumps(
            {"nodes": len(profile.collections), "edges": len(profile.relationships)},
            indent=2,
        ),
        encoding="utf-8",
    )

    # Copy chart artifacts that were already written by export_diagrams()
    charts_src = target / "charts"
    if not charts_src.exists():
        # Charts may have been written to a different run; copy from the latest default
        fallback = config.OUTPUT_BASE_DIR / "charts"
        if fallback.exists():
            shutil.copytree(fallback, charts_src, dirs_exist_ok=True)

    logger.info(f"Demo package exported to {target}")
    return str(target)
