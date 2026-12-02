
# QueryLens

**Understand. Analyze. Optimize.**

QueryLens is an interactive PostgreSQL query analysis and optimization platform that helps developers understand SQL execution plans, identify performance bottlenecks, discover indexing opportunities, and compare query performance strategies.

It combines a Python-based analysis engine with an interactive Next.js dashboard to make database query optimization easier to understand and act upon.

---

## Overview

Writing SQL queries is only one part of building performant applications. Understanding how PostgreSQL executes those queries is equally important.

A query that looks simple can trigger expensive sequential scans, inefficient filtering, or unnecessary database operations.

QueryLens addresses this problem by analyzing PostgreSQL execution plans and presenting actionable insights through an interactive interface.

Instead of simply displaying raw execution-plan output, QueryLens translates database information into understandable visualizations, performance findings, and optimization recommendations.

## Features

### 1. SQL Query Analysis

- Parse and validate SQL queries using SQLGlot.
- Analyze PostgreSQL execution plans.
- Identify sequential scans, index scans, and other plan operations.
- Extract estimated costs and row counts.
- Detect potential performance bottlenecks.

### 2. Interactive Execution Plan Visualization

- Visualize PostgreSQL execution plans as interactive node graphs.
- Explore relationships between execution-plan operations.
- Inspect individual nodes for additional information.
- Distinguish scan operations through color-coded visualization.

### 3. Index Advisor

- Analyze query filtering conditions.
- Identify potential indexing opportunities.
- Generate actionable index recommendations.
- Highlight opportunities to improve query access patterns.

### 4. Performance Analysis

- Analyze execution-plan characteristics.
- Identify potentially expensive operations.
- Evaluate filtering and table statistics.
- Generate performance findings and optimization suggestions.

### 5. Query Comparison

- Compare execution plans for two SQL queries.
- Identify changes in scan operations.
- Compare estimated costs and row counts.
- Calculate estimated planner-cost reduction.
- Highlight whether the modified query has a lower estimated planner cost.

### 6. Query Benchmarking

- Run repeated benchmarks with configurable repetitions.
- Compare benchmark measurements.
- Calculate median execution time.
- Display planning and buffer-related metrics where available.

### 7. Query History

- Maintain a history of analyzed queries.
- Persist history using browser local storage.
- Search and filter previous analyses.
- Reload previously analyzed queries.

### 8. Analytics Dashboard

- View total query analyses.
- Monitor average estimated query cost.
- Explore scan-type distribution.
- View estimated query-cost trends.
- Review recent query activity.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | Next.js, React, TypeScript |
| Styling | Tailwind CSS |
| Execution Plan Visualization | React Flow (@xyflow/react) |
| Charts | Recharts |
| Backend | Python, FastAPI |
| SQL Parsing | SQLGlot |
| Database | PostgreSQL |
| Database Connectivity | Psycopg |
| Testing | Pytest, HTTPX |

---

## Architecture

QueryLens follows a modular architecture that separates the frontend, API layer, database connectivity, and analysis services.

```text
                    QueryLens
                        |
          +-------------+-------------+
          |                           |
      Frontend                    Backend
          |                           |
    Next.js / React               FastAPI
          |                           |
    Dashboard UI              API Endpoints
          |                           |
    +-----+------+             +------+------+
    |     |      |             |      |      |
  Query Charts History       SQL   Analysis Benchmark
  Editor                      Parser Services Services
                                  |
                            PostgreSQL
                                  |
                         Execution Plans
```

### Backend Modules

| Module | Responsibility |
|---|---|
| `sql_parser.py` | SQL parsing and validation |
| `plan_analyzer.py` | Execution-plan analysis |
| `explain_analyzer.py` | EXPLAIN output analysis |
| `performance_analyzer.py` | Performance findings |
| `index_advisor.py` | Index recommendations |
| `recommendation_engine.py` | Optimization recommendations |
| `plan_comparator.py` | Before-and-after plan comparison |
| `benchmark_service.py` | Query benchmarking |
| `table_statistics.py` | Table statistics analysis |

---

## API Endpoints

