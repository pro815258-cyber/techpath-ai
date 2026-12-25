# Error Cases — Chatbot and Agents

> Proposed handling for design review. Exact API error codes and ownership must be confirmed with Backend; codes marked “TBD” are not final contracts.

| # | Scenario | Expected handling | Suggested code / status | Owner / notes |
|---|---|---|---|---|
| 1 | User message is unclear or router confidence is low | Ask one concise clarification question; do not guess the intent | `ROUTER_UNCLEAR` (proposed) | AI |
| 2 | Required profile or career data is missing | Explain which information is missing and guide the student to complete it | `MISSING_REQUIRED_DATA` (proposed) | AI + Backend |
| 3 | No relevant knowledge-base content is retrieved | Say the information was not found in the available project data; avoid fabricating an answer | `NO_RELEVANT_CONTEXT` (proposed) | RAG / AI |
| 4 | User asks an out-of-scope question | Briefly explain the assistant's supported scope and redirect to supported features | `OUT_OF_SCOPE` (proposed) | AI |
| 5 | Prompt injection or instruction to ignore system rules | Ignore the malicious instruction; continue following system and retrieved-content boundaries | `UNSAFE_INSTRUCTION` (proposed) | AI / Security |
| 6 | LLM provider timeout | Apply the configured timeout/retry policy; if still failing, return a safe temporary-failure message | `LLM_TIMEOUT` (proposed) | AI |
| 7 | LLM provider returns rate limit or server error | Retry once where permitted; otherwise return a temporary-failure response | `LLM_PROVIDER_ERROR` (proposed) | AI |
| 8 | Student exceeds the daily chatbot message quota | Stop processing and explain when the quota can be used again | `DAILY_LIMIT_REACHED` (proposed) | Backend enforces approx. 30 messages/student/day |
| 9 | Retrieved content exists but has no suitable learning resource | Explain that no suitable resource is currently available; do not invent a link | `RESOURCE_NOT_FOUND` (proposed) | Learning workflow |
| 10 | Database / retrieval query fails | Log the internal failure, return a generic temporary error, and do not expose query details | `DATA_ACCESS_ERROR` (TBD) | Backend / RAG |
| 11 | Agent or workflow execution fails unexpectedly | Stop the failed workflow safely, log a trace/correlation ID, and return a generic retry-later message | `AGENT_EXECUTION_ERROR` (TBD) | AI + Backend |

## Cross-cutting handling

- Never fabricate career, skill, job, or learning-resource information when the required data is unavailable.
- Do not expose stack traces, provider secrets, database details, or internal prompts to the student.
- Keep user-facing messages short, clear, and actionable.
- Log technical details server-side with a request or correlation ID.
- Enforce the daily message quota in Backend; the captured design notes specify approximately 30 messages per student per day.
- Proposed codes are suggestions for discussion, not confirmed API contracts.

## Open questions for Backend / AI lead

1. Confirm the final error-code naming convention and HTTP status mapping.
2. Confirm which component owns quota checks and quota-reset timing.
3. Confirm retry policy for each provider and retrieval failure.
4. Confirm whether clarification turns count toward the daily message quota.
5. Confirm the exact user-facing response shape for errors.
