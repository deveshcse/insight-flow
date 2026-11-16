# InsightFlow AI
## Project Discovery, Architecture & Implementation Plan

**Document Type:** Technical Project Specification  
**Project Category:** Agentic AI / AI Data Analytics  
**Development Timeline:** 7 Days  
**Primary Goal:** Build a demonstrable portfolio project showcasing multi-agent AI, data analysis, memory, tool execution, and real-time agent-user interaction.

---

# 1. Project Overview

## 1.1 What is InsightFlow AI?

InsightFlow AI is an autonomous AI-powered data analyst that allows users to analyze business data using natural language.

Users can upload documents and datasets or connect an existing database. They can then ask questions such as:

- What were our total sales last month?
- Which products generate the highest revenue?
- Compare monthly revenue for the last six months.
- Identify unusual changes in sales.
- Which region has the lowest conversion rate?
- Generate a report summarizing business performance.

Instead of simply generating a text response, InsightFlow AI follows an analytical workflow:

1. Understands the user's question.
2. Discovers relevant datasets, tables, and columns.
3. Creates an analytical plan.
4. Delegates work to specialized agents.
5. Generates and executes SQL or Python operations.
6. Validates the results.
7. Creates visualizations and reports.
8. Stores relevant context for future conversations.

The user can observe the agents' activities in real time through an interactive interface.

## 1.2 Core Objective

The objective is not to build another chatbot that answers questions about uploaded files.

The objective is to demonstrate an **agentic AI system capable of planning, tool execution, multi-agent coordination, verification, memory, and human-in-the-loop interaction.**

The project should demonstrate the following capabilities:

- Multi-agent orchestration.
- Tool calling and execution.
- Structured reasoning workflows.
- File and database integration.
- SQL and Python-based analysis.
- Short-term and long-term memory.
- Real-time agent activity streaming.
- Human approval before sensitive or expensive operations.
- Dynamic model and provider configuration.

---

# 2. Functional Requirements

## 2.1 Supported Data Sources

The application will support five primary input types.

| Data source | Supported formats | Processing approach |
|---|---|---|
| PDF | `.pdf` | Text and table extraction |
| CSV | `.csv` | Pandas + DuckDB |
| Excel | `.xlsx`, `.xls` | Pandas + DuckDB |
| MySQL | Remote database | SQLAlchemy |
| PostgreSQL | Remote database | SQLAlchemy |

### PDF Processing

PDFs can contain two different types of information:

- Unstructured information: paragraphs, descriptions, policies, and business reports.
- Structured information: tables, financial figures, and tabular records.

These should be processed differently.

**Decision:**

- Extract narrative text using PyMuPDF or pdfplumber.
- Extract tables where possible.
- Preserve page numbers and source references.
- Use document retrieval for questions about narrative content.
- Load extracted tabular data into a structured analytical environment where appropriate.

We should not force every PDF into SQL tables because many PDFs contain information that is not naturally relational.

### CSV and Excel Processing

For structured files:

1. Upload the file.
2. Validate the file type and size.
3. Read the data using Pandas.
4. Inspect columns and infer data types.
5. Identify null values, duplicates, and inconsistencies.
6. Generate a dataset profile.
7. Load the data into DuckDB for analytical queries.

DuckDB is a good choice because it supports analytical SQL queries without requiring a separate database server.

### MySQL and PostgreSQL Processing

Users will be able to connect an existing database using connection credentials.

The system should:

1. Establish a database connection.
2. Discover available schemas and tables.
3. Retrieve column names and data types.
4. Identify primary and foreign key relationships where available.
5. Build a schema summary.
6. Generate SQL queries based on the user's questions.
7. Execute approved read-only queries.
8. Return structured results for analysis.

**Important:** Database connections should use read-only credentials. The application should not modify the user's existing database.

---

# 3. Technology Stack

## 3.1 Frontend

| Technology | Responsibility |
|---|---|
| Next.js | Frontend application |
| TypeScript | Type safety |
| Tailwind CSS | Styling |
| Shadcn UI | UI components |
| CopilotKit / AG-UI integration | Agent-user interaction |
| Recharts | Data visualization |
| TanStack Query | API data fetching and caching |

The frontend will provide:

- Dashboard.
- Data source management.
- File uploads.
- Database connection configuration.
- AI analyst chat interface.
- Live agent execution timeline.
- SQL query preview.
- Results and charts.
- Generated reports.
- Memory management.
- Model and provider settings.

## 3.2 Backend

