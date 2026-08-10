# YSU Career Knowledge Agent

![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111+-009688.svg)
![MIT License](https://img.shields.io/badge/license-MIT-green.svg)

面向高校就业与课程资料的证据优先 RAG 应用。项目在 OpenAI Knowledge Retrieval
starter kit 的基础上进行二次开发，增加中文业务配置、来源权威性分级、资料生效/失效
检查、高风险问题官方来源门槛、中文界面和对应自动测试。

> `data/ysu_demo` 全部是虚构演示数据，不代表燕山大学真实政策或流程。接入真实资料时
> 必须保留来源链接、生效日期和失效日期，并遵守公开授权与隐私要求。

## 本项目的原创改动

- **来源策略**：将资料分为 `official / department / reference / community`，避免仅凭向量
  相似度把学生分享排在正式通知之前。
- **时效检查**：解析 Markdown front matter 中的 `effective_date` 与 `expires_at`，过期或
  尚未生效的资料不会进入回答上下文。
- **高风险拒答**：就业协议、解约、档案等问题必须至少检索到一条当前有效的官方来源，
  否则返回空证据，由上层提示人工确认。
- **可解释排序**：保留检索分数，并结合来源权威度生成 `policy_score`，方便审计与测试。
- **场景化体验**：提供燕大生涯智库中文界面、演示问题和本地 Qdrant 配置。
- **自动测试**：覆盖风险分类、过期来源、官方来源门槛、元数据解析和配置加载。

核心新增代码位于 `domain/source_policy.py`、`ingestion/source_metadata.py` 和
`configs/ysu-career.qdrant.yaml`。

## 架构与一次查询的流程

```mermaid
flowchart LR
    A[Markdown / PDF / DOCX] --> B[解析来源与有效期]
    B --> C[混合分块与向量化]
    C --> D[(Qdrant)]
    Q[用户问题] --> E[向量检索]
    D --> E
    E --> F[相似度过滤]
    F --> G[来源权威性与时效策略]
    G --> H{高风险问题有有效官方来源?}
    H -- 是 --> I[带引用生成答案]
    H -- 否 --> J[拒绝给出确定结论并建议人工确认]
```

这里没有为了“显得复杂”而强行加入多 Agent。这个场景的主链路是确定的摄取、检索、过滤、
生成流程，普通管道更容易测试和解释；当以后确实需要多个可中断步骤、人工审批或复杂状态恢复时，
再引入 LangGraph 等工作流框架。

## 可复现验证

| 检查项 | 命令 | 当前结果 |
| --- | --- | --- |
| 领域策略与配置 | `pytest -q tests` | 10 passed |
| 后端引用处理 | `pytest -q app/backend/tests` | 2 passed |
| 前端静态检查 | `npm run lint` | passed |
| 前端生产构建 | `npm run build` | passed |
| 前端依赖审计 | `npm audit` | 0 vulnerabilities |

GitHub Actions 会在每次提交与 Pull Request 上重复执行这些检查。演示评测集位于
`evals/datasets/ysu_career_demo.jsonl`；它用于验证数据格式和评测链路，不等同于真实业务效果。

## 燕大演示配置快速开始

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
$env:RAG_CONFIG="configs/ysu-career.qdrant.yaml"
$env:OPENAI_API_KEY="你的 API Key"
docker compose -f docker/docker-compose.qdrant.yaml up -d
rag ingest --config configs/ysu-career.qdrant.yaml
uvicorn app.backend.app.main:app --reload
```

前端在 `app/frontend` 目录执行 `npm ci` 与 `npm run dev`，然后访问
<http://localhost:5172>。运行领域测试：`pytest -q tests`。

## 上游项目与许可证

本项目基于 [openai/openai-knowledge-retrieval](https://github.com/openai/openai-knowledge-retrieval)
修改，保留原 MIT License 与版权声明。原项目提供可插拔摄取、OpenAI File Search/Qdrant、
ChatKit 和评测骨架；上述“原创改动”由本项目新增。更完整的上游使用说明保留在下文。

![Knowledge retrieval UI preview](docs/ui-preview.svg)

## Quickstart

Launch a working knowledge retrieval app in a few commands:

```bash
# 1. Backend environment
python3 -m venv .venv
source .venv/bin/activate
make dev                # or: make install

# 2. Credentials
cp .env.example .env
echo "OPENAI_API_KEY=sk-..." >> .env

# 3. Update configuration
# Edit the configuration in configs/default.openai.yaml to point to your documents.

# 4. Ingest corpus
make ingest

# 5. Run backend + frontend (in separate terminals)
make run-app-backend

# 6. Run frontend (in another terminal)
make run-app-frontend

# 7. Open <http://localhost:5172> to chat with the assistant. All answers are grounded with citations that link back to the ingested documents.

# 8. Evals: Generate synthetic data for evaluation and upload to OpenAI Evals
make eval
```

## Features

- **YAML-first configuration** – define ingestion, retrieval, and synthesis behavior without editing
  code.
- **Multiple vector stores** – ship with OpenAI File Search or go custom with a local Qdrant DB.
- **Typed pipelines** – ingestion, retrieval, and synthesis flows built with Pydantic models and
  Typer/FastAPI services.
- **ChatKit UI** – Leverage Chatkit components for interacting with the knowledge base.
- **Evaluation harness** – Generate synthetic data and run evals with OpenAI Evals or local grading.

## Repository Structure

- `cli/` – Typer CLI (`rag`) entrypoint and config parsing.
- `ingestion/` – loaders, chunkers, preprocessors, and orchestrated pipelines.
- `retrieval/` – query expansion, filtering, reranking, and response assembly.
- `stores/` – adapters for OpenAI File Search and custom vector stores (Qdrant example included).
- `app/backend/` – FastAPI application that powers the chat API.
- `app/frontend/` – Vite + React UI using Tailwind CSS and ChatKit components.
- `configs/` – starter default YAMLs you can copy and customize.
- `evals/` – evaluation harness, dataset generation, and reporters.
- `templates/` – additional templates for different vector stores, chunking strategies, and retrieval methods.
- `prompts/` – prompts for the different aspects of the knowledge retrieval workflow (query, expansion, reranking, local judging, etc.)

## Pipeline Setup
To do a more custom implementation beyond the quickstart, you can follow the steps below.

### 1. Prerequisites

- Python 3.10 or later
- Node.js 18.18 or later (for the optional web UI)
- An OpenAI API key (`OPENAI_API_KEY`) with access to File Search and Evals

### 2. Install backend dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
make dev  # or: make install
```

### 3. Configure credentials

Copy `.env.example` to `.env` and fill in the values that apply to your environment. At minimum set
`OPENAI_API_KEY`. Optional variables:

```bash
OPENAI_ORG_ID=...
OPENAI_PROJECT_ID=...
VECTOR_STORE_ID=vs_...
```

### 4. Create a configuration

Use the CLI to copy a YAML config template into `configs/` (replace `my` with a project name):

```bash
rag init --template openai > configs/my.openai.yaml
```

Templates include `openai` and `custom-qdrant`, along with different options for chunking data. Adjust `data.paths` to point at the documents you
want to ingest. Example datasets live in `data/example_data/`.

Add your config to the `RAG_CONFIG` environment variable.

### 5. (Optional) Spin up your qdrant vector store in docker

```bash
make qdrant-up
```

This will start a local Qdrant instance on port 6333.

### 6. Ingest your knowledge base

```bash
rag ingest --config configs/my.openai.yaml
```

The CLI will create or reuse a vector store, upload documents, and print the resulting
`vector_store_id`. Persist that value in your `.env`.

Optional: set `RAG_SKIP_PREFLIGHT=1` to skip preflight de-dupe listings when your org
has a large number of files. This starts uploads immediately, but can allow duplicate
uploads because de-dupe is bypassed.

### 7. Launch the experience

Start the FastAPI backend (reads `RAG_CONFIG`, defaulting to `configs/default.openai.yaml`):

```bash
make run-app-backend
```

Start the web UI in another terminal:

```bash
make run-app-frontend
```

The UI runs at <http://localhost:5172> by default and communicates with the backend at
<http://localhost:8000>.

### 8. Evaluate retrieval quality

```bash
rag eval --config configs/my.openai.yaml
```

The harness can either use an existing dataset (`evals.mode: user`) or synthesize one (`evals.mode: auto`)
When `evals.openai_evals.enabled: true`, results are mirrored to the OpenAI Evals dashboard.

## Configuration & Customization

Every aspect of the pipeline is driven by YAML. Use `rag init --template <name>` to scaffold a
config, then customize the sections described below.

### Templates

- `openai` – Default template backed by OpenAI File Search. Works out of the box with the supplied
  example dataset.
- `custom-qdrant` – Connects to a locally hosted Qdrant instance. Pair with `make qdrant-up` to start
  Docker services automatically.

Add `--chunking <strategy>` when scaffolding to pick a predefined chunking approach (see next
section).

### Chunking strategies

Chunking is controlled under `chunking` in the config:

- `recursive` – Recursively backs off from headings to paragraphs, sentences, then tokens to hit the
  target window.
- `heading` – Uses heading hierarchy (`#`, ALL CAPS, numbered headings) to keep coherent sections.
- `hybrid` – Falls back to recursive when headings are missing (default).
- `xml_aware` – Purpose-built for XML manuals; splits on semantic tags and converts tables to
  Markdown.
- `custom` – Load a custom chunker via `custom_chunker.{module_path,class_name,init_args}`.

Common parameters:

- `target_token_range: [min, max]` – Token window to aim for before chunking stops.
- `overlap_tokens` – Overlap between adjacent chunks to maintain context.
- `rules` – Strategy-specific options (heading detection hints, XML tag boundaries, etc.).

### Vector store configuration

Select your store with `vector_store.backend`:

- `openai_file_search` – Managed vector store that handles uploads, dedupe, and metadata. Configure:
  - `vector_store_name`
  - `vector_store_id` (reuse an existing store instead of creating a new one)
  - `expiry_days`, `chunking.max_chunk_size_tokens`, `chunking.chunk_overlap_tokens`
- `custom` – Bring your own implementation. The included Qdrant adapter is enabled with:

  ```yaml
  vector_store:
    backend: custom
    custom:
      kind: qdrant
      qdrant:
        url: http://localhost:6333
        collection: my_collection
        distance: cosine
        ef: 64
        m: 32
  ```

You can reference your own module by setting `custom.kind: plugin` and providing
`plugin.{module_path,class_name,init_args}`. This will allow you to supply any vector db of your choice.

### Retrieval pipeline

Four optional stages live under `query`:

- `query.expansion.enabled` – Uses an LLM to generate alternate phrasings. Configure `model`,
  `prompt_path`, `variants`, and `style`.
- `query.hyde.enabled` – Adds HyDE (Hypothetical Document Embeddings); an LLM writes a synthetic
  passage that is embedded alongside the query.
- `query.similarity_filter.enabled` – Drop results below a similarity `threshold` before reranking.
- `query.rerank.enabled` – Apply an LLM cross-encoder reranker; configure `model`, `prompt_path`,
  `max_candidates`, and `score_threshold`.

Prompts live under `prompts/expansion/`, `prompts/hyde/`, and `prompts/rerank/`. Edit those files to
change the guidance without touching code.

### Response synthesis

Under `synthesis` you can set:

- `model` – Response model (e.g., `gpt-4o-mini`, `o4-mini-high`, etc.).
- `system_prompt` – Inline string or a path to a prompt file (default lives at
  `prompts/system/assistant.md`).
- `structured_outputs` – Enable schema-based responses.
- `reasoning_effort` – Hint the model on effort (`low`, `medium`, `high`).

### Environment fallbacks

Use the `env` block to specify default values for credentials such as `OPENAI_API_KEY`,
`OPENAI_PROJECT_ID`, `VECTOR_STORE_ID`, etc. Actual environment variables override these when set.

## Frontend UI

The UI is built with Vite, React 19, Tailwind CSS, and `@openai/chatkit-react`. Helpful commands:

```bash
npm run dev      # start dev server with hot reload
npm run build    # create production bundle
npm run preview  # preview the production build locally
npm run lint     # eslint + typescript checks
```


## Evaluations & OpenAI Evals

The evaluation harness supports both local grading and hosted OpenAI Evals.

### Auto-generated datasets

Set `evals.mode: auto` to synthesize evaluation data from your corpus. The harness:

1. Samples ingested chunks.
2. Asks an LLM to create realistic user questions.
3. Stores the dataset under `evals/datasets/` (JSONL format).

Re-run the command to expand coverage or refresh stale questions.

### Curated datasets

Switch to `evals.mode: user` and provide `evals.dataset_path`. Each JSONL record should include:

- `id` – unique identifier.
- `question` – the user query.
- `citation_text` – supporting passage used for groundedness.
- `correct_answer`: ideal answer used for EM/F1 scoring (required)
- Metadata (e.g., `source_id`, `page`, `char_start`, `char_end`, `difficulty`, `tags`).

See `evals/datasets/schema.py` for the full schema; the CLI validates these fields before each run and canonicalizes answers internally for consistent scoring.

### Mirroring to OpenAI Evals

Keep `evals.openai_evals.enabled: true` to sync local runs to the hosted platform. Configure:

- `graders` – choose groundedness, relevance, or custom rubrics.
- `run_name` – friendly label for dashboards.
- `organization_id` / `project_id` – override defaults when needed.

Results are printed locally and reports are written to `evals/reports/` (Markdown, HTML, and any OpenAI Evals link stubs).

## Contributing

We welcome community contributions! Please read [`CONTRIBUTING.md`](CONTRIBUTING.md) for guidance on
how to file issues, propose changes, and follow our coding standards.

## Security

If you believe you have discovered a vulnerability, please refer to [`SECURITY.md`](SECURITY.md) for
responsible disclosure instructions. Do not open a public issue for security reports.

## License

This project is licensed under the [MIT License](LICENSE).

## Acknowledgements

- [FastAPI](https://fastapi.tiangolo.com/) for the backend framework.
- [ChatKit](https://github.com/openai/chatgpt-retrieval-plugin) components for the chat UI.
- [Lucide](https://lucide.dev/) icons (MIT licensed).
- [Tailwind CSS](https://tailwindcss.com/) utilities for styling.
