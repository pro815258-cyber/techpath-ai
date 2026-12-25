# TechPath AI: AI Service contract with the Backend (BD-1)

**Status:** Approved by the AI lead, 25 Dec 2026 (AI-115, built from AI-97 to AI-114, updated with AI-116 to AI-127). Each rule names its decision.
**Reference:** the Backend proposal in `docs/design/backend/06-contract-review.md` §2 and `07-open-questions.md`. This file answers it: what stays as proposed says "as the Backend proposed"; what changed says exactly what changed.

## 1. Rules for every call
- **Network:** internal only, with `X-Service-Key` and `X-Request-Id` (as the Backend proposed).
- **`model_version`:** in every response (AI-61).
- **Errors:** the Backend's shape, `{ "error": { "code", "message", "details", "request_id" } }`.
- **Personal data:** the Backend never sends email or phone. The name is sent to `/v1/cv/extract` **only**, for redaction, and is never stored or logged (AI-98).
- **IDs:** `skill_id`, `career_id` and `resource_id` are readable words written once in the taxonomy file (`[a-z0-9_]`, up to 40 chars). Careers: `backend_developer`, `data_analyst`, `ml_engineer`. Resources: `res_<skill_id>_<nn>` (AI-104).
- **`demand_pct`:** a percentage from 0 to 100, not a fraction.
- **Budget:** when it runs out, the AI Service returns `LLM_BUDGET_EXHAUSTED` and the Backend maps it to `CHAT_UNAVAILABLE` (AI-102).

### Timeouts and retries (AI-114; times are preliminary until the Backend confirms screen wait times)
| Call | Timeout | Retry | On failure |
|---|---|---|---|
| `POST /v1/cv/extract` | What is left of the 30 s from upload (the Backend owns the clock, AI-99) | 1, for 429/5xx only (AI-50) | LLM failure → gazetteer fallback (AI-120). Past 30 s → `CV_TIMEOUT`; the student adds skills manually |
| `POST /v1/career/match` | 10 s | 1 for the Embedding call, 429/5xx only | Last stored embedding + `provisional = true`; none at all → 503 `EMBEDDING_UNAVAILABLE` (AI-124). **Never score by overlap alone** |
| `POST /v1/gap/analyze` | 15 s | 1, 429/5xx only | Numbers without text (`explanation: null`) |
| `POST /v1/roadmap/generate` | 30 s | 1, 429/5xx only | **Order by priority in code, `explanation: null`.** Not 502 |
| `POST /v1/chat` | 15 s, target < 5 s | 1, 429/5xx only, and only if under 5 s so far | 502, 503 or 504 |

**No retry after a timeout**, because it doubles the wait. p95 latency targets are in `eval-test-plan.md` (AI-137).

## 2. `POST /v1/cv/extract`
**Request** (`multipart/form-data`):
- `file`: the file itself, PDF or DOCX (AI-99).
- `file_type`.
- **`full_name` (new, AI-98):** for redaction only.

**Response:** as the Backend proposed, plus:
- `projects` (AI-99).
- Any date missing from the CV is `null`; the student fills it before confirming.
- Per skill: `level`, `estimated: true`, `confidence`, `evidence`, `suggested` (`confidence < 0.85`).
- `unmatched_skills`: `[{term, suggestions: [3 skill_id]}]`. A term does not enter the gap before it is approved (AI-87, AI-122).
- **`extraction_mode`** (`llm` or `fallback`): if the LLM fails or finds no skills, code searches for taxonomy names and every skill is returned as suggested, with no projects or experience (AI-120, AI-121).
- `experience[].skill_ids` and `projects[].skill_ids`: the LLM says which entry each skill came from (AI-122).
- **DOCX** over 15,000 characters = `CV_TOO_MANY_PAGES` (AI-122).

**Errors:** `CV_NOT_PARSEABLE`, `CV_TOO_MANY_PAGES`, `CV_TIMEOUT`.

## 3. `POST /v1/career/match`
**Request (changed, AI-97):** the **confirmed structured profile**, not only the skills:
```json
{
  "user_id": "7c1f3a52-0b1e-4c57-9a55-2f6f0c1d8e10",
  "skills": [ { "skill_id": "sql", "level": "intermediate", "estimated": true } ],
  "experience": [ { "title": "Data Analyst Intern", "type": "internship", "description": "Built weekly sales reports.", "skill_ids": ["excel"] } ],
  "projects": [ { "title": "Sales dashboard", "description": "Dashboard over a public dataset.", "skill_ids": ["sql"] } ],
  "education": [ { "degree": "bachelor", "field_of_study": "Information Systems" } ],
  "source": "cv",
  "level": "junior",
  "market": "both"
}
```
- **`source`:** `cv` or `manual` (new). If `manual`, the result is provisional (AI-85).
- The AI Service computes the embedding, stores it in `user_embeddings` by hash, and does not recompute it while the profile is unchanged (AI-97).

**Response:** the Backend's `CareerMatch`, plus:
- `missing_skills` **sorted by `demand_pct`, high to low**; `matched_skills` from the top 10 only (AI-110).
- **`provisional`** (boolean, whole response): `true` if `source = manual` or a stored embedding was used because the API failed (AI-85, AI-124).
- **`items[].close_to_next`** (boolean): `true` if the top two are less than 10 points apart (AI-86).
- **No `explanation`.** Flutter writes one template sentence from these fields (AI-110).
- **Thresholds:** Strong ≥ 0.65, Good 0.50 to < 0.65, Weak < 0.50. Preliminary, in config (AI-93).