The backend exposes REST APIs through FastAPI.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Backend health check |
| GET | `/api/v1/database/health` | Database connectivity check |
| POST | `/api/v1/queries/validate` | Validate SQL queries |
| POST | `/api/v1/queries/explain` | Analyze PostgreSQL execution plans |
| POST | `/api/v1/queries/benchmark` | Benchmark SQL queries |
| POST | `/api/v1/queries/compare` | Compare two execution plans |

Interactive API documentation is available at:

`http://127.0.0.1:8000/docs`

---

## Example: Before-and-After Optimization

QueryLens was tested using a PostgreSQL demonstration dataset containing 20,000 customer records.

**Before optimization**

```sql
SELECT *
FROM public.querylens_demo_customers
WHERE status = 'regular';
```

PostgreSQL selected a Sequential Scan because most records matched the filter.

**After optimization**

```sql
SELECT *
FROM public.querylens_demo_customers
WHERE status = 'rare';
```

An index was created on the `status` column, allowing PostgreSQL to use an Index Scan for the selective filter.

| Metric | Before | After |
|---|---:|---:|
| Scan Type | Sequential Scan | Index Scan |
| Estimated Total Cost | 398.00 | 8.95 |
| Estimated Rows | 19,980 | 20 |

**Estimated planner-cost reduction: 97.75%**

This represents a reduction in PostgreSQL's estimated planner cost, not a measured 97.75% reduction in actual execution time.

---

## Security Considerations

QueryLens incorporates database access restrictions and query validation to reduce the risks associated with SQL analysis.

Security measures include:

- SQL parsing and validation before analysis.
- A dedicated restricted PostgreSQL reader role.
- No superuser, database creation, or role creation privileges for the reader.
- Read-only transactions for analysis connections.
- Default read-only transaction settings.
- Statement, lock, and idle-transaction timeouts.
- Restricted database permissions.
- Benchmark query validation and execution safeguards.

**Important:** PostgreSQL `EXPLAIN ANALYZE` executes the query being analyzed. Read-only transactions do not make every possible query safe to execute. QueryLens therefore distinguishes plan inspection from actual query execution and uses additional safeguards for benchmarking.

Never expose database credentials or commit `.env` files to version control.

---

## Getting Started

### Prerequisites

- Python
- Node.js and npm
- PostgreSQL
- Git

### 1. Clone the repository

```bash
git clone https://github.com/dishitasharma/QueryLens.git
cd QueryLens
```

### 2. Configure the backend

```powershell
cd backend

python -m venv .venv

.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Configure your environment variables using the root `.env.example` file.

Create the PostgreSQL database and configure the required database credentials and restricted reader role.

### 3. Start the backend

From the `backend` directory:

```powershell
uvicorn app.main:app --reload
```

Backend URL:

`http://127.0.0.1:8000`

### 4. Start the frontend

Open a second terminal:

```powershell
cd frontend

npm install

npm run dev
```

Frontend URL:

`http://localhost:3000`

### 5. Run backend tests

From the `backend` directory:

```powershell
python -m pytest -q
```

---

## Project Structure

```text
QueryLens/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── database.py
│   │   └── main.py
│   │
│   ├── tests/
│   ├── requirements.txt
│   └── pytest.ini
│
├── frontend/
│   └── app/
│       └── components/
│
├── docs/
│   └── architecture.md
│
├── .env.example
├── .gitignore
└── README.md
```

---

## Testing

The backend includes automated tests covering:

- SQL parsing and validation
- Execution-plan analysis
- Performance analysis
- Index recommendations
- Plan comparison
- Benchmarking
- Table statistics
- API routes

Latest verified backend test result:

```text
164 passed
```

---

## Future Enhancements

- AI-assisted SQL optimization explanations.
- More advanced index recommendations.
- Historical benchmark analytics.
- Support for additional query patterns.
- Enhanced database performance insights.
- Deployment and CI/CD integration.

---

## Author

**Dishita Sharma**

Computer Science Engineering Student | Backend Development | Full-Stack Development

GitHub: [@dishitasharma](https://github.com/dishitasharma)

---

*QueryLens — Making PostgreSQL query optimization understandable, visual, and actionable.*