| Technology | Responsibility |
|---|---|
| Python | AI and data processing |
| FastAPI | Backend API |
| LangGraph | Multi-agent orchestration |
| LangChain integrations | Model/provider integrations where useful |
| Pandas | Data manipulation |
| DuckDB | Local analytical SQL engine |
| SQLAlchemy | MySQL/PostgreSQL connectivity |
| SQLGlot | SQL parsing and validation |
| PyMuPDF / pdfplumber | PDF processing |
| Supabase | PostgreSQL persistence and private object storage (Auth not used) |
| Custom FastAPI auth | Register/login/refresh/logout + access/refresh tokens |
| Resend | Password reset emails |

The backend will handle agent execution, data processing, database connectivity, memory, and analytical workflows.

## 3.3 AI Model Providers

A major project constraint is that we do not want to purchase AI API credits.

Therefore, the architecture should support multiple providers through a configurable model abstraction.

Potential providers:

| Provider | Intended use | Considerations |
|---|---|---|
| Gemini API | Primary hosted inference option | Check free-tier quotas and model availability |
| Groq | Fast inference | Check supported models and free-tier limits |
| OpenRouter | Access to multiple models | Availability and limits vary by model |
| Ollama | Optional local inference | Requires sufficient local hardware |

**Decision: Do not depend on local LLM inference as the primary execution path.**

The system configuration is not particularly powerful, so running a large local model could create performance problems.

Instead:

- Prefer hosted free-tier inference.
- Keep providers interchangeable.
- Allow model selection from the frontend.
- Implement provider fallback where practical.
- Display quota, authentication, and provider errors clearly.
- Avoid promising unlimited free usage.

Free-tier limits can change. Provider configuration should therefore be flexible rather than tightly coupled to one provider.

### Model Configuration Interface

Users should be able to configure:

- Provider.
- Model.
- API key.
- Default model.
- Optional fallback model.

API keys must be stored securely and must never be exposed to the frontend after submission.

For the portfolio demonstration, we can use a provider that offers a currently available free tier.

---

# 4. Multi-Agent Architecture

## 4.1 Why Multi-Agent Architecture?

A traditional AI chatbot usually follows this pattern:

User question → LLM → Answer

This is insufficient for a complex data analyst.

InsightFlow AI needs to perform several different types of tasks, including planning, schema discovery, query generation, computation, verification, and reporting.

We will use LangGraph to coordinate specialized agent nodes through a shared workflow state.

## 4.2 Proposed Agents

### 1. Supervisor Agent

**Responsibility:** Central workflow coordinator.

The Supervisor receives the user's question and determines which agents should participate.

Responsibilities:

- Understand the request.
- Select the appropriate workflow.
- Delegate tasks.
- Track workflow progress.
- Handle conditional routing.
- Decide when verification or additional analysis is needed.
- Return the final result.

### 2. Planner Agent

**Responsibility:** Convert natural language questions into an analytical plan.

Example user question:

"Compare monthly revenue for the last six months and identify the best-performing month."

The Planner might produce:

1. Identify the relevant sales dataset.
2. Find the transaction date and revenue columns.
3. Filter records to the requested period.
4. Aggregate revenue by month.
5. Identify the highest-performing month.
6. Calculate month-over-month changes.
7. Generate a visualization.
8. Verify the calculations.

The plan should be structured JSON rather than unrestricted text.

### 3. Data Discovery Agent

**Responsibility:** Understand available data.

Responsibilities:

- Inspect available datasets.
- Discover tables and columns.
- Understand data types.
- Identify relationships.
- Locate relevant documents.
- Recommend which data sources are needed.

This agent provides context to the Planner and SQL Analyst.

### 4. SQL Analyst Agent

**Responsibility:** Generate and execute SQL queries.

Responsibilities:

- Understand the discovered schema.
- Generate SQL based on the analytical plan.
- Validate SQL before execution.
- Execute permitted read-only queries.
- Return structured results.

SQL execution must be performed by deterministic backend tools, not by allowing the LLM to execute arbitrary commands.

### 5. Data Analyst Agent

**Responsibility:** Perform statistical and numerical analysis.

Responsibilities:

- Analyze query results.
- Use Pandas for calculations.
- Identify trends.
- Calculate percentages and averages.
- Detect anomalies.
- Compare datasets.
- Generate analytical findings.

For simple calculations, use deterministic Python code rather than another LLM call.

### 6. Verification / Critic Agent

**Responsibility:** Validate analytical results.

Responsibilities:

- Check whether the analysis answers the original question.
- Verify calculations.
- Identify unsupported conclusions.
- Check whether SQL results are sufficient.
- Detect inconsistencies.
- Request additional analysis when necessary.