**Errors:** `MARKET_DATA_UNAVAILABLE`, `EMBEDDING_UNAVAILABLE` (503, first match while the Embeddings API is down) (AI-127).

## 4. `POST /v1/gap/analyze`
- **Request:** as the Backend proposed.
- **Response:** the Backend's `GapReport`, plus 4 fields (AI-113):
  - `basis.period_end`.
  - `basis.widened`: true if the cell was widened because it had fewer than 30 jobs.
  - `basis.demand_snapshot_at`: when the `skill_demand` used by the report was computed.
  - `items[].top3`: so the app can explain the higher target level (AI-42).
- **`explanation`** from the LLM; `null` on failure. Formatting follows AI-103.
- **Errors:** `MARKET_DATA_UNAVAILABLE`.

## 5. `POST /v1/roadmap/generate`
- **Request and response:** as the Backend proposed, except `resource_id` is `res_<skill_id>_<nn>`, and `resources` may be empty, meaning "general explanation" (AI-45).
- **Backend scheduler (AI-107):**
  - **Module** = skill, split across weeks ("part 1 of 2").
  - **Lesson** = resource, split into equal parts of at most one study day, never past the end of the week.
  - **Practice time (the ×1.5):** a lesson with `lesson_type = practice` and `resource_id = null`.
  - **Names in code** from the skill name and resource title, no LLM.
- **Quizzes (AI-106, AI-107):**
  - One per module per week.
  - 4 questions from a pool of 6 reviewed questions per (skill, level), about 300 questions.
  - A bank separate from the assessment bank.
  - `POST /quizzes/{id}/submit` returns `retest_suggested` and **does not change the level**.
- **Backend changes:** add `practice` to `lesson_type`; link `quizzes` to the module-week instead of the lesson.

## 6. `POST /v1/chat`
- **Request:** as the Backend proposed, but `history` = **the last 5 turns (question + answer) + always the first turn** (AI-100).
- **Response:** as the Backend proposed (`content`, `sources`, `quick_replies`, `no_data`, `model_version`).
  - **`content`:** bold, italic, lists, http/https links and code allowed. Headings become bold. No tables, images or HTML.
  - The AI Service runs an allow-list filter on every reply; Flutter blocks HTML as a second layer (AI-103).
- **Views:** the chat reads only 3 views, filtered by the `user_id` in the request: profile, latest gap, progress. No name, email or phone (AI-101).

## 7. Assessment (DF-1) (questions are generated and reviewed in advance; no AI call during the test)
- **Question:** 4 options, one correct, code allowed, with an `explanation` field (AI-105).
- **`type = skill`:** 6 questions (2 easy, 2 medium, 2 hard).
- **`type = onboarding`:** 2 questions per skill for the top 3 (medium + hard) = 6 questions. **Cannot be skipped** (AI-108).
- **Score:** correct +1, wrong −1/3, "don't know" 0.
- **Level:** under 40% Beginner, 40% to under 75% Intermediate, 75% and up Advanced (preliminary).
- **Retake:** after 7 days, with unseen questions.
- **Backend removes:** `POST /me/onboarding/skip-quiz` (AI-108).
- **NFR "Onboarding < 5 min":** from registration to choosing a career, without the quiz. The quiz has its own target, 6 minutes or less (AI-109).

## 8. Data owned by the AI team
- **`user_embeddings.user_id`:** FK to `users.id` with `ON DELETE CASCADE`; `ai_call_logs.user_id` with `ON DELETE SET NULL`. The Backend has no rights on AI tables (AI-111).
- **`eval_results`:** written by `ml/eval`, read by the dashboard through an admin endpoint (AI-112). Columns: `run_id`, `module`, `model_version`, `prompt_version`, `metric`, `value`, `threshold`, `dataset_version`, `n`, `run_at`.
- **`kb_chunks`:** has `skill_id` (AI-95).
- Full table list: `erd-data-ai-section.md`.

## 9. Changes requested from the Backend
1. `/v1/cv/extract`: send `full_name`.
2. `/v1/career/match`: send the structured profile and `source`. The response has `provisional`, `close_to_next`, and sorted `missing_skills`.
3. `GapReport`: add `period_end`, `widened`, `demand_snapshot_at` and `top3`.
4. Timeout table: retry for 429/5xx only; the roadmap returns without the LLM instead of 502; the match has an Embedding call.
5. Scheduler: split modules and lessons, add `practice`, one quiz per module per week, link `quizzes` to the module.
6. Remove `POST /me/onboarding/skip-quiz`; `type = onboarding` is 2 questions per skill.
7. Chat `history`: 5 turns + the first turn.
8. The FKs of AI-111.
9. `/v1/cv/extract`: `unmatched_skills` is `[{term, suggestions: [3 skill_id]}]` instead of a list of strings (AI-87, AI-122).
10. `/v1/cv/extract`: new field `extraction_mode` (`llm` or `fallback`) (AI-120, AI-122).
11. `/v1/career/match`: errors are `MARKET_DATA_UNAVAILABLE` and `EMBEDDING_UNAVAILABLE` (AI-124, AI-127).

## 10. Still open
- Screen wait times (waiting on the Backend); then the times in §1 and the p95 targets (AI-137) become final.
- Status code for an internal AI failure in chat: proposed 503 (`error-cases-chatbot-agents.md`).
