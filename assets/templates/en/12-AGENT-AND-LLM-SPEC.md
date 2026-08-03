# Agent and LLM Specification

## Chain Inventory

| Chain ID | Entry | Orchestrator | Model/provider | Tools | RAG | Memory | Streaming | Evidence |
|---|---|---|---|---|---|---|---|---|

## End-to-End Chains

For each chain trace input, session, context assembly, prompt, model selection, planning, tool invocation/result, continuation, stream events, persistence, summary/long-term memory.

## Prompts and Models

<Prompt sources/variables/versioning; provider/model config, fallback, limits, structured output. Do not copy secrets or sensitive prompt data.>

## Tools, RAG, and Memory

<Tool schemas/permissions/timeouts/retries/side effects; ingestion/chunking/embedding/store/retrieval/ranking; memory selection/compression/retention/deletion.>

## Guardrails, Evaluation, and Observability

<Injection boundaries, allowlists, moderation, traces, token/cost accounting, replay, evals/tests.>

Evidence:
- `<construction/registration/invocation file>`
- Symbol: `<chain/agent/tool>`
- Lines: `<range>`
- Confidence: `<High/Medium/Low>`