An important design decision is that the final answer should distinguish between actual findings and assumptions.

### 7. Visualization Agent

**Responsibility:** Convert analytical results into chart specifications.

Potential visualizations:

- Bar charts.
- Line charts.
- Pie charts.
- Area charts.
- Tables.
- KPI summaries.

The agent should return structured chart specifications. Recharts will render the charts on the frontend.

### 8. Report Writer Agent

**Responsibility:** Generate the final analytical report.

The report can include:

- Executive summary.
- Key findings.
- Metrics.
- Trends.
- Visualizations.
- Recommendations.
- Data limitations.

## 4.3 Important Architecture Decision

We should not create a separate LLM request for every agent by default.

That would increase:

- API consumption.
- Execution time.
- Provider quota usage.
- Failure points.
- Workflow complexity.

Instead, use LangGraph nodes for specialized responsibilities.

Use LLM calls only when reasoning or language generation is necessary. Use normal Python functions for deterministic operations.

For the one-week MVP, some responsibilities can share nodes. For example, the SQL Analyst and Data Analyst can be combined initially if necessary.

## 4.4 Agent Workflow

```mermaid
flowchart TD
    A[User Question] --> B[Supervisor]
    B --> C[Planner]
    C --> D[Data Discovery]
    D --> E{Data Source Type}
    E -->|CSV / Excel| F[DuckDB]
    E -->|MySQL / PostgreSQL| G[SQLAlchemy]
    E -->|PDF| H[Document Retrieval]
    F --> I[SQL / Data Analysis]
    G --> I
    H --> J[Document Analysis]
    I --> K[Verification Agent]
    J --> K
    K --> L{Results Valid?}
    L -->|No| C
    L -->|Yes| M[Visualization Agent]
    M --> N[Report Writer]
    N --> O[Final Response]
```

The actual workflow should be conditional. Not every question needs every agent.

For example, a question about a paragraph in a PDF should not trigger SQL analysis.

---

# 5. AG-UI Integration

## 5.1 What is AG-UI?

AG-UI stands for Agent-User Interaction Protocol.

It provides a standardized way for an AI agent backend to communicate with a frontend application.

It is particularly useful when the application needs to show more than a final AI-generated response.

In InsightFlow AI, the user should be able to observe:

- Which agent is currently working.
- What task is being performed.
- When an agent starts and finishes.
- Which tools are being executed.
- When a SQL query is generated.
- What results are returned.
- When user approval is required.
- When charts or reports become available.

AG-UI is the interaction layer between the agent backend and the frontend.

## 5.2 LangGraph vs AG-UI

These technologies solve different problems.

| Technology | Responsibility |
|---|---|
| LangGraph | Agent orchestration and workflow management |
| AG-UI | Agent-to-frontend communication protocol |
| CopilotKit | Frontend integration and UI components |

**Decision: Use LangGraph and AG-UI together. AG-UI does not replace LangGraph.**

LangGraph manages the internal agent workflow, while AG-UI communicates its execution and state to the user interface.

## 5.3 Proposed Integration

```mermaid
flowchart TD
    A[Next.js Frontend] <-->|AG-UI Events| B[FastAPI AG-UI Endpoint]
    A --> C[CopilotKit Integration]
    B --> D[LangGraph Supervisor]
    D --> E[Planner Agent]
    D --> F[Discovery Agent]
    D --> G[SQL Analyst]
    D --> H[Data Analyst]
    D --> I[Verification Agent]
    D --> J[Visualization Agent]
    D --> K[Report Writer]
    D --> L[Memory]
    G --> M[Database / DuckDB]
    H --> N[Pandas]
```

The exact integration packages and endpoint APIs should be verified against the current official AG-UI and CopilotKit documentation when implementation begins.

## 5.4 Events to Display

The frontend should support an execution timeline such as:

```text
User: Compare monthly revenue for the last six months.

Supervisor: Request received.

Planner: Creating an analytical plan.

Data Discovery: Inspecting available datasets.

Data Discovery: Found sales dataset.

SQL Analyst: Generating SQL query.

SQL Analyst: Executing query.

Data Analyst: Calculating monthly revenue.

Verification: Validating calculations.

Visualization: Preparing a revenue trend chart.

Report Writer: Generating final report.

Supervisor: Analysis completed.
```

This timeline is illustrative. Actual events should reflect the real execution state, not fabricated progress messages.

## 5.5 AG-UI Use Cases

