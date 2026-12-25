# TechPath AI: LangGraph design (agent map + 4 graphs)

**Status:** 25 Dec 2026. Profile and Career & Gap are designed and validated (AI-116 to AI-127). Learning and Chatbot / Tutor are **prototypes**: draft nodes only, state and edge conditions not designed yet, and they may change during implementation (AI-128). This phase stays high level.
**Visual version:** the team's Claude Design canvas "TechPath AI: LangGraph graphs".

## 1. Agent map
4 graphs, no supervisor. The Backend calls each graph through its own endpoint; the jobs pipeline is plain Python, not a graph (AI-47, AI-75).

| # | Graph | Type | Endpoints | Modules | LLM calls | State |
|---|---|---|---|---|---|---|
| 1 | Profile | Workflow | `POST /v1/cv/extract` | M-01, uses M-13 and M-12 | 1 (extraction) | Designed, 9 nodes, validated |
| 2 | Career & Gap | Workflow | `POST /v1/career/match`, `POST /v1/gap/analyze` | M-03, M-07 | 0 in match, 1 in gap (explanation) | Designed, 11 nodes, validated |
| 3 | Learning | Workflow | `POST /v1/roadmap/generate` | M-08 | 1 (order + explanation) | Prototype, 7 draft nodes |
| 4 | Chatbot / Tutor | Agent | `POST /v1/chat` | M-09, M-10, uses M-11 and M-13 | 2 (router + answer) | Prototype, 9 draft nodes |

```mermaid
flowchart LR
  App[Flutter app] --> BE[Backend API]
  BE --> P[Profile graph]
  BE --> CG[Career & Gap graph]
  BE --> L[Learning graph]
  BE --> C[Chatbot / Tutor graph]
  Pipe[Jobs pipeline, plain Python] --> M[(Market tables)]
  M --> CG
  M --> C
```

