import json
import logging
import os
from pathlib import Path
from typing import Optional, List, Union, Dict, Any
from bson import json_util

# Fix for httpx proxy parsing bug during FastMCP version check (via Windows Registry)
try:
    from fastmcp.utilities import version_check
    version_check.check_for_newer_version = lambda *args, **kwargs: None
except Exception:
    pass

from fastmcp import FastMCP

from src import config
from src.data_access.factory import get_accessor
from src.orchestrator import IntelligencePipeline
from src.intelligence.personas import shape_for_persona
from src.intelligence.test_generation import generate_test_cases
from src.intelligence.knowledge_graph import KnowledgeGraph
from src.presentation.dashboard import generate_html_dashboard
from src.presentation.pdf_report import generate_pdf_report
from src.presentation.charts import export_diagrams
from src.presentation.markdown_export import export_demo_package as do_export_demo_package

logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)

mcp = FastMCP("Universal MongoDB Intelligence Platform", version="0.1.0")
pipeline = IntelligencePipeline()


# ── Helpers ─────────────────────────────────────────────────────────────

def _error(msg: str) -> str:
    return json.dumps({"success": False, "error": msg})


def _format(
    stats: dict,
    profile,
    summary: str,
    findings: list,
    recommendations: list,
    files: list,
    run_dir: str = "",
) -> str:
    from src.models import ExecutionSummary

    # Pre-sanitize findings to convert BSON types (like ObjectId) into JSON-safe types 
    # before passing to Pydantic, preventing serialization errors in chat_with_database.
    safe_findings = json.loads(json_util.dumps(findings))

    return ExecutionSummary(
        success=True,
        execution_time=stats.get("execution_time", 0.0),
        cache_used=stats.get("cache_used", False),
        cache_reason=stats.get("cache_reason", ""),
        cache_age=stats.get("cache_age", ""),
        cache_ttl_remaining=stats.get("cache_ttl_remaining", ""),
        analysis_mode=profile.analysis_mode if profile else "Unknown",
        collections_analyzed=len(profile.collections) if profile else 0,
        documents_sampled=sum(c.sampled_count for c in profile.collections) if profile else 0,
        health_score=profile.health.score if profile else None,
        run_directory=run_dir,
        summary=summary,
        findings=safe_findings,
        recommendations=recommendations,
        generated_files=files,
        metadata={"timestamp": profile.timestamp if profile else None},
    ).model_dump_json()


def _resolve_db(db_name: Optional[str]) -> str:
    """Resolves the target database name, applying DATABASE_FILTER."""
    db = db_name or config.MONGODB_DATABASE
    if not db:
        accessor = get_accessor()
        dbs = [d for d in accessor.list_databases() if config.matches_database_filter(d)]
        if not dbs:
            raise ValueError("No databases found (after applying DATABASE_FILTER).")
        db = dbs[0]
    return db


# ── MCP Tools ───────────────────────────────────────────────────────────

@mcp.tool()
def chat_with_database(
    question: str,
    persona: str = "technical_architect",
    database: Optional[str] = None,
) -> str:
    """Flagship Experience: Single entry point for Natural Language queries.
    Answers naturally using generated metadata and cached analysis."""
    try:
        db = _resolve_db(database)
        profile, stats = pipeline.run(db)
        data = shape_for_persona(profile, persona)

        return _format(
            stats, profile,
            summary=f"Context loaded for database '{db}'. Use this context to answer: '{question}'",
            findings=[data],
            recommendations=["Use the provided context to answer the user's question."],
            files=[],
        )
    except Exception as e:
        logger.exception("chat_with_database failed")
        return _error(str(e))


