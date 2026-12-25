# AI & Data Modules: Inputs / Outputs

> **Sources:** `ai-modules.md` (the 13 approved modules, AI-64..77), `ai-api-contracts.md` (AI-115, updated with AI-116..127), the AI decisions log (`AI-n`), and `ARCHITECTURE.md` v2 for the pipeline.
> **Structure:** one row per module (M-01..M-13), then the pipeline stages that are not modules.

## 1. The 13 modules
| ID | Module | Type / where | Input | Output | Reads | Writes |
|---|---|---|---|---|---|---|
| M-01 | CV Extraction | Workflow (Profile graph), `POST /v1/cv/extract` | `file` (PDF/DOCX), `file_type`, `full_name` (redaction only, never stored or logged) | Draft profile: skills (`skill_id`, `level`, `estimated: true`, `confidence`, `evidence`, `suggested` when confidence < 0.85), `experience[]` and `projects[]` with `skill_ids`, education, null for missing dates, `unmatched_skills: [{term, suggestions: [3 skill_id]}]`, `extraction_mode` (`llm`/`fallback`), `model_version`. Errors: `CV_NOT_PARSEABLE`, `CV_TOO_MANY_PAGES` (> 5 pages, or DOCX > 15,000 chars), `CV_TIMEOUT` (Backend) | Taxonomy, aliases | `ai_call_logs` only. The Backend saves the draft | 
| M-02 | Job Skill Extraction | Workflow, in-process in `packages/ai-core` (no HTTP) | Cleaned job: title + description sections (requirements / responsibilities / nice to have) | Skills with `requirement_type`, `confidence`, verbatim `evidence`, `method`, `extractor_version`; `experience_min/max_years`; `career_id` when the title is unclear | Taxonomy, aliases, cache by description hash | `job_skills`, `unmatched_terms`, `jobs` fields |
| M-03 | Career Match | Workflow (Career & Gap graph), `POST /v1/career/match` | **Confirmed structured profile**: `user_id`, skills (level, estimated), experience, projects, education, `source` (`cv`/`manual`), `level`, `market` | `CareerMatch`: 3 careers ranked, Strong/Good/Weak, `matched_skills` (top 10), `missing_skills` sorted by demand, `close_to_next`, `provisional`. **No LLM text.** Errors: `MARKET_DATA_UNAVAILABLE`, `EMBEDDING_UNAVAILABLE` (503) | Market cells (top 10, demand, career vector), `user_embeddings` | `user_embeddings` (cache by hash), `ai_call_logs` |
| M-04 | Job Level Classifier | Trained model (from scratch), in `ai-core` | Job title + description with level words masked, experience years | Level + confidence, or "uncertain" | Model file | `jobs.level`, `jobs.level_confidence` |
| M-05 | Question Generation | Workflow, offline + human review, `POST /v1/assessment/questions/generate` | Skill, difficulty or level, bank (`assessment` or `quiz`) | Draft questions: 4 options, one correct, `explanation`, `status = draft` | Taxonomy | `questions` or `quiz_questions` (draft) |
| M-06 | Skill Level Scoring | Service: formula owned by AI, run by Backend | Answers | Score (+1 / −1/3 / 0) → level (< 40% Beginner, < 75% Intermediate, else Advanced) | — | Backend writes `user_skills` |
| M-07 | Market Gap | Workflow (Career & Gap graph), `POST /v1/gap/analyze` | Student skills + target career, level, market | `GapReport`: items (`current_level`, `estimated`, `target_level`, `distance`, `status`, `demand_pct`, `priority`, `top3`), `basis` (incl. `period_end`, `widened`, `demand_snapshot_at`), `explanation` or null. Error: `MARKET_DATA_UNAVAILABLE` | Market cell | `ai_call_logs`. The Backend saves the report |
| M-08 | Learning / Roadmap | Workflow (Learning graph), `POST /v1/roadmap/generate` | Prioritised gap skills with levels | Skills in order, hours per skill (resources × 1.5, ~10 h if none), resources (`res_<skill_id>_<nn>`, may be empty = general explanation), explanation or null (fallback: priority order) | `resources` | `ai_call_logs`. The Backend scheduler builds weeks, lessons, practice and quizzes |
| M-09 | Router | Workflow, first step of `POST /v1/chat` | Redacted message + history (last 5 turns + first turn) | Up to 2 intents, English search query, `skill_id`, clarifying question if fully unclear | — | `ai_call_logs` |
| M-10 | Chatbot / Tutor | Agent, `POST /v1/chat` | `user_id`, history, text, language + tool results | One answer in the student's language, sources, quick replies, no-data flag, `model_version`; allow-list formatting. Error: `LLM_BUDGET_EXHAUSTED` (Backend shows `CHAT_UNAVAILABLE`), 502/503/504 | 3 read-only views (BD-5), market SQL views, M-11 | `ai_call_logs` only. The Backend saves the messages |
| M-11 | Knowledge Base & Retrieval | Service, internal | English search query, `skill_id` | Top 5 chunks (≤ 400 tokens each), weak flag below the similarity threshold | `kb_chunks` | — (the KB is built offline) |
| M-12 | Taxonomy Mapper | Service, `ai-core` | Extracted term | `skill_id` + confidence (alias 1.0, fuzzy 0.7), or the 3 nearest suggestions | Taxonomy, aliases, skill embeddings | `unmatched_terms` |
| M-13 | PII Redactor | Service, inside the AI Service | Text (+ `full_name` for CVs) | Redacted text. CVs: email, phone, links, ID, every part of the name. Chat: regex only | — | — |

## 2. Pipeline stages (not modules)
| Stage | Input | Output | Writes |
|---|---|---|---|
| Wuzzuf / RemoteOK adapters (daily cron) | Public job pages/feeds | Raw jobs | `jobs_raw` |
| Kaggle importer (one-off) | Kaggle file + column mapping | Raw jobs tagged Kaggle (historical) | `jobs_raw` |
| Cleaning | Raw jobs | Unified Job Schema records + section split | `jobs` |
| Dedup (before any LLM call) | Clean jobs | `duplicate_of` set by 3 layers (AI-21) | `jobs` |
| Career filter | Title (+ description) | `career_id`, `career_confidence`; low → `other` | `jobs` |
| Enrichment | Job | M-02 + M-04 + M-12 | `job_skills`, `unmatched_terms`, `jobs` |
| Aggregation | Eligible jobs (no duplicates, no `other`, confidence ≥ 0.6) | `job_count`, `demand_pct` per cell, `computed_at` | `skill_demand` |
| Trends | Same source, last 4 weeks vs previous 4 | Trend or `trend_available = false` | `skill_demand` |

## 3. Ownership
See `erd-data-ai-section.md` §1. Only the chatbot reads Backend data, through 3 read-only views. Every other endpoint gets the data in the request (AI-46).

## 4. Still open
1. Unified Job Schema fields and the staging table, if any.
2. Trends stored in `skill_demand` or computed when read.
3. Cache storage for the description hash.