| Feature | Purpose |
|---|---|
| Agent lifecycle | Display agent start, progress, and completion |
| Tool execution | Show SQL and Python tool activity |
| State updates | Synchronize analytical workflow state |
| Streaming responses | Stream the final answer |
| Human approval | Request approval before sensitive operations |
| Custom events | Display charts, reports, and analysis updates |

## 5.6 REST API vs AG-UI

Not every backend interaction needs AG-UI.

Use standard REST APIs for:

- File uploads.
- Database connection setup.
- Provider configuration.
- Authentication.
- Dataset listing.
- Report retrieval.
- Memory management.

Use AG-UI for:

- Starting analytical conversations.
- Streaming agent activity.
- Tool execution events.
- State synchronization.
- Human-in-the-loop interactions.
- Streaming final responses.

This keeps the architecture simpler.

---

# 6. Memory Architecture

Memory is an important part of making InsightFlow AI more useful than a stateless chatbot.

The application should remember relevant context across analytical conversations.

We will implement three types of memory.

## 6.1 Short-Term Memory

**Purpose:** Maintain context within a conversation.

Example:

User: Show me total revenue for 2025.

AI: Total revenue was ₹25 lakh.

User: Now compare it with 2024.

The system should understand that "it" refers to total revenue.

**Implementation decision:**

Use LangGraph checkpointers to persist workflow state and conversation context.

For the initial implementation, prefer PostgreSQL-backed checkpoint storage on the same Supabase database when practical. A local fallback may be used only during early development if needed.

Each conversation should have a unique thread ID.

## 6.2 Long-Term User Memory

**Purpose:** Remember useful user preferences across conversations.

Examples:

- Default reporting currency is INR.
- Revenue reports should exclude cancelled orders.
- The business operates in the Indian market.
- The user prefers monthly reports.

These preferences should be explicitly extracted, validated, and persisted.

Do not automatically store every conversation message as a permanent memory.

## 6.3 Analytical Memory

**Purpose:** Preserve useful information from previous analyses.

Examples:

- Previously analyzed datasets.
- Known table relationships.
- Business metric definitions.
- Previous analytical summaries.
- Frequently used filters.
- Previously generated reports.

This allows the application to build on earlier analysis without repeating every discovery operation.

## 6.4 Memory Separation

| Memory type | Storage | Lifetime |
|---|---|---|
| Short-term | LangGraph checkpointer / PostgreSQL (Supabase) | Conversation or thread |
| Long-term user preferences | Persistent memory tables | Across conversations |
| Analytical memory | Database records | Across conversations and analyses |

Raw uploaded files and database credentials should not be stored inside LLM memory.

---

# 7. Data Processing and Execution Architecture

## 7.1 Unified Data Source Layer

We should implement a common interface for managing different data sources.

However, we should not force every source through the same query engine.

Use separate execution paths:

- CSV and Excel → Pandas + DuckDB.
- MySQL and PostgreSQL → SQLAlchemy.
- PDF narrative content → document retrieval.
- PDF tables → structured extraction and optionally DuckDB.

This provides a consistent interface while preserving the strengths of each data source.

## 7.2 Proposed Connector Structure

```text
connectors/
    base.py
    csv_connector.py
    excel_connector.py
    pdf_connector.py
    mysql_connector.py
    postgres_connector.py
```

Each connector should provide appropriate methods for:

- Connecting or loading data.
- Discovering schema or metadata.
- Returning data previews.
- Providing source-specific execution.
- Reporting errors.
- Closing connections or releasing resources.

## 7.3 Query Execution

A typical database analytical workflow:

1. Retrieve schema information.
2. Generate SQL.
3. Parse SQL using SQLGlot.
4. Validate permitted operations.
5. Apply table and row restrictions.
6. Execute using a read-only database connection.
7. Return structured results.
8. Pass results to the Data Analyst.

**Important:** Never trust generated SQL simply because the LLM claims it is read-only.

Validation must happen in backend code before execution.

---

# 8. Security and Reliability

Although this is a portfolio project, database access and generated code introduce meaningful security risks.

These safeguards should be part of the initial architecture.

## 8.1 Database Security

- Use read-only database credentials.
- Restrict accessible schemas and tables.
- Allow only permitted SELECT queries and safe read-only CTEs.
- Reject INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, and other modifying statements.
- Reject multiple SQL statements.
- Apply query timeouts.
- Apply result row limits.
- Never expose database credentials to the LLM.
- Never return connection secrets to the frontend.

SQLGlot can help parse and inspect SQL, but it is not a complete security boundary by itself.

The backend must also enforce database permissions and execution restrictions.

