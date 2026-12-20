# AI / LLM application gaps

## Reliability
- Timeouts, retries with backoff, handling of rate limits and overload
- Fallback model/provider or graceful degradation
- Handling of truncated, refused, empty, or malformed outputs
- Structured output validation (JSON schema) with repair/retry
- Streaming interruption handling

## Cost and limits
- Token budgets, max input sizes, context-window management and truncation strategy
- Per-user quotas and spend caps; usage tracking
- Caching of repeated prompts/embeddings

## Quality
- Evaluation set with expected outputs; regression runs on prompt/model changes
- Prompts versioned and stored outside scattered strings
- Human feedback capture (thumbs, corrections)
- Grounding/citations for factual answers; "I don't know" behavior
- RAG: chunking strategy, embedding refresh, reranking, source attribution, handling no-result retrieval

## Safety and security
- Prompt-injection defenses for untrusted content (documents, web pages, emails)
- Tool/agent permissions scoped; confirmation before destructive or costly actions; sandboxed code execution
- Output filtering/moderation where needed; PII redaction before sending to providers
- Secrets never placed in prompts; API keys server-side only
- Abuse monitoring and user reporting

## Operations
- Logging of prompts/responses with privacy controls; tracing of agent steps
- Latency and error monitoring; model version pinning
- Disclosure that users are talking to AI; data-use and retention statements
- Agent loops have max-step and max-cost limits; human-in-the-loop path
