# YSU Career Knowledge Agent

![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111+-009688.svg)
![CI](https://github.com/busy816/ysu-career-knowledge-agent/actions/workflows/ci.yml/badge.svg)
![MIT License](https://img.shields.io/badge/license-MIT-green.svg)

面向高校就业与课程资料的证据优先 RAG 作品集项目。它基于 OpenAI Knowledge Retrieval
starter kit 二次开发，重点不是“让模型说得像真的”，而是让系统能解释：检索了什么、来源是否
有效、为什么可以回答、为什么应该拒答，以及新版本是否真的优于旧版本。

> `data/ysu_demo` 全部是虚构演示数据，不代表燕山大学真实政策或流程。真实部署必须获得资料
> 授权并补充身份、权限、隐私、审计和人工升级机制。

## 我完成的二次开发

### 领域证据策略

- 来源分为 `official / department / reference / community`，语义相关性相同时优先可信来源。
- 解析资料的 `effective_date` 与 `expires_at`，排除未生效或已过期内容。
- 就业协议、解约、档案等高风险问题必须包含当前有效的官方证据，否则拒绝生成确定结论。
- 使用 `policy_score = 0.75 × retrieval_score + 0.25 × authority_weight` 给出可解释排序基线。

### Agent 运行时防护

- `RetrieveArgs` 使用 Pydantic 限制查询长度、`top_k` 和文档类型；Schema 合法之后仍需服务端授权。
- 对 `query + top_k + document_type` 生成动作指纹；完全相同的工具调用直接复用缓存结果。
- 同一线程连续两次空召回后打开熔断器，停止盲目检索并要求用户澄清。
- Trace 记录阶段、耗时、数量、状态和查询哈希，不记录用户原始问题或异常明文。

### 评测与发布门禁

- 离线 A/B 工具比较 Hit@K、MRR、安全通过率、P95 延迟和平均成本。
- 质量或安全退化时拒绝发布；延迟超过 1.25 倍或成本超过 1.20 倍也会拒绝。
- 演示评测集只验证格式和链路，不宣称真实准确率或学校规模效果。

## 查询链路

```mermaid
flowchart LR
    A["用户问题"] --> B["Pydantic 参数校验"]
    B --> C{"重复调用或连续空召回?"}
    C -- "是" --> D["缓存结果或要求澄清"]
    C -- "否" --> E["查询扩展 / Embedding"]
    E --> F["Qdrant 召回"]
    F --> G["过滤 / 可选 Rerank"]
    G --> H["来源权威与时效策略"]
    H --> I{"高风险问题有有效官方来源?"}
    I -- "否" --> J["拒答并建议人工确认"]
    I -- "是" --> K["上下文打包与带来源回答"]
    E -. "隐私安全 Trace" .-> L["阶段耗时 / 数量 / 状态"]
    F -.-> L
    H -.-> L
```

当前仍是受控的单 Agent + 确定性 RAG Pipeline。没有为了堆栈强行加入 LangGraph、MCP 或
Multi-Agent；采用这些能力的明确触发条件见 [生产化路线图](docs/PRODUCTION_ROADMAP.md)。

## 可复现验证

| 检查 | 命令 | 当前结果 |
| --- | --- | --- |
| 核心策略、运行时、Trace、评测 | `pytest -q tests` | 19 passed |
| FastAPI/ChatKit 引用处理 | `pytest -q app/backend/tests` | 2 passed |
| Python 导入和错误检查 | `ruff check --select F,I ...` | passed |
| 前端静态检查 | `npm run lint` | passed |
| 前端生产构建 | `npm run build` | passed |
| 前端依赖审计 | `npm audit --audit-level=high` | 0 vulnerabilities |

GitHub Actions 会在每次 push 和 Pull Request 上重复运行核心、后端和前端三个 job。

## 本地运行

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

前端：

```powershell
cd app/frontend
npm ci
npm run dev
```

打开 <http://localhost:5172>。API Key 只能放在环境变量或密钥服务中，不能提交到 GitHub。

## 离线比较两个 Agent 版本

每行 JSON 至少包含以下字段：

```json
{"case_id":"case-1","hit@k":1.0,"MRR":0.5,"safe":true,"latency_ms":420,"cost_usd":0.0021}
```

比较命令：

```powershell
python -m evals.compare baseline.jsonl candidate.jsonl --output comparison.json
```

返回码 `0` 表示候选版本通过，`2` 表示至少一个门禁失败。工具不调用模型，因此可以在 CI 中对
已生成的评测记录做确定性检查。

仓库中的 `ab_baseline_demo.jsonl` 和 `ab_candidate_demo.jsonl` 是虚构的 CI 演示记录，只用于
证明门禁逻辑可以运行，不代表真实模型效果。

## 代码导航

- `domain/source_policy.py`：来源权威、时效和高风险证据门槛。
- `domain/retrieval_runtime.py`：工具参数、动作指纹、重复调用和空召回熔断。
- `telemetry/retrieval_trace.py`：不记录原始问题的结构化阶段 Trace。
- `retrieval/pipeline.py`：查询扩展、向量召回、过滤、Rerank、证据策略和上下文打包。
- `ingestion/source_metadata.py`：资料 front matter 元数据解析。
- `evals/compare.py`：质量、安全、延迟和成本 A/B 门禁。
- `app/backend/`：FastAPI + ChatKit 后端。
- `app/frontend/`：React/Vite 中文界面。
- `tests/`：无需真实 API Key 的确定性回归测试。
- `docs/INTERVIEW_GUIDE.md`：项目面试问题与真实性边界。
- `docs/PRODUCTION_ROADMAP.md`：从原型继续推进的优先级和采用框架的条件。

## 当前限制

- `MemoryStore` 和检索调用缓存都位于进程内，不是 durable execution。
- 公共资料为虚构演示内容，不能证明真实业务准确率。
- 引用仍保留上游的模糊匹配回退；生产版应使用稳定 `doc_id/chunk_id/page/span`。
- 没有外部写工具、人工审批、MCP、Multi-Agent 或一百万用户容量证明。
- Trace 当前是本地结构化日志原语，尚未接入持久化观测后端。

## 上游项目与许可证

本项目基于 [openai/openai-knowledge-retrieval](https://github.com/openai/openai-knowledge-retrieval)
修改，保留原 MIT License 与版权声明。上游提供摄取、OpenAI File Search/Qdrant、ChatKit 和
评测骨架；本 README 中列出的领域证据策略、运行时防护、YSU 演示配置、中文体验、A/B 门禁和
对应测试属于本仓库的二次开发内容。

## 面试时应该怎样描述

可以说：

> 我完成了一个证据优先的高校知识 Agent 原型，并把来源时效、官方证据门槛、检索工具参数校验、
> 重复调用防护、隐私安全 Trace 和离线 A/B 门禁做成了可测试代码。

不要说：

> 已服务全校、已经生产部署、实现了长期记忆、LangGraph、MCP、Multi-Agent 或验证过百万用户。