## 8.2 Python Execution Security

Generated Python code can be dangerous.

For the MVP:

- Prefer predefined Pandas operations and backend tools.
- Avoid arbitrary execution of LLM-generated Python.
- Do not use unrestricted `eval()` or `exec()`.
- If arbitrary code execution becomes necessary, use an isolated execution environment with resource limits and restricted access.

## 8.3 File Upload Security

- Validate file extensions and actual file content.
- Set maximum upload size.
- Avoid trusting client-provided MIME types.
- Restrict supported file types.
- Handle malformed and oversized documents.
- Store uploads in **private Supabase Storage** under user-scoped paths.
- Enforce document ownership in Postgres before any download, signed URL, or processing step.
- Clean up temporary local processing files.
- Never expose the Supabase service role key to the frontend.

## 8.4 Database Connection Security

If users can enter remote database connection URLs:

- Validate the destination host and port.
- Prevent connections to internal/private infrastructure unless explicitly permitted.
- Protect against SSRF.
- Apply connection and query timeouts.
- Avoid logging credentials.

For the MVP, session-scoped credentials are a simpler starting point than persistent credential storage.

## 8.5 AI Provider Privacy

Hosted free-tier AI providers may have different data retention and training policies.

Therefore:

- Do not use confidential business datasets in the public demonstration.
- Use synthetic data.
- Make provider usage transparent.
- Avoid sending credentials, secrets, or unnecessary personal information to model providers.

---

# 9. Application Modules

The frontend will be organized around the following modules.

## 9.1 Dashboard

Display:

- Total data sources.
- Recent analyses.
- Recent reports.
- Recent conversations.
- Dataset summaries.
- Usage or provider status where available.

## 9.2 Data Sources

Allow users to:

- Upload CSV files.
- Upload Excel files.
- Upload PDFs.
- Connect MySQL.
- Connect PostgreSQL.
- Preview datasets.
- Inspect tables and columns.
- Remove or disconnect data sources.

## 9.3 AI Analyst

This is the primary feature.

It should include:

- Chat interface.
- Natural language questions.
- Streaming AI responses.
- Agent execution timeline.
- Tool execution status.
- SQL preview.
- Analytical result tables.
- Charts.
- Follow-up questions.

## 9.4 Reports

Display previously generated reports.

Report content:

- Report title.
- Summary.
- Metrics.
- Findings.
- Charts.
- Recommendations.
- Source information.

## 9.5 Memory

Display:

- Saved business preferences.
- Known metric definitions.
- Analytical context.
- Previous insights.

Users should be able to inspect, edit, and delete saved memories.

## 9.6 Settings

Allow configuration of:

- AI provider.
- Model.
- API key.
- Default model.
- Optional fallback model.

---

# 10. Suggested Project Structure

```text
insight-flow/
│
├── insight-flow-client/          # Next.js
│   ├── app/
│   │   ├── (auth)/
│   │   ├── (protected)/
│   │   │   ├── dashboard/
│   │   │   ├── data-sources/
│   │   │   ├── analyst/
│   │   │   ├── reports/
│   │   │   ├── memory/
│   │   │   └── settings/
│   │   └── ...
│   │
│   ├── components/
│   ├── lib/
│   │   └── supabase/
│   ├── hooks/
│   ├── types/
│   └── package.json
│
├── insight-flow-server/          # FastAPI (uv + Python 3.13)
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   │   ├── routes/
│   │   │   └── agui/
│   │   ├── agents/
│   │   ├── workflows/
│   │   ├── connectors/
│   │   ├── tools/
│   │   ├── memory/
│   │   ├── services/             # includes Supabase Storage client
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── db/
│   │   └── core/                 # config, JWT/password security
│   ├── pyproject.toml
│   └── uv.lock
│
├── .env.example
├── project-plan.md
├── project-auth-plan.md
└── README.md
```

This structure is a starting point. Avoid creating unnecessary abstractions before the core workflow is working.

Authentication, database, and file storage decisions are defined in `project-auth-plan.md` (custom FastAPI auth + Supabase Postgres/Storage + Resend).

---

# 11. Seven-Day Implementation Roadmap

The project has a strict one-week timeline. The priority is to build a working end-to-end experience rather than implement every possible feature.

## Day 1 — Foundation and Architecture

**Goal:** Establish the frontend, backend, custom auth, Supabase Postgres/Storage wiring, and AI infrastructure.

Tasks:

