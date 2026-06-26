import logging
from pathlib import Path
from jinja2 import Environment, FileSystemLoader

from src import config
from src.models import DatabaseProfile

logger = logging.getLogger(__name__)


def generate_html_dashboard(profile: DatabaseProfile, run_dir: Path | None = None) -> str:
    """
    Generates a premium HTML dashboard using Jinja2 and writes it into the
    run-specific output directory.
    """
    logger.info("Generating Premium HTML Dashboard…")
    env = Environment(loader=FileSystemLoader(config.BASE_DIR / "templates"))
    template = env.get_template("dashboard.html")

    html_content = template.render(
        profile=profile,
        er_diagram=profile.reverse_engineer.er_diagram_mermaid,
        insights=profile.insights,
        health=profile.health,
        collections=profile.collections,
    )

    target_dir = run_dir or config.OUTPUT_BASE_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    output_path = target_dir / "dashboard.html"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_content)

    logger.info(f"Dashboard saved to {output_path}")
    return str(output_path)