@mcp.tool()
def full_intelligence_pipeline(
    database: Optional[str] = None,
    analysis_mode: str = "Standard",
) -> str:
    """The Ultimate Demo. Runs everything, caches results, produces all outputs."""
    try:
        db = _resolve_db(database)
        profile, stats = pipeline.run(db, analysis_mode=analysis_mode)

        # Create a timestamped run directory for all outputs
        run_dir = config.create_run_dir()

        export_diagrams(profile.reverse_engineer.er_diagram_mermaid,
                        profile.reverse_engineer.dependency_graph_mermaid, run_dir)
        dashboard_file = generate_html_dashboard(profile, run_dir)
        pdf_file = generate_pdf_report(profile, run_dir=run_dir)
        demo_dir = do_export_demo_package(profile, run_dir)

        return _format(
            stats, profile,
            summary="Ultimate demo pipeline completed successfully.",
            findings=[i.model_dump() for i in profile.insights],
            recommendations=profile.health.recommendations,
            files=[dashboard_file, pdf_file, demo_dir],
            run_dir=str(run_dir),
        )
    except Exception as e:
        logger.exception("full_intelligence_pipeline failed")
        return _error(str(e))


@mcp.tool()
def export_demo_package(database: Optional[str] = None) -> str:
    """Generates a complete presentation-ready folder with dashboard, reports, docs, and charts."""
    try:
        db = _resolve_db(database)
        profile, stats = pipeline.run(db)

        run_dir = config.create_run_dir()
        export_diagrams(profile.reverse_engineer.er_diagram_mermaid,
                        profile.reverse_engineer.dependency_graph_mermaid, run_dir)
        generate_html_dashboard(profile, run_dir)
        generate_pdf_report(profile, run_dir=run_dir)
        demo_dir = do_export_demo_package(profile, run_dir)

        return _format(
            stats, profile,
            summary=f"Demo package exported to {demo_dir}",
            findings=[],
            recommendations=["Share this directory with stakeholders."],
            files=[demo_dir],
            run_dir=str(run_dir),
        )
    except Exception as e:
        logger.exception("export_demo_package failed")
        return _error(str(e))


@mcp.tool()
def generate_dashboard(database: Optional[str] = None) -> str:
    """Generates a premium HTML dashboard."""
    try:
        db = _resolve_db(database)
        profile, stats = pipeline.run(db)
        run_dir = config.create_run_dir()
        path = generate_html_dashboard(profile, run_dir)
        return _format(stats, profile, "Dashboard generated.", [], [], [path], str(run_dir))
    except Exception as e:
        return _error(str(e))


@mcp.tool()
def generate_executive_report(
    database: Optional[str] = None,
    persona: str = "executive",
) -> str:
    """Generates PDF report."""
    try:
        db = _resolve_db(database)
        profile, stats = pipeline.run(db)
        run_dir = config.create_run_dir()
        path = generate_pdf_report(profile, persona, run_dir)
        return _format(stats, profile, "PDF report generated.", [], [], [path], str(run_dir))
    except Exception as e:
        return _error(str(e))


@mcp.tool()
def generate_project_documentation(database: Optional[str] = None) -> str:
    """Generates GitHub-ready Markdown bundle."""
    try:
        db = _resolve_db(database)
        profile, stats = pipeline.run(db)
        run_dir = config.create_run_dir()
        demo_dir = do_export_demo_package(profile, run_dir)
        return _format(stats, profile, "Documentation generated.", [], [], [demo_dir], str(run_dir))
    except Exception as e:
        return _error(str(e))


@mcp.tool()
def explain_collection(collection_name: str, database: Optional[str] = None) -> str:
    """Returns purpose, entity, lifecycle, APIs, workflow, risks, and confidence for a specific collection."""
    try:
        db = _resolve_db(database)
        profile, stats = pipeline.run(db)

        kg = KnowledgeGraph()
        kg.build(profile.collections, profile.relationships)
        context = kg.get_collection_context(collection_name)

        if not context:
            return _error(f"Collection '{collection_name}' not found in '{db}'.")

        return _format(stats, profile, f"Explanation for {collection_name}", [context], [], [])
    except Exception as e:
        return _error(str(e))