- Create Next.js frontend.
- Create FastAPI backend (uv).
- Configure Tailwind and Shadcn UI.
- Configure env vars for Postgres, JWT, Resend, and Supabase Storage.
- Implement FastAPI auth routes: register, login, refresh, logout, `/auth/me`.
- Issue access + refresh tokens; implement `get_current_user`.
- Build Next.js auth UI that calls FastAPI only.
- Install LangGraph and required model integrations.
- Implement model provider abstraction.
- Create basic application layout and protected route shell.
- Define shared workflow state.

**Expected result:** Frontend and backend running, custom auth tokens working, with a basic model interaction working.

## Day 2 — File Upload and Data Processing

**Goal:** Password reset + CSV/Excel/PDF ingestion via private Supabase Storage.

Tasks:

- Implement forgot/reset password with Resend.
- Implement authenticated file upload APIs.
- Store objects in private Supabase Storage under user-scoped paths.
- Persist document metadata with `user_id` ownership.
- Add file validation.
- Implement CSV processing.
- Implement Excel processing.
- Integrate Pandas.
- Integrate DuckDB.
- Implement dataset profiling.
- Implement PDF text extraction.
- Extract PDF tables where possible.
- Store dataset metadata.

**Expected result:** Users can upload supported files and inspect their contents.

## Day 3 — Database Connectors

**Goal:** Support MySQL and PostgreSQL.

Tasks:

- Integrate SQLAlchemy.
- Implement MySQL connection.
- Implement PostgreSQL connection.
- Implement schema discovery.
- Retrieve tables and columns.
- Retrieve relationship metadata.
- Implement read-only query execution.
- Add SQL validation using SQLGlot.
- Apply query limits and timeouts.

**Expected result:** Users can connect a database and inspect its schema.

## Day 4 — Multi-Agent Workflow

**Goal:** Implement the core agentic workflow.

Tasks:

- Create LangGraph shared state.
- Implement Supervisor.
- Implement Planner.
- Implement Data Discovery Agent.
- Implement SQL Analyst.
- Implement conditional routing.
- Connect agents with analytical tools.
- Implement structured agent outputs.

**Expected result:** Users can ask analytical questions and observe a multi-agent workflow executing.

## Day 5 — Analysis, Verification and Visualization

**Goal:** Produce reliable analytical results.

Tasks:

- Implement Pandas analysis tools.
- Implement statistical calculations.
- Implement Verification Agent.
- Implement Visualization Agent.
- Implement Report Writer.
- Return structured chart specifications.
- Integrate Recharts.
- Generate analytical summaries.

**Expected result:** The application can answer questions, validate results, and generate charts and reports.

## Day 6 — Memory and AG-UI

**Goal:** Add conversation continuity and real-time interaction.

Tasks:

- Configure LangGraph checkpointer.
- Implement thread-based conversation memory.
- Implement persistent user preferences.
- Store analytical summaries.
- Integrate AG-UI.
- Integrate CopilotKit frontend support.
- Stream agent activity.
- Display tool execution.
- Display generated SQL.
- Implement human approval flow.

**Expected result:** The application can maintain context and show real-time agent execution.

## Day 7 — Testing, Deployment and Documentation

**Goal:** Prepare a stable portfolio demonstration.

Tasks:

- Test file ingestion.
- Test database connectivity.
- Test analytical workflows.
- Test SQL validation.
- Test memory persistence.
- Test provider switching.
- Handle provider quota failures.
- Improve frontend responsiveness.
- Add synthetic demo datasets.
- Deploy frontend and backend where feasible.
- Prepare README.
- Record a walkthrough video.

**Expected result:** A working portfolio project with a public demonstration and clear technical documentation.

---

# 12. MVP Scope and Prioritization

A one-week project cannot realistically deliver every advanced feature at production quality.

We should distinguish between essential features and optional enhancements.

## 12.1 Must-Have Features

- [ ] CSV upload and analysis.
- [ ] Excel upload and analysis.
- [ ] PDF text extraction.
- [ ] MySQL connection.
- [ ] PostgreSQL connection.
- [ ] Dataset and schema discovery.
- [ ] LangGraph multi-agent workflow.
- [ ] Natural language analytical questions.
- [ ] SQL generation and validation.
- [ ] Python/Pandas analysis.
- [ ] Verification of analytical results.
- [ ] Charts and tables.
- [ ] AG-UI event streaming.
- [ ] Conversation memory.
- [ ] Configurable model provider.
- [ ] Synthetic demonstration dataset.

## 12.2 Should-Have Features

