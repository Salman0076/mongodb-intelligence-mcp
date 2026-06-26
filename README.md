# Universal MongoDB Intelligence Platform

A production-grade Python MCP server that connects to **any** MongoDB database and acts as an intelligent reverse engineer, data analyst, QA engineer, DBA, and business analyst. 

It automatically discovers schemas, infers business entities and relationships, detects anomalies, generates charts, produces executive reports, and explains the entire system to a new developer — all without project-specific configuration.

## Features

- **Zero Config**: Point it at any MongoDB database, and it figures out the rest.
- **Pluggable Analyzers**: Extensible framework for data quality, security, and schema evolution.
- **Knowledge Graph**: Internal semantic graph for deep understanding of relationships.
- **Multi-Persona Output**: Formats analysis for Executives, QA Engineers, DBAs, and Architects.
- **Auto-Dashboards**: Generates premium HTML dashboards and PDF reports.
- **Safe & Deterministic**: Hard read-only guarantees and strict confidence scoring for AI inferences.

## Getting Started

1. `pip install -r requirements.txt`
2. Copy `.env.example` to `.env` and configure `MONGODB_URI`.
3. Start the MCP Server: `python server.py`

## Available MCP Tools

- `chat_with_database(question, persona)`
- `full_intelligence_pipeline(analysis_mode)`
- `export_demo_package()`
- `generate_dashboard()`
- `generate_executive_report()`
- `generate_project_documentation()`
- `explain_collection(collection_name)`
- `suggest_test_cases()`
- `describe_capabilities()`
