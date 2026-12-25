# Error Cases: Data Pipeline and Scraping

> **Sources:** `ARCHITECTURE.md` v2 and the AI decisions log (`AI-n`).
> **Principle:** one source failing never stops the others. Keep raw input, make every failure visible, and never treat missing or invalid data as real market data.

| Case | Expected behaviour | Detection | Source |
|---|---|---|---|
| A source is down | Mark that adapter run failed, retry by the adapter policy, run the other adapters, keep old data | Run status per source, alert when a source has no successful run | ARCH §4.5 |
| Site structure changed, scraper returns 0 | Treat an unexpected zero as a scraper failure, not an empty market; keep old records; flag the adapter | Daily count per source, parse-success count | ARCH §4.5 |
| Required fields missing | Validate against the Unified Job Schema; keep the raw row; the record never reaches demand | Required-field completeness, invalid count per field | ARCH §4.5 |
| Optional fields missing | Keep the job, store null, invent nothing | Optional-field completeness | ARCH §4.5 |
| Duplicate jobs | 3 layers **before any LLM call**: (source + external_id), hash (company + title + description after cleaning), near-dup (same company + similarity ≥ 0.9 + within 30 days). Mark `duplicate_of`, never delete, never count in demand | Duplicate rate per layer | AI-21, AI-48 |
| Career unclear | Title rules first; if unclear, the extraction call returns `career_id` in the same call; low `career_confidence` → `other`, out of all calculations | `other` share, confidence distribution | AI-40 |
| **Evidence quote not in the job text** | The skill is dropped. Match after normalisation (case, spaces, punctuation, Arabic letters) and fuzzy ≥ 0.9 | Rejection rate; review the prompt if > 5% | AI-19 |
| Skill term not in the taxonomy | Alias → fuzzy (≥ 0.9, names of 5+ letters, swapped-letter rule) → embedding **suggests the 3 nearest**; the team picks in review. The term stays in `unmatched_terms` and never enters demand before approval | Unmatched rate; top 100 first, then top 20 weekly | AI-23, AI-70, AI-87, AI-88, AI-89 |
| Skill confidence < 0.6 | Keep the row and its evidence, exclude it from demand | Low-confidence count | AI-22 |
| **Arabic or mixed job text** | Extract directly, no translation; skill name in English from the taxonomy, evidence quoted in Arabic; Arabic normalisation before the evidence check | F1 per language | AI-20 |
| **Level classifier not confident** | Mark the level "uncertain"; do not guess Junior | Uncertain share | AI-92 |
| **Fewer than 100 entry jobs for a career** | Show the student "limited data" | Entry jobs per career (target ≥ 200) | AI-91 |
| LLM call fails (timeout, 429, 5xx, bad output) | **Retry once, only for 429/5xx, never after a timeout**, inside the LLM client. Use the cache (description hash) when valid. Otherwise leave the job pending; never invent skills | `ai_call_logs`, pending count | AI-48, AI-50, AI-114, AI-122 |
| Budget at 80% | Pause extraction; new jobs wait in `jobs_raw`; the chatbot moves to the smaller model | Budget alert, backlog | AI-56 |
| Budget at 100% | Chatbot returns `LLM_BUDGET_EXHAUSTED` (Backend shows `CHAT_UNAVAILABLE`); gap and roadmap keep working (code) | Budget alert | AI-56, AI-102 |
| Cell below ~30 jobs | Merge Internship + Junior, then markets; return `basis.widened = true` and the basis used | Cell counts | AI-41, AI-113 |
| Trend unavailable | `trend_available = false`; no invented trend | Trend availability | ARCH §7 |
| Kaggle columns differ | Explicit column mapping; reject unmapped required columns; Kaggle stays separate | Import report | ARCH §4.5 |
| Data older than 7 days | Freshness incident; keep old data and show its age | Freshness per source | ARCH §4.5 |
| Backlog grows while paused | Keep raw rows; show count and age; resume when the budget allows | Backlog metrics | AI-56 |
| Cleaning fails | Keep the raw row; record the failure; the row stops before dedup | Failed rows per stage | ARCH §4.5 |
| Classifier model missing | Fail the step clearly; never assign a level silently; keep the job for retry | Model-load health check | ARCH §4.5 |
| Trend mixes sources | Compare the same source only; Kaggle shown apart | Trend query tests | ARCH §7 |
| Re-extraction with a new prompt/model | Only by team decision, only for the current demand period; `extractor_version` on every row | Version per period | AI-48 |
| robots.txt / rate limits | Respect them; public job data only | Request-rate logs | ARCH §4.5 |

## Still open (no decision yet)
1. Required and optional fields of the Unified Job Schema.
2. `career_confidence` threshold for `other`.
3. Retry/backoff per scraper adapter (the LLM rule above is decided; the HTTP scraping rule is not).
4. Threshold for an "unexpected zero" per source.
5. Where invalid rows are quarantined and how they are replayed.
6. Minimum jobs per 4-week window for a trend.
7. What resumes extraction after the budget resets.