- [ ] Persistent user preferences.
- [ ] Analytical memory.
- [ ] Generated reports.
- [ ] Human approval before expensive queries.
- [ ] PDF table extraction.
- [ ] Provider fallback.
- [ ] SQL query inspection.

## 12.3 Optional Features

- [ ] Advanced anomaly detection.
- [ ] Multiple concurrent database connections.
- [ ] Complex PDF layouts and scanned document OCR.
- [ ] Scheduled reports.
- [ ] Advanced semantic search.
- [ ] Multi-user collaboration.
- [ ] Role-based access control.
- [ ] Production-grade credential vault.
- [ ] Export reports to multiple formats.

These optional features should not delay the core demonstration.

---

# 13. Human-in-the-Loop Design

An important agentic capability is allowing the user to intervene in an agent workflow.

For example:

A user asks:

"Analyze the complete sales database and identify the top-performing customers."

The agent discovers that the query could scan two million records.

Instead of executing immediately, it can request user approval.

Example interaction:

```text
SQL Analyst:
A query is ready to execute.

Estimated scope:
- Database: sales_db
- Table: transactions
- Estimated rows: 2,000,000

This query may take additional time.

[Approve] [Cancel]
```

After approval, the workflow resumes and executes the query.

**Implementation decision:** Use LangGraph's interrupt and resume capabilities for human approval. AG-UI communicates the approval request and user decision to the frontend.

The estimate should be presented as an estimate only when it comes from actual query planning or database metadata. Do not invent scan sizes.

---

# 14. Demo Scenario

For a strong portfolio presentation, we should prepare a synthetic e-commerce dataset.

Suggested tables:

- customers
- products
- categories
- orders
- order_items
- payments
- regions

The demo should showcase a realistic analytical workflow.

### Scenario 1: CSV Analysis

Upload a sales CSV.

Ask:

"Show me the top five products by revenue."

Expected workflow:

1. Data Discovery identifies relevant columns.
2. Planner creates the analytical plan.
3. SQL Analyst executes the DuckDB query.
4. Verification checks the result.
5. Visualization generates a bar chart.
6. Report Writer summarizes the findings.

### Scenario 2: Database Analysis

Connect a sample PostgreSQL database.

Ask:

"Compare monthly revenue for the last six months."

Show:

- Schema discovery.
- SQL generation.
- Query execution.
- Analytical results.
- Line chart.
- Business summary.

### Scenario 3: PDF Analysis

Upload a sample business report.

Ask:

"Summarize the key financial findings in this report."

Show:

- PDF text extraction.
- Relevant page references.
- Document analysis.
- Final summary.

### Scenario 4: Memory

Ask:

"Show me monthly revenue."

Then ask:

"Now compare it with the previous year."

The system should understand the previous context without requiring the user to repeat the full question.

### Scenario 5: Human Approval

Ask for an analysis that triggers a predefined approval condition.

Show the workflow pausing, requesting approval, and resuming after the user approves.

---

# 15. Deployment Strategy

The initial deployment can use separate frontend and backend hosting.

| Component | Suggested option | Notes |
|---|---|---|
| Frontend | Vercel | Next.js deployment |
| Backend | Free-tier container hosting | Verify Python/FastAPI support and runtime limits |
| Database / Storage | Supabase | Postgres + private object storage (Auth not used) |
| Auth / email | FastAPI + Resend | Access/refresh tokens; password reset email |
| AI inference | Hosted free-tier provider | Subject to quotas and model availability |

Deployment constraints:

- Free hosting plans may suspend services.
- Some providers do not support long-running background tasks.
- Streaming connections need appropriate proxy and timeout configuration.
- External database connections may be restricted by hosting providers.
- Keep Supabase service role keys server-only.

For the portfolio MVP, deployment should prioritize a reliable demo path over supporting every hosting configuration.

---

# 16. Key Architectural Decisions

The following decisions define the initial project direction.

| Area | Decision | Reason |
|---|---|---|
| Project | InsightFlow AI | Demonstrates practical agentic AI |
| Frontend | Next.js + TypeScript | Familiar stack and strong UI ecosystem |
| Backend | Python + FastAPI | Data and AI ecosystem |
| Orchestration | LangGraph | Stateful, conditional multi-agent workflows |
| Agent interaction | AG-UI | Real-time backend-to-frontend interaction |
| Frontend agent integration | CopilotKit | Integration with AG-UI |
| Structured data | Pandas + DuckDB | Efficient file-based analytical queries |
| Database connectivity | SQLAlchemy | MySQL and PostgreSQL support |
| SQL validation | SQLGlot | Parse and inspect generated SQL |
| PDF processing | PyMuPDF / pdfplumber | Extract text and tables |
| Charts | Recharts | Frontend visualization |
| Short-term memory | LangGraph checkpointer | Thread-based conversation continuity |
| Long-term memory | Persistent application storage | Retain useful user preferences |
| Database | Supabase PostgreSQL | Single shared hosted database |
| Authentication | Custom FastAPI auth | Access + refresh tokens; Next.js calls API only |
| Email | Resend | Password reset |
| File storage | Supabase Storage | Private user-scoped uploads via server |
| AI inference | Hosted free-tier providers | Avoid local hardware dependency |
| Security | Read-only execution + ownership checks | Protect connected DBs and user data |

