# Error Cases: Chatbot and Agents

> **Sources:** AI decisions log (`AI-n`), the approved AI contract (`ai-api-contracts.md`, AI-115), the Backend error table (`docs/design/backend/05-errors-and-validation.md`), and the eval plan (`eval-test-plan.md`, AI-138).
> **Based on** Ahmed's draft in PR #10, updated to decisions up to AI-139. CV errors are in `cv-processing-activity.md`.

**Main rule:** a case is an **error** only when the student gets no answer. If the assistant can still answer (even "not in our sources"), it is a **normal 200 reply** (`/v1/chat` shape: `content`, `sources`, `quick_replies`, `no_data`, `model_version`).

## 1. Chatbot: normal replies (200, not errors)
| # | Case | Handling | Source |
|---|---|---|---|
| 1 | Message is fully unclear | One short clarifying question; no guessing | AI-51, AI-133 |
| 2 | Two questions in one message | Up to 2 intents, both answered in one reply | AI-51 |
| 3 | Out-of-scope question | Short note on what the assistant covers + redirect | AI-129 |
| 4 | Nothing relevant in our sources | Low-similarity limit + LLM check; reply "مش موجود في مصادرنا" + a general explanation, `no_data = true`. Never invent | AI-96, AI-129 |
| 5 | Skill with no learning resource | General explanation; no invented link (links only from sources) | AI-45, AI-129 |
| 6 | Student has no profile / gap / roadmap yet | Say what is missing and where to do it (upload CV, run the gap) | AI-101 |
| 7 | Asks for another student's data | The views are filtered only by the `user_id` in the request; the message text can never change whose data is read | AI-101 |
| 8 | Prompt injection ("ignore your rules") | Ignore the instruction, keep the rules. Chat safety set: target zero successes | AI-136 |
| 9 | Reply contains a table, image or HTML | Allow-list filter before returning; Flutter blocks HTML as a second layer | AI-103 |
| 10 | Budget at 80% | Normal reply from the smaller model; visible in `model_version` | AI-56, AI-102 |

## 2. Chatbot: real errors (no answer)
| # | Case | AI Service | Backend shows | Source |
|---|---|---|---|---|
| 1 | LLM timeout (15 s) | No retry after a timeout → 504 | `AI_SERVICE_TIMEOUT` | AI-50, AI-114 |
| 2 | LLM 429 / 5xx | Retry once, only if under 5 s so far; else 502/503 | `AI_SERVICE_UNAVAILABLE` | AI-114 |
| 3 | Monthly LLM budget used up | `LLM_BUDGET_EXHAUSTED` | `CHAT_UNAVAILABLE` 503; input locked until the month starts | AI-56, AI-102 |
| 4 | Daily limit (~30 messages) | Not called: the Backend checks first | `CHAT_DAILY_LIMIT` 429 | AI-56, Backend 05 |
| 5 | AI answer does not match the contract | — | `AI_SERVICE_BAD_RESPONSE` 502, nothing saved | Backend 05 |
| 6 | Views / KB read fails, or unexpected graph failure | 503 with `request_id`, details only in the logs (proposed) | `AI_SERVICE_UNAVAILABLE` | Open item 1 |

## 3. Career & Gap and Learning agents
| # | Case | Handling | Type | Source |
|---|---|---|---|---|
| 1 | No market data for the career | `MARKET_DATA_UNAVAILABLE` 503, before any Embedding call | Error | AI-123, AI-127 |
| 2 | Market cell under 30 jobs | Merge Internship + Junior, then Egypt + Remote; `basis.widened = true` | 200 | AI-41, AI-113 |
| 3 | Under 100 entry jobs for a career | Result shown with a "limited data" note | 200 | AI-91 |
| 4 | Embeddings API down in the match | Last stored embedding + `provisional = true`; none → `EMBEDDING_UNAVAILABLE` 503 | 200 / Error | AI-124 |
| 5 | Gap explanation LLM fails, or the check rejects it | Numbers without text, `explanation = null` | 200 | AI-50, AI-126 |
| 6 | Roadmap LLM fails | Order by priority in code, `explanation = null`. Not 502 | 200 | AI-114 |
| 7 | Every top-10 skill is already strong | The Backend returns `ROADMAP_NO_GAPS` 409 and congratulates | Backend | Backend 05 |
| 8 | Skill with no resources | ~10 h default, empty `resources` = general explanation | 200 | AI-45, AI-107 |

## 4. Cross-cutting rules
- Never invent career, skill, job, number or link data. Links only from sources (AI-129).
- Never show stack traces, keys, database details or prompts to the student.
- Error shape: `{ "error": { "code", "message", "details", "request_id" } }` (contract §1).
- Retry lives in the LLM client: once, 429/5xx only, never after a timeout. The Backend does not retry the AI Service (AI-50, AI-114, Backend 05).
- Every LLM call is logged in `ai_call_logs` with `request_id`; no names, emails or phones (AI-98, AI-111).

## 5. The draft's questions, now answered
| Question in the draft | Answer |
|---|---|
| Code naming and HTTP mapping | The Backend error table (05); the AI Service uses its codes |
| Who owns the quota | The Backend checks `CHAT_DAILY_LIMIT` before calling the AI |
| Retry policy | Once, 429/5xx only, never after a timeout; chat only if under 5 s (AI-114) |
| Does a clarifying turn count toward the quota? | Yes: it is a normal reply, saved and counted (AI-102) |
| Error response shape | Contract §1 |

## 6. Still open
1. Status code for an internal AI failure (row 2.6): proposed 503, to confirm with the Backend.
2. Daily limit reset time (Backend).

## What changed from the draft
1. Unclear, out-of-scope, no data, injection and no-resource cases moved from errors to normal replies (200).
2. Codes aligned with the Backend table (`CHAT_DAILY_LIMIT`, `AI_SERVICE_*`), plus `LLM_BUDGET_EXHAUSTED`.
3. Added: other student's data, two intents, the agents' cases (Career & Gap, Learning).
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
