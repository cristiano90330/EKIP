# EKIP · Enterprise Knowledge Q&A

[English](README.md) | [简体中文](README.zh-CN.md)

<a id="intro"></a>

EKIP turns policies, manuals, and project documents into searchable knowledge bases. Users can ask questions across the material they are authorized to read and open the original passages cited in each answer. Traces show how the system retrieved, reviewed, and used evidence.

**Vue 3 · Spring Boot · FastAPI · PostgreSQL / pgvector**

[Quick start](#quickstart) · [Repository layout](#repository-layout) · [Local configuration and secrets](docs/local-configuration.md) · [Architecture](#architecture) · [Documentation](#docs)

<a id="showcase"></a>

## Core features

- **Document ingestion.** Create and share knowledge bases, upload PDF, Office, or Markdown files, track parsing, and inspect document chunks. Scanned PDFs support OCR. Ingestion tasks can be cancelled and retried.
- **RAG with citations.** Hybrid vector and keyword search is scoped to knowledge bases the user can read, with optional reranking. Answers use evidence that passes review, and the system reports insufficient evidence. Both the fixed and LangChain pipelines support SSE. LangChain can stream provisional text before the final answer and citations are confirmed.
- **Agent tool calling.** Agents can search and read authorized documents. The UI shows tool activity and sources. Server-side sessions and user-approved long-term memory are supported.

Chat, embedding, and reranking can use separate local or hosted models. The Trace page shows stage timings, the retrieval strategy used, and evidence decisions. See the [documentation index](docs/README.md) for model configuration and module details.

## Screenshots

| Libraries and documents | RAG answers and citations | Agent tool calls |
| --- | --- | --- |
| [![Library and upload screen](docs/images/readme/library.png)](docs/images/readme/library.png) | [![RAG answer and cited passage](docs/images/readme/rag.jpg)](docs/images/readme/rag.jpg) | [![Agent tools and sources](docs/images/readme/agent.png)](docs/images/readme/agent.png) |

The center screenshot uses synthetic documents and a real model call. The other two use frontend mock data to show the workflow.

<a id="quickstart"></a>

## Quick start

### Preview the UI

Install Node.js 20+ and run these commands in PowerShell from the repository root.

```powershell
cd frontend
npm ci
$env:VITE_USE_MOCK = 'true'
npm run dev -- --host 127.0.0.1
```

Open the [local console](http://127.0.0.1:5173/login) and sign in with the sample username `demo_user` and password `Demo123456`. The preview uses frontend sample data and requires no backend. To switch to real services, stop Vite, run `Remove-Item Env:VITE_USE_MOCK` in the same terminal, and restart Vite.

### First deployment

Install Docker Compose and Node.js, and make a model service available. Start with [environment and configuration](#1-environment-and-configuration). Configure `.env`, start the Java and AI services, set the PostgreSQL read-only role password, and then start the frontend. After signing in, check the intended use and availability of chat, embedding, and reranking in [model management](docs/model-management.md#8-当前开发版本配置).

<a id="local-demo"></a>

### Run the local demo

Reuse your root `.env`, account, and knowledge base. The usual demo runs `fixed / hybrid-rerank / support` with the deployment defaults for Qwen3 4B (8K), Embedding 0.6B, and Reranker 0.6B.

Run the following in PowerShell from the repository root.

```powershell
& .\scripts\start-demo.ps1
```

On first use, point `-RerankerModelPath` or the PowerShell variable `EKIP_RERANKER_MODEL_PATH` at the GGUF file. Otherwise, the script looks for a previous reranker launch record, then searches `OLLAMA_MODELS` or the repository's `models/` folder for `qwen3-reranker-0.6b-q8_0.gguf`. Set `OLLAMA_MODELS` to use a custom Ollama model directory.

The script starts or reuses Docker Desktop, Ollama, a local reranker, the Compose services, and Vite. It checks the Ollama models, probes reranking with the Compose credential, and verifies the frontend proxies to Java and AI. When it prints `Ready`, open the [local console](http://127.0.0.1:5173/login) and follow the [five-question demo](scripts/context-capacity-demo/README.md).

The daily launcher reuses the Java and AI images. After changing either service, run `& .\scripts\start-demo.ps1 -Build`. Vite loads the frontend from the working tree. The launcher writes Ollama and Vite logs to `logs/local-development/`.

For a first install or a new machine, follow the setup below.

### 1. Environment and configuration

You need Docker with Docker Compose, Node.js (20+ recommended) with npm, and a reachable model service. For local models, make Ollama or its equivalent reachable from the AI container. Run the PowerShell commands from the repository root. If a `.env` already exists, review it and skip the copy.

```powershell
Copy-Item .env.example .env
```

Set the required values in `.env`.

| Variable | Configuration |
| --- | --- |
| `JWT_SECRET` | Independent random secret of at least 32 UTF-8 bytes. Generate one with `openssl rand -base64 48`. |
| `INTERNAL_API_TOKEN` | Internal token shared by Java and Python. Generate one with `openssl rand -hex 32`. |
| `PG_READONLY_USER` | Use `rag_readonly`, created by migrations. |
| `PG_READONLY_PASSWORD` | Generate a separate password for the read-only role and set the same password in PostgreSQL. |
| `MODEL_CONFIG_ENCRYPTION_KEY` | Required to save model API keys. Use a separate, random 32-byte value encoded as Base64 and inject it into Java only. |

Git ignores `.env`. See [`.env.example`](.env.example) for the full configuration and loading rules. Compose passes only the variables it references explicitly.

For account administration, set `EKIP_ACCOUNT_ADMIN_USERNAME` to an enabled, registered user in the root `.env`, then rebuild and start the backend. That user can enable or disable other accounts under Settings → Account management. Register the account before setting the variable because public registration reserves the configured name. Disabling an account invalidates existing access and refresh tokens. A re-enabled user must sign in again.

### 2. Choose model services

Register models for chat, embedding, and reranking separately from the model management page. EKIP supports OpenAI-compatible chat and embeddings, Cohere-compatible reranking, and native Alibaba Cloud Model Studio reranking. Local Ollama also uses a compatible API. Services can start before all models are loaded.

For Ollama, use the OpenAI-compatible protocol and a `/v1` URL. With Docker Desktop, the AI container can reach a host service at `http://host.docker.internal:11434/v1`. Vector indexes have explicit 1024- or 2560-dimensional spaces, and existing vectors stay with their original model. Whether 8 GB of VRAM is enough depends on quantization, context length, KV cache, and resident models. The default local resource group allows one concurrent call. You can split the three model roles across services.

The lightweight local demo uses 4B chat, 0.6B embeddings, and 0.6B reranking. Ollama serves chat and embeddings. Host-side llama.cpp exposes the Cohere-compatible reranker. The `support` policy checks scope against the document text and gives detailed rules precedence over general policies when numbers conflict. See the [model guide](docs/model-management.md) for configuration.

### 3. Start the backend and AI services

```powershell
docker compose up -d --build backend minio-init
```

This starts six services including PostgreSQL, Redis, MinIO, bucket initialization, AI, and the Java backend. External tracing is optional. **Start the Vue frontend separately in step 4.** The first build downloads images and dependencies.

At startup, Flyway creates the tables and configures limited permissions for `rag_readonly`. Wait for migration to finish and open PostgreSQL.

```powershell
docker compose exec postgres psql -U postgres -d knowledge
```

In `psql`, set the role password to the value of `PG_READONLY_PASSWORD` in `.env`.

```text
\password rag_readonly
\q
```

Flyway V5 leaves the role password unset or unchanged. Check it on existing databases as well. AI dependency readiness updates once the credentials work.

<details>
<summary><b>Enable the full observability stack</b></summary>

Product traces, metrics, and stage logs are enabled by default. External trace exports are opt-in. For the Collector, ClickHouse, and Langfuse Web and Worker, configure the keys and separate database described in the [observability guide](docs/observability.md), then include the optional Compose file.

```powershell
docker compose -f docker-compose.yml -f docker-compose.observability.yml up -d --build
```

The combined configuration defines 10 services. Existing observability data and containers are preserved when switching Compose files.

</details>

### 4. Start the frontend

Run these commands in a terminal with mock mode off.

```powershell
cd frontend
npm ci
npm run dev -- --host 127.0.0.1
```

Open the [sign-in page](http://127.0.0.1:5173/login). The frontend uses the live APIs by default. Leave `VITE_USE_MOCK` unset or set it to `false`.

### 5. Create the first account

Open registration from the sign-in page and enter a username and a 6–20 character password twice. After registration, the sign-in page retains the username.

To register a local demo account via the API, run the following.

```powershell
$body = @{ username = 'demo_user'; password = 'Demo123456'; email = 'demo@example.test' } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8080/user/register' -ContentType 'application/json' -Body $body
```

These credentials are for a local demo. Use your own username and a 6–20 character password. Skip this step if you already have an account.

After signing in, register and preview models, save credentials separately, explicitly test capabilities, and select the intended model roles. New libraries use the creator's default embedding candidate. To switch an existing library, the creator starts an explicit rebuild during a read-only maintenance window and resumes writes after the shadow index has been built successfully. Live connectivity tests may use provider quota. Preview runs without calling the model. See the [current configuration guide](docs/model-management.md#8-当前开发版本配置).

| Service | Default address | Purpose |
| --- | --- | --- |
| Web console | `http://127.0.0.1:5173` | Libraries, documents, QA, and observability |
| Java API | `http://127.0.0.1:8080` | Authentication, business logic, and public endpoints |
| Python AI | `http://127.0.0.1:8000` | Internal AI endpoints. Business requests require the internal token. |
| MinIO console | `http://127.0.0.1:9001` | Object storage administration |
| Langfuse (full stack) | `http://127.0.0.1:3000` | Model call tracing |

### 6. Try ingestion and retrieval

**Sign in → Create a knowledge base → Upload a document → Wait for parsing → Ask a question and inspect the sources → Open Trace and service status.**

Try uploading [`ai/enterprise_docs/employee_handbook.pdf`](ai/enterprise_docs/employee_handbook.pdf) as a synthetic demo document and asking “How many working days in advance should I request annual leave?” in Chinese (“年假需要提前几个工作日申请？”). Before configuring production thresholds, check the source material and evidence admission messages. Validate the evidence policy separately before relying on full answer generation.

AI `/health` reports process liveness. Use `/ready` with the internal token and the frontend status page to check dependencies and capability readiness. Answer quality and service-level targets require separate end-to-end validation.

<a id="architecture"></a>

## Architecture

```mermaid
flowchart LR
    UI["Vue 3 console"] --> JAVA["Spring Boot<br/>Authentication · Authorization · Libraries · Documents · Sessions"]
    CLIENT["MCP client"] --> JAVA
    JAVA -->|"Internal token · HTTP"| AI["FastAPI<br/>Parsing · Retrieval · Evidence review · Generation"]
    JAVA -->|"Business and chunk writes"| PG[("PostgreSQL 17 + pgvector")]
    AI -->|"Read-only retrieval"| PG
    JAVA --> REDIS[("Redis")]
    JAVA --> MINIO[("MinIO")]
    AI -->|"Read documents"| MINIO
    AI --> MODEL["Deployment-default or user-configured model services"]
    AI -. "Optional OTLP export" .-> OTEL["OTel Collector"]
    OTEL -.-> LF["Langfuse<br/>Optional full observability stack"]
```

| Component | Responsibilities |
| --- | --- |
| Vue 3 frontend | Libraries, documents, QA, traces, metrics, and service status. Uses a proxy to reach the backend. |
| Java backend | Authentication, library access, upload and task management, transactional ingestion, sessions, Agent, and MCP |
| Python AI service | Parsing, chunking, embeddings, read-only retrieval, RAG orchestration, evidence review, and model governance |

**Ingestion.** Java checks permissions and uploads the file to MinIO, creates the document record and background task, calls Python to parse and split the document, and calls the embedding service before replacing chunks in a transaction. Business and chunk tables share a database managed by Flyway.

**Question answering.** Java resolves the authorized scope and calls Python at `/rag/query` or `/rag/query/stream`. Python handles rewriting, retrieval, fusion, reranking, evidence admission, optional post-processing, and generation. Java forwards stages, answers, sources, and Trace information. Python reads through a dedicated read-only role, and internal endpoints require `X-Internal-Token`.

### Retrieval strategies and optional processing

| `retrieval.version` | Behavior |
| --- | --- |
| `baseline` | Vector retrieval |
| `hybrid` | Vector and jieba keyword retrieval with RRF fusion |
| `hybrid-rerank` | Hybrid retrieval and reranking |
| `hybrid-rerank-rewrite` (default) | Query rewriting, hybrid retrieval, and reranking |

`pipelineEngine=fixed|langchain` is selected separately from the retrieval strategy. Both engines use the same query budgets, concurrency admission, authorization scope, evidence policies, and model governance.

MMR deduplication, extractive compression, and small-to-big parent-chunk expansion are opt-in. Compression supports `none` and `extractive`. Parent expansion requires re-ingestion after it is enabled. Evaluate their effect on quality for the intended use case.

### Technology stack

| Layer | Technology |
| --- | --- |
| Frontend | Vue 3, TypeScript, Vite, Pinia, TDesign |
| Backend | Java 17, Spring Boot 3.5, Spring Security, MyBatis-Plus, Flyway |
| AI | Python 3.10, FastAPI, LangChain Core, OpenAI-compatible model clients |
| Database and retrieval | PostgreSQL 17, pgvector, separate `halfvec(1024/2560)` tables with HNSW, and GIN full-text indexes |
| Cache and object storage | Redis, MinIO |
| Models | Per-user chat, embedding, and reranking configuration, four local and hosted protocols, execution through internal snapshots |
| Observability | Actuator, Prometheus metrics, OpenTelemetry, self-hosted Langfuse |

<a id="docs"></a>

## Documentation

| Topic | Where to start |
| --- | --- |
| Frontend console, screens, and deployment | [Frontend guide](frontend/README.md) |
| Backend and API | [Backend guide](knowledge-platform/README.md) |
| AI service, models, and reranking | [AI service guide](ai/README.md) |
| Models, credentials, and existing indexes | [Model management](docs/model-management.md) |
| Documentation | [Documentation index](docs/README.md) |
| Working on the codebase | [Repository guidance](AGENTS.md) · [Source map](docs/architecture/modules/README.md) |
| Architecture and decisions | [Components and calls](#architecture) · [Architecture simplification](docs/architecture/2026-11-03-refactoring-decision.md) |
| Ingestion task state diagram | [Document lifecycle](docs/architecture/ekip-document-lifecycle.html) |
| Tests and failure scenarios | [Test index](tests/README.md) · [Two-pipeline validation](scripts/rag-pipeline-validation/README.md) |

<a id="development"></a>

## Development

<a id="repository-layout"></a>

### Repository layout

| Directory | Responsibility | Entry points |
| --- | --- | --- |
| [`frontend/`](frontend/) | Vue console, interactions, and API calls | [Guide](frontend/README.md) · [Routes](frontend/src/router/index.ts) |
| [`knowledge-platform/`](knowledge-platform/) | Java backend, authorization, document tasks, sessions, and Agent tools | [Guide](knowledge-platform/README.md) · [Application](knowledge-platform/src/main/java/com/pony/knowledge/KnowledgeApplication.java) · [Migrations](knowledge-platform/src/main/resources/db/migration/) |
| [`ai/`](ai/) | Parsing, chunking, retrieval, and model calls | [Guide](ai/README.md) · [FastAPI application](ai/app/main.py) |
| [`scripts/`](scripts/) | Local demo launcher, deployment checks, and diagnostics | [Script index](scripts/README.md) |
| [`tests/`](tests/) | Cross-service regression tests and shared fixtures | [Test index](tests/README.md) |
| [`docker/`](docker/) | Container infrastructure, including external trace collection | [Deployment files](docker/README.md) |
| [`docs/`](docs/) | User guides, architecture, and service contracts | [Index](docs/README.md) · [Source map](docs/architecture/modules/README.md) |

### Root files

| File | Purpose |
| --- | --- |
| [`README.md`](README.md) · [`README.zh-CN.md`](README.zh-CN.md) | English and Chinese project overviews, setup, and development |
| [`AGENTS.md`](AGENTS.md) · [`CLAUDE.md`](CLAUDE.md) | Guidance for tools that inspect and modify the code |
| [`docker-compose.yml`](docker-compose.yml) | Java, AI, PostgreSQL, Redis, MinIO, and related dependencies |
| [`docker-compose.observability.yml`](docker-compose.observability.yml) · [`docker-compose.dev-test.yml`](docker-compose.dev-test.yml) | Optional external tracing or RAG connectivity testing |
| [`.env.example`](.env.example) | Shareable deployment configuration template |
| [`.gitignore`](.gitignore) · [`.dockerignore`](.dockerignore) | Git tracking and Docker build context exclusions |

Git ignores `logs/` for runtime and diagnostic output, `tmp/` for temporary files, and `models/` for local weights. The [local configuration guide](docs/local-configuration.md) covers the location and loading order of configuration files, secrets, and model credentials.

### Develop and check locally

Use Java 17 and Maven, Python 3.10, and the frontend dependencies. See each service guide for separate startup instructions. Run Python from the repository root so that `ai.app.*` imports resolve, and set `PYTHONUTF8=1` in Windows terminals.

```powershell
# Java: compile and select tests for the affected area
mvn -f knowledge-platform/pom.xml compile
mvn -f knowledge-platform/pom.xml '-Dtest=RagServiceAskTest,PythonRagPipelineTest' test

# Python: targeted RAG authorization regression
$env:PYTHONUTF8 = '1'
python -m pytest ai/tests/test_rag_retrieval_authz.py

# Frontend: type-check and build (run from frontend/)
npm run typecheck
npm run build
```

Some integration and E2E tests need live PostgreSQL, Redis, MinIO, or model services. See the [test index](tests/README.md) for prerequisites.

### Deployment and troubleshooting

- **Source updates.** Rebuild the local backend and AI images after changes with `docker compose up -d --build backend ai`.
- **Frontend hosting.** Compose leaves the frontend to a separate host. Configure SPA routing fallback and proxies for `/api` and `/ai`. See [frontend deployment](frontend/README.md#构建与部署).
- **Redis.** Multi-turn RAG sessions and Agent memory require Redis. In-memory substitutes are limited to tests.
- **Proxy and authentication.** Configure trusted reverse proxies to forward `X-Forwarded-For` for per-client IP rate limiting. After rotating `JWT_SECRET`, restart the backend. Existing access tokens become invalid.
- **Ports.** The standard ports are 5432, 6379, 8000, 8080, and 9000–9001. On Windows, check for reserved ports with `netsh int ipv4 show excludedportrange protocol=tcp`. Keep host and container bindings distinct.
- **Deployment scope.** See [document tasks](docs/architecture/modules/tasks.md) for multi-instance lease recovery and SSE broadcasts. Replace the Compose storage credentials and access settings for production deployments.
- **Orphaned objects.** MinIO orphan reclamation is off by default. `STORAGE_RECLAIM_MODE=dry-run` applies the configured grace period and logs the objects it would reclaim. See the [backend guide](knowledge-platform/README.md).

<a id="validation"></a>

## Validation status

Targeted local runs cover ingestion, cited answers, and Agent retrieval. Broader quality, failure, and capacity validation is still in progress. See the [test index](tests/README.md). Both README versions link to the same [five-question evaluation summary](scripts/context-capacity-demo/evaluation-report.md).