---

# 17. Important Technical Considerations

Before implementation, keep the following constraints in mind.

### 1. Avoid unnecessary LLM calls

Not every workflow operation needs an LLM.

Use normal code for:

- Dataset profiling.
- Data type detection.
- SQL parsing.
- Query execution.
- Numerical calculations.
- Chart rendering.
- Result formatting.

This reduces cost and improves reliability.

### 2. Keep agent communication structured

Agents should exchange structured state and typed outputs.

Avoid building the entire workflow around agents passing large, unstructured text messages to one another.

### 3. Separate planning from execution

The LLM can generate an analytical plan and SQL, but deterministic backend code must validate and execute them.

### 4. Do not treat every PDF as a database

PDF narrative content and structured tabular information require different processing strategies.

### 5. Make provider configuration independent

The application should not depend on a specific AI provider's SDK or response format throughout the codebase.

Use a provider abstraction so the application can switch models without rewriting the agent workflow.

### 6. Treat AG-UI as the interaction protocol

Do not implement a custom collection of frontend events when AG-UI already provides a standardized agent interaction model.

Use standard REST endpoints for non-agent operations.

### 7. Prioritize an end-to-end workflow

A working CSV-to-analysis-to-chart workflow is more valuable than implementing eight partially functional agents.

---

# 18. Definition of Done

The project will be considered successful when the following workflow works end to end:

1. A user opens InsightFlow AI.
2. The user uploads a CSV or connects a database.
3. The application inspects the available data.
4. The user asks a question in natural language.
5. The Supervisor delegates work through LangGraph.
6. The frontend displays real agent activity through AG-UI.
7. The SQL Analyst generates and executes a validated query where appropriate.
8. The Data Analyst performs the necessary calculations.
9. The Verification Agent checks the findings.
10. The Visualization Agent prepares a chart.
11. The Report Writer generates a clear answer.
12. The user sees the results, chart, and execution timeline.
13. The user asks a follow-up question and the conversation retains context.
14. A new conversation can retrieve previously saved user preferences.
15. The user can switch the configured AI provider or model.

The public demonstration should use synthetic business data rather than confidential customer information.

---

# 19. Official Documentation

Use these official resources during implementation. Package versions and integration APIs should be checked before writing the integration code.

| Technology | Documentation |
|---|---|
| AG-UI | https://docs.ag-ui.com/ |
| CopilotKit | https://docs.copilotkit.ai/ |
| LangGraph | https://docs.langchain.com/oss/python/langgraph/overview |
| FastAPI | https://fastapi.tiangolo.com/ |
| Supabase Storage | https://supabase.com/docs/guides/storage |
| Supabase Database | https://supabase.com/docs/guides/database |
| Resend | https://resend.com/docs |
| DuckDB | https://duckdb.org/docs/ |
| Pandas | https://pandas.pydata.org/docs/ |
| SQLAlchemy | https://docs.sqlalchemy.org/ |
| SQLGlot | https://sqlglot.com/ |
| Recharts | https://recharts.org/ |

---

# 20. Final Project Direction

InsightFlow AI will be developed as a **multi-agent AI data analyst with real-time agent interaction**, rather than a simple file-chat application.

The architecture will combine:

- LangGraph for orchestration.
- AG-UI for agent-user communication.
- CopilotKit for frontend integration.
- Python tools for deterministic data processing.
- DuckDB for uploaded structured files.
- SQLAlchemy for external database connectivity.
- Custom FastAPI auth (access + refresh tokens) with Resend for password reset.
- Supabase for PostgreSQL and private document storage.
- Persistent memory for conversational and analytical context.
- Configurable hosted AI providers to avoid depending on paid API credits.

The implementation will prioritize a complete analytical workflow, observable agent execution, and a polished frontend demonstration.

**Primary development principle:** Build a reliable end-to-end analytical experience first. Add advanced agent capabilities only after the core workflow is working.