# MongoDB Intelligence MCP (v2.0 Enterprise)

![Python Version](https://img.shields.io/badge/python-3.11%2B-blue)
![FastMCP](https://img.shields.io/badge/Framework-FastMCP-success)
![MongoDB](https://img.shields.io/badge/Database-MongoDB-green)

A highly advanced, enterprise-grade Model Context Protocol (MCP) server that turns any AI assistant (Cursor, Claude Desktop, Antigravity) into an autonomous Database Administrator and Financial Analyst.

While the official MongoDB MCP simply allows an AI to execute raw queries, this server **autonomously reverse-engineers your entire database schema**, discovers foreign-key relationships, actively masks PII (Personally Identifiable Information), and enforces strict memory-safety limits before the AI even asks its first question.

---

## 🌟 Why This Exists (The "Blind AI" Problem)
MongoDB is schemaless. When you point a standard AI agent at a MongoDB database, it has to guess the field names and relationships, leading to hallucinations and broken queries. 

This MCP solves that by injecting a powerful **Intelligence Layer** between the database and the AI:
- **Threaded Discovery:** Scans massive ERP databases (thousands of collections) in ~1.5 seconds using ThreadPool concurrency.
- **Foreign Key Proofs:** Uses mathematical heuristics and `$in` queries to *prove* relationships between collections (e.g., proving `user_id` on an invoice actually exists in the `users` table).
- **RAG-Style Caching:** Answers AI schema questions instantly from a Hybrid TTL cache without hitting the database twice.

---

## 🛡️ Enterprise Hardening Features
This server was built for chaotic, massive enterprise environments.
1. **OOM Safety Ceiling:** AI models hallucinate. If an AI asks for `{"$limit": 5000000}`, it will crash your RAM. This server dynamically intercepts the MQL pipeline and hard-caps pagination at 1,000 rows.
2. **PII Anonymization:** Actively scans for emails, passwords, and SSNs. When sending sample data to the AI's context window, it automatically replaces sensitive strings with `***MASKED***`.
3. **Strict Mutation Gating:** Advanced tools like `execute_insert`, `execute_drop_database`, and `execute_create_index` are strictly gated by a `READ_ONLY=true` environment variable.

---

## 🛠️ The 14-Tool Arsenal
We expose 14 specialized tools to the AI to prevent it from ever needing to write temporary python scripts:

### Data Operations
- `execute_aggregation_pipeline`: The flagship query engine (safe, paginated).
- `execute_find`: Fast querying for simple lookups.
- `execute_insert`, `execute_update`, `execute_delete`: Safe data mutation.
- `execute_create_index`: Allows the AI to fix slow queries on the fly.
- `execute_drop_collection`, `execute_drop_database`: High-risk structural tools.

### Autonomous Intelligence
- `chat_with_database`: Ask questions natively against the cached schema graph.
- `explain_collection`: Deep-dive into a collection's lifecycle and Enums.
- `suggest_test_cases`: AI-generated QA scenarios based on found anomalies.
- `full_intelligence_pipeline`: Runs a complete 360-degree audit.

### Multi-Modal Output Generators
- `generate_dashboard`: Generates a premium HTML/CSS UI using Vanilla CSS.
- `generate_executive_report`: Compiles findings into a PDF via ReportLab.
- `export_demo_package`: Generates a Markdown documentation bundle.

---

## 🚀 Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
   cd YOUR_REPO_NAME
   ```
2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Configure the Environment:**
   Copy the example environment file:
   ```bash
   cp .env.example .env
   ```
   Edit `.env` to set your `MONGODB_URI` and toggle `READ_ONLY=false` if you want the AI to manage indexes and mutate data.

4. **Run the Server:**
   ```bash
   python server.py
   ```

---

## 🤖 Usage with AI Editors (Cursor / Claude)
Once the MCP is running, connect your AI agent to it via stdio.

**Crucial Step:** Include the `.cursorrules` file in your root workspace. This file strictly forbids the AI from bypassing the MCP with raw `pymongo` scripts and forces it to automatically generate beautiful HTML dashboards every time you ask for data.

### The "God-Mode" Prompt
Copy and paste this into your AI chat to watch the magic happen:
> *"Execute a 'God-Mode Enterprise Audit' on the database. I need you to retrieve complex data across 3 different domains simultaneously: Financials (Total revenue and top accounts), HR (Total headcount and top leave takers), and Security (Most frequent system events). Because of the `.cursorrules`, pull all of this data via the MCP tools using advanced aggregation pipelines, and then autonomously build a massive 'Enterprise Command Center' HTML dashboard that visualizes it all perfectly!"*

---

## 🤝 Contributing
Built with `fastmcp`. To add new compliance or QA checks, simply drop a new Python script into `src/intelligence/analyzers/` and subclass `BaseAnalyzer`.