## 2. Rules used to design the graphs
| Rule | Meaning |
|---|---|
| R1 | Something that only picks a path and does no work is a **conditional edge**, not a node |
| R2 | A failure that only changes a value needs no edge |
| R3 | Retries live in the LLM client (LangGraph's RetryPolicy fails the whole graph when it runs out) |
| R4 | One `build_error` node writes the error in the contract's shape |
| R5 | Work shared by two paths is one node |

## 3. Profile graph (designed, AI-116 to AI-122)
```mermaid
flowchart TD
  S([START]) --> parse_file
  parse_file -- "> 5 pages" --> E[build_error]
  parse_file -- "< 200 chars" --> E
  parse_file -- ok --> redact_pii
  redact_pii --> llm_extract
  llm_extract -- "failed after retry, or 0 skills" --> gazetteer_fallback
  llm_extract -- ok --> verify_evidence
  verify_evidence --> map_skills --> estimate_levels
  gazetteer_fallback --> estimate_levels
  estimate_levels --> assemble_draft --> END([END])
  E --> END
```
| Node | Job |
|---|---|
| `parse_file` | File to raw text + page count |
| `redact_pii` | Remove email, phone, links, national ID, the name |
| `llm_extract` | The only LLM call: skills with section and evidence, education, experience, projects |
| `verify_evidence` | Reject any skill whose evidence is not in the text |
| `map_skills` | Name to `skill_id` + confidence; unknown terms get 3 suggestions |
| `estimate_levels` | Level from section; highest wins |
| `assemble_draft` | Response in the contract's shape |
| `gazetteer_fallback` | No-LLM fallback: taxonomy names found in the text, all suggested |
| `build_error` | `CV_TOO_MANY_PAGES` / `CV_NOT_PARSEABLE` |

Not nodes: the 30 s limit (a timeout around the graph), `ai_call_logs` (a wrapper around the LLM client), the profile embedding (computed at match time).

## 4. Career & Gap graph (designed, AI-123 to AI-127)
```mermaid
flowchart TD
  S([START]) --> load_market_cell
  load_market_cell -- no data --> E[build_error]
  load_market_cell -- match --> get_profile_embedding
  load_market_cell -- gap --> compute_gap
  get_profile_embedding -- "no embedding at all" --> E
  get_profile_embedding -- ok --> score_overlap --> score_similarity --> rank_and_label --> build_match_response --> END([END])
  compute_gap --> explain_gap --> guard_explanation --> build_gap_response --> END
  E --> END
```
| Node | Job |
|---|---|
| `load_market_cell` | Market cells (3 careers for match, 1 for gap) in one query |
| `build_error` | `MARKET_DATA_UNAVAILABLE` / `EMBEDDING_UNAVAILABLE` |
| `get_profile_embedding` | Profile text + hash, cache, else API call; on failure the last stored one + `provisional` |
| `score_overlap` | Demand-weighted overlap |
| `score_similarity` | Cosine + ruler by `source` |
| `rank_and_label` | 0.6/0.4, thresholds, rank, `close_to_next`, `provisional` |
| `build_match_response` | `CareerMatch`, no explanation |
| `compute_gap` | Target level, distance, status, priority |
| `explain_gap` | LLM: one or two sentences from the numbers; `null` on failure |
| `guard_explanation` | Sanitizer then checker; `null` on failure |
| `build_gap_response` | `GapReport` with the 4 added fields |

Validated: 13 of 13 LangGraph scenarios, p95 2.9 ms per run without API calls.

## 5. Learning graph (prototype)
```mermaid
flowchart LR
  S([START]) --> load_gap_items --> select_resources --> compute_hours --> order_and_explain --> check_order
  check_order -- ok --> build_roadmap --> END([END])
  check_order -- "LLM failed or order invalid" --> priority_order --> build_roadmap
```
| Node | Job |
|---|---|
| `load_gap_items` | Missing + weak top-10 skills with priority, from the gap report (AI-113) |
| `select_resources` | Curated resources per skill and level; none = general explanation (AI-45) |
| `compute_hours` | Resource time × 1.5 per missing level; ~10 h if no resource (AI-54) |
| `order_and_explain` | LLM: order + text only (AI-54) |
| `check_order` | Same skills, nothing added or lost; sanitize the text (AI-103) |
| `build_roadmap` | Skills, hours, resources, explanation; the Backend schedules weeks (AI-107) |
| `priority_order` | Fallback: order by priority, `explanation = null` (AI-114) |

## 6. Chatbot / Tutor graph (prototype)
```mermaid
flowchart LR
  S([START]) --> guard
  guard -- budget used up --> END([END])
  guard --> redact --> router
  router -- market --> market_sql --> answer
  router -- learning --> kb_search --> answer
  router -- my data --> profile_views --> answer
  router -- general --> answer
  router -- unclear --> clarify --> END
  answer --> sanitize --> END
```
| Node | Job |
|---|---|
| `guard` | LLM budget: smaller model at 80%, stop at 100% (AI-56, AI-102) |
| `redact` | PII out of the message and history (M-13) |
| `router` | LLM: up to 2 intents, English query, `skill_id` (M-09, AI-51, AI-55, AI-95) |
| `market_sql` | SQL on allow-listed market views only (AI-46) |
| `kb_search` | Vector search, top 5 chunks (M-11) |
| `profile_views` | 3 read-only views by `user_id` (AI-101) |
| `answer` | LLM: one reply in the student's language, with sources (M-10) |
| `sanitize` | Allow-list formatting (AI-103) |
| `clarify` | One clarifying question, never twice (AI-73, AI-74) |

Tools for two intents run in parallel.

### Parked questions (decided later, by the AI lead)
1. Does the router return tools (`market` / `learn` / `my_data`) or intents?
2. Is `clarify` a node, or an edge to the sanitizer?
3. Budget check: a node at the start, or inside the LLM client?
4. If the router fails: error or fallback?
5. Does `profile_views` always read all 3 views, or only what is needed?
6. Tool failure or weak KB chunks: a value with no edge (confirm).
