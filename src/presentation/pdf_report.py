import logging
from pathlib import Path

from src import config
from src.models import DatabaseProfile

logger = logging.getLogger(__name__)


def generate_pdf_report(profile: DatabaseProfile, persona: str = "executive", run_dir: Path | None = None) -> str:
    """
    Generates a PDF executive report using ReportLab and writes it into the
    run-specific output directory.
    """
    logger.info(f"Generating PDF report for persona='{persona}'…")
    target_dir = run_dir or config.OUTPUT_BASE_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    output_path = target_dir / f"executive_report.pdf"

    try:
        from reportlab.pdfgen import canvas

        c = canvas.Canvas(str(output_path))
        c.drawString(100, 800, f"MongoDB Intelligence Report: {profile.name}")
        c.drawString(100, 780, f"Health Score: {profile.health.score}/100 ({profile.health.grade})")
        c.drawString(100, 760, f"Application Type: {profile.reverse_engineer.application_type.value}")
        c.drawString(100, 740, f"Analysis Mode: {profile.analysis_mode}")
        c.drawString(100, 720, f"Collections: {len(profile.collections)}")
        c.drawString(100, 700, f"Relationships: {len(profile.relationships)}")
        c.drawString(100, 680, f"Insights: {len(profile.insights)}")
        c.save()
        logger.info(f"PDF saved to {output_path}")
    except ImportError:
        logger.warning("ReportLab not installed — writing placeholder PDF.")
        with open(output_path, "wb") as f:
            f.write(b"%PDF-1.4 placeholder")

    return str(output_path)
