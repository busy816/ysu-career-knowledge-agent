# Production roadmap derived from the 140-question interview review

This roadmap separates repository evidence from interview-only design ideas. It does not claim
production traffic, real Yanshan University authorization, or capabilities that are not in code.

## Implemented in the runtime-safety milestone

- Strict `RetrieveArgs` validation: normalized query, 500-character limit, bounded `top_k`, and an
  explicit document type allow-list.
- Runtime duplicate-call protection: a canonical action fingerprint returns the cached result instead
  of repeating the same retrieval.
- Empty-result circuit breaker: two consecutive empty searches in one thread stop further blind
  retrieval and instruct the Agent to clarify.
- Privacy-aware retrieval traces: each stage records a trace ID, query hash, duration, item count,
  status, and error type without logging the user's raw question or exception message.
- Offline A/B release gate: compares Hit@K, MRR, safety pass rate, P95 latency, and mean cost. A
  candidate is rejected when quality or safety regresses or latency/cost exceeds the configured budget.
- Correct UTF-8 Chinese policy terms and system instructions, protected by regression tests.

## Next milestone: persistent, recoverable runs

1. Replace `MemoryStore` and the in-process retrieval cache with PostgreSQL/Redis implementations.
2. Persist `run_id`, current state, tool-call IDs, completed actions, prompt/model versions, and pending
   approvals after every state transition.
3. Add idempotency keys before introducing any external write tool.
4. Add a resume endpoint and test a crash between an external success and local checkpoint write.

Why it is not implemented now: the current product is a short, read-only knowledge query. Durable
execution becomes valuable when the scope expands to long-running job-search workflows or approval.

## Following milestone: citation and evaluation quality

1. Replace fuzzy citation fallback with stable `doc_id + chunk_id + page/span` provenance.
2. Build an authorized, anonymized evaluation set covering normal, ambiguous, expired, conflicting,
   no-answer, high-risk, and prompt-injection cases.
3. Run controlled ablations for expansion, HyDE, reranking, and policy thresholds.
4. Store per-case outputs and failure slices instead of reporting only averages.

Why it is not implemented now: the public corpus is intentionally fictional. Reporting accuracy from
six demonstration rows would be misleading.

## Later, only when the business requires it

- LangGraph: adopt an explicit state graph when the workflow has checkpoints, conditional approval,
  long pauses, or resumable multi-step execution. Do not add it to a linear RAG path for a keyword.
- MCP: expose the read-only retrieval capability only if multiple clients need a standard tool
  protocol; remote transport must add authentication, authorization, TLS, rate limits, and audit.
- Multi-Agent: use it only after evaluation proves that independently decomposable roles improve task
  success enough to justify extra latency, cost, communication, and debugging complexity.
- External actions: job applications, email, deletion, and permission changes require frozen
  parameters, visible user confirmation, approval expiry, re-authorization, idempotency, and audit.

## Honest interview boundary

Say: "I implemented runtime retrieval guards, privacy-aware stage traces, and an offline A/B gate."

Do not say: "The project already has durable execution, LangGraph, MCP, multi-Agent collaboration,
production authorization, or verified university-scale metrics."