@mcp.tool()
def execute_aggregation_pipeline(database: str, collection: str, pipeline: List[Union[Dict[str, Any], str]]) -> str:
    """
    Executes a read-only MongoDB Aggregation Pipeline to answer deep analytical questions natively.
    The AI should translate the user's natural language into the MQL pipeline and pass it here.
    """
    try:
        # Pre-process the pipeline array to handle stringified JSON objects passed by LLM middleware
        parsed_pipeline = []
        for stage in pipeline:
            if isinstance(stage, str):
                parsed_pipeline.append(json.loads(stage))
            elif isinstance(stage, dict):
                parsed_pipeline.append(stage)
            else:
                return _error(f"Invalid pipeline stage type: {type(stage)}. Expected dict or JSON string.")
        pipeline = parsed_pipeline

        db = _resolve_db(database)
        accessor = get_accessor()
        
        # Prevent Out-Of-Memory (OOM) crashes while supporting native pagination.
        MAX_SAFE_ROWS = 1000
        DEFAULT_LIMIT = 100
        
        has_limit = False
        for stage in pipeline:
            if "$limit" in stage:
                has_limit = True
                # Force cap any existing limit to prevent OOM
                if stage["$limit"] > MAX_SAFE_ROWS:
                    stage["$limit"] = MAX_SAFE_ROWS
                    
        if not has_limit:
            pipeline.append({"$limit": DEFAULT_LIMIT})
            limit_applied = DEFAULT_LIMIT
        else:
            limit_applied = "custom (max 1000)"
            
        results = accessor.aggregate(db, collection, pipeline)
        
        # Determine if we hit the ceiling (only for default limit)
        truncated = not has_limit and len(results) >= DEFAULT_LIMIT
            
        json_results = json.loads(json_util.dumps(results))
        
        return json.dumps({
            "success": True,
            "database": db,
            "collection": collection,
            "results": json_results,
            "truncated": truncated,
            "message": f"Pipeline executed safely. Limit enforced: {limit_applied}."
        }, indent=2)
        
    except Exception as e:
        logger.exception("execute_aggregation_pipeline failed")
        return json.dumps({
            "success": False,
            "error": str(e)
        }, indent=2)


@mcp.tool()
def execute_insert(database: str, collection: str, documents: list) -> str:
    """Inserts one or more documents. Requires READ_ONLY=false in .env."""
    if config.READ_ONLY:
        return _error("Mutation blocked. Server is configured in READ_ONLY mode.")
    try:
        db = _resolve_db(database)
        accessor = get_accessor()
        parsed_docs = [json.loads(d) if isinstance(d, str) else d for d in documents]
        result = accessor.insert(db, collection, parsed_docs)
        if "error" in result:
            return _error(result["error"])
        return json.dumps({"success": True, "result": result}, indent=2)
    except Exception as e:
        return _error(str(e))

@mcp.tool()
def execute_update(database: str, collection: str, filter_query: dict, update_doc: dict, multi: bool = False) -> str:
    """Updates documents. filter_query selects documents; update_doc uses $set, etc. Requires READ_ONLY=false."""
    if config.READ_ONLY:
        return _error("Mutation blocked. Server is configured in READ_ONLY mode.")
    try:
        db = _resolve_db(database)
        accessor = get_accessor()
        if isinstance(filter_query, str): filter_query = json.loads(filter_query)
        if isinstance(update_doc, str): update_doc = json.loads(update_doc)
        result = accessor.update(db, collection, filter_query, update_doc, multi)
        if "error" in result:
            return _error(result["error"])
        return json.dumps({"success": True, "result": result}, indent=2)
    except Exception as e:
        return _error(str(e))

@mcp.tool()
def execute_delete(database: str, collection: str, filter_query: dict, multi: bool = False) -> str:
    """Deletes documents matching filter_query. Requires READ_ONLY=false."""
    if config.READ_ONLY:
        return _error("Mutation blocked. Server is configured in READ_ONLY mode.")
    try:
        db = _resolve_db(database)
        accessor = get_accessor()
        if isinstance(filter_query, str): filter_query = json.loads(filter_query)
        result = accessor.delete(db, collection, filter_query, multi)
        if "error" in result:
            return _error(result["error"])
        return json.dumps({"success": True, "result": result}, indent=2)
    except Exception as e:
        return _error(str(e))

@mcp.tool()
def execute_find(database: str, collection: str, query: dict, projection: Optional[dict] = None, sort: Optional[list] = None, skip: int = 0, limit: int = 100) -> str:
    """Executes a standard find query. Limits to 1000 max rows to prevent OOM."""
    try:
        db = _resolve_db(database)
        accessor = get_accessor()
        if isinstance(query, str): query = json.loads(query)
        if isinstance(projection, str): projection = json.loads(projection)
        if isinstance(sort, str): sort = json.loads(sort)
        
        limit = min(limit, 1000)
        
        results = accessor.find(db, collection, query, projection, sort, skip, limit)
        json_results = json.loads(json_util.dumps(results))
        return json.dumps({"success": True, "results": json_results}, indent=2)
    except Exception as e:
        return _error(str(e))

