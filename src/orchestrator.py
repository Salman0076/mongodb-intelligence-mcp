import logging
import time
import datetime
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict, Any, Tuple

from src import config
from src.data_access.factory import get_accessor
from src.intelligence.safety import enforce_read_only
from src.intelligence.cache import IntelligenceCache, CacheResult
from src.intelligence.discovery import full_discovery
from src.intelligence.relationships import infer_relationships
from src.intelligence.knowledge_graph import KnowledgeGraph
from src.intelligence.reverse_engineer import execute_reverse_engineer
from src.intelligence.health import calculate_health_score
from src.intelligence.insights import generate_insights
from src.presentation.charts import export_diagrams
from src.models import DatabaseProfile

logger = logging.getLogger(__name__)


class IntelligencePipeline:
    def __init__(self):
        self.accessor = get_accessor()
        self.cache = IntelligenceCache()

    def run(
        self,
        db_name: str,
        analysis_mode: str = config.AnalysisMode.STANDARD,
        force_refresh: bool = False,
    ) -> Tuple[DatabaseProfile, Dict[str, Any]]:
        """
        Executes the full intelligence pipeline.
        Returns (profile, execution_stats).
        """
        start_time = time.time()

        # ── 1. Cache Check ──────────────────────────────────────────────
        profile, cache_result = self.cache.get(self.accessor, db_name, force_refresh)
        if profile:
            logger.info(f"Cache HIT for '{db_name}': {cache_result.reason}")
            return profile, self._build_stats(cache_result, time.time() - start_time)

        logger.info(f"Cache MISS for '{db_name}': {cache_result.reason}")
        logger.info(f"Starting full intelligence pipeline (mode={analysis_mode})")

        # ── 2. Discovery ────────────────────────────────────────────────
        logger.info("Phase 1/6 — Discovering collections & sampling schemas…")
        schemas = full_discovery(self.accessor, db_name, analysis_mode)

        # ── 3. Parallel: Relationships + base entity inference ──────────
        logger.info("Phase 2/6 — Inferring relationships & reverse engineering…")
        with ThreadPoolExecutor(max_workers=2) as pool:
            future_rels = pool.submit(infer_relationships, self.accessor, schemas, db_name)
            # Kick off entity/lifecycle inference in parallel (with empty rels for now)
            pool.submit(execute_reverse_engineer, schemas, [])
            relationships = future_rels.result()

        # Finalize reverse engineer with discovered relationships
        rev_report = execute_reverse_engineer(schemas, relationships)

        # ── 4. Knowledge Graph ──────────────────────────────────────────
        logger.info("Phase 3/6 — Building knowledge graph…")
        kg = KnowledgeGraph()
        kg.build(schemas, relationships)

        # ── 5. Insights & Health (parallel) ─────────────────────────────
        logger.info("Phase 4/6 — Generating insights & calculating health…")
        with ThreadPoolExecutor(max_workers=2) as pool:
            future_insights = pool.submit(generate_insights, schemas, relationships, kg)
            insights = future_insights.result()
            health = calculate_health_score(schemas, insights)

        # ── 6. Diagram Export ───────────────────────────────────────────
        logger.info("Phase 5/6 — Exporting diagrams…")
        export_diagrams(rev_report.er_diagram_mermaid, rev_report.dependency_graph_mermaid)

        # ── 7. Assemble Profile ─────────────────────────────────────────
        logger.info("Phase 6/6 — Assembling profile…")
        profile = DatabaseProfile(
            name=db_name,
            analysis_mode=analysis_mode,
            collections=schemas,
            relationships=relationships,
            health=health,
            insights=insights,
            reverse_engineer=rev_report,
            timestamp=datetime.datetime.now(datetime.UTC).isoformat(),
            analysis_duration_seconds=time.time() - start_time,
            fingerprint=self.cache.generate_fingerprint(self.accessor, db_name),
        )

        self.cache.set(profile)
        logger.info(f"Pipeline complete in {time.time() - start_time:.1f}s")

        return profile, self._build_stats(cache_result, time.time() - start_time)

    @staticmethod
    def _build_stats(cache_result: CacheResult, execution_time: float) -> Dict[str, Any]:
        return {
            **cache_result.to_dict(),
            "execution_time": round(execution_time, 3),
        }