@mcp.tool()
def execute_create_index(database: str, collection: str, keys: list, unique: bool = False) -> str:
    """Creates an index on the collection. Keys should be a list of lists/tuples, e.g., [['username', 1]]."""
    try:
        db = _resolve_db(database)
        accessor = get_accessor()
        if isinstance(keys, str): keys = json.loads(keys)
        # Convert inner lists to tuples for PyMongo
        tuple_keys = [(k[0], k[1]) for k in keys]
        result = accessor.create_index(db, collection, tuple_keys, unique)
        if "error" in result:
            return _error(result["error"])
        return json.dumps({"success": True, "result": result}, indent=2)
    except Exception as e:
        return _error(str(e))

@mcp.tool()
def execute_drop_collection(database: str, collection: str) -> str:
    """Drops an entire collection. Requires READ_ONLY=false."""
    if config.READ_ONLY:
        return _error("Mutation blocked. Server is configured in READ_ONLY mode.")
    try:
        db = _resolve_db(database)
        accessor = get_accessor()
        result = accessor.drop_collection(db, collection)
        if "error" in result:
            return _error(result["error"])
        return json.dumps({"success": True, "result": result}, indent=2)
    except Exception as e:
        return _error(str(e))

@mcp.tool()
def execute_drop_database(database: str) -> str:
    """Drops an entire database. Requires READ_ONLY=false."""
    if config.READ_ONLY:
        return _error("Mutation blocked. Server is configured in READ_ONLY mode.")
    try:
        db = _resolve_db(database)
        accessor = get_accessor()
        result = accessor.drop_database(db)
        if "error" in result:
            return _error(result["error"])
        return json.dumps({"success": True, "result": result}, indent=2)
    except Exception as e:
        return _error(str(e))
@mcp.tool()
def suggest_test_cases(database: Optional[str] = None) -> str:
    """Returns QA scenarios ranked by risk."""
    try:
        db = _resolve_db(database)
        profile, stats = pipeline.run(db)

        kg = KnowledgeGraph()
        kg.build(profile.collections, profile.relationships)

        cases = generate_test_cases(profile.collections, kg)
        return _format(stats, profile, f"Generated {len(cases)} test cases.", cases, [], [])
    except Exception as e:
        return _error(str(e))


@mcp.tool()
def describe_capabilities() -> str:
    """Explains supported personas, reports, artifacts, dashboards, and reverse engineering features."""
    return json.dumps(
        {
            "success": True,
            "summary": "Universal MongoDB Intelligence Platform Capabilities",
            "personas": ["technical_architect", "dba", "qa_engineer", "executive", "new_developer"],
            "analysis_modes": ["Quick (~100 docs)", "Standard (~1000 docs)", "Deep (full collections)"],
            "artifacts": [
                "Dashboard (HTML)",
                "Executive Report (PDF)",
                "Architecture (Markdown)",
                "Onboarding Guide (Markdown)",
                "Business Summary (Markdown)",
                "QA Checklist (Markdown)",
                "DBA Recommendations (Markdown)",
                "ER Diagram (Mermaid / SVG / PNG)",
                "Knowledge Graph (JSON)",
                "Insights (JSON)",
            ],
            "features": [
                "Automatic schema inference & sampling",
                "Foreign key & relationship detection",
                "Business entity inference with confidence scores",
                "Schema evolution tracking",
                "Release impact analysis",
                "Health scoring (0–100)",
                "Pluggable analyzer framework",
                "QA test case generation",
                "Deterministic anomaly detection",
                "Hybrid fingerprint + TTL caching",
                "Run-specific timestamped outputs",
                "Native Aggregation Pipeline Execution",
            ],
            "recommendations": ["Start with 'chat_with_database' or 'full_intelligence_pipeline'."],
        },
        indent=2,
    )


if __name__ == "__main__":
    mcp.run()
