# ERD Review: Data & AI tables

> **Reviewed:** `docs/design/backend/techpath-backend-erd.md` (Kirolos, merged in PR #8 on `Development`) against the AI decisions log (`AI-n`).
> **Our own tables:** written in `erd-data-ai-section.md` (the Data & AI section of the unified ERD, BD-2, AI-60).

## 1. Answers to the Backend checklist (§8 of the Backend ERD)
| Question | Answer | Source |
|---|---|---|
| `skills.skill_id` type | `varchar(40)`, CHECK `^[a-z0-9_]{1,40}$`, readable, never changes; merges via `merged_into` | AI-104 |
| `careers.career_id` | Same rule: `backend_developer`, `data_analyst`, `ml_engineer` | AI-104 |
| `questions.id` + answer format | UUID; 4 options, one correct; +1 / −1/3 / 0 | AI-105 |
| `resources` PK + fields | `resource_id varchar(60)` = `res_<skill_id>_<nn>`; `url`, `title`, `type`, `duration_min`, `level` | AI-45, AI-104 |
| `gap_reports.calculation_basis` | JSON = `GapReport.basis`, incl. `period_end`, `widened`, `demand_snapshot_at` | AI-113 |
| `student_level` + `estimated` snapshot | Yes; name it `current_level` like the contract | AI-113 |
| Chat views | 3: profile, latest gap report, roadmap progress; filtered by `user_id`; no name, email or phone | AI-101 |

## 2. Changes needed in Backend tables
| # | Table | Change | Source |
|---|---|---|---|
| 1 | `gap_items` | Add `target_level`, `distance`, `top3`; rename `student_level` → `current_level` | AI-113 |
| 2 | `plan_lessons.lesson_type` | Allowed values include `practice` (`resource_id` NULL) | AI-107 |
| 3 | Quizzes | **Missing.** One quiz per weekly module, 4 questions from `quiz_questions`, linked to the module. Submit returns `retest_suggested` and never changes the level | AI-106, AI-107 |
| 4 | `user_skills.source` | Stays `cv`, `assessment`, `manual` (no `quiz`) | AI-106 |
| 5 | Delete | User deletion also removes `user_embeddings` (FK cascade on the AI side); `ai_call_logs` keep the row with `user_id` NULL | AI-111 |

## 3. Data & AI tables: points the ERD must hold
- **Top 10:** stored in `career_skills` (`rank`, `is_top3`), frozen at taxonomy freeze (AI-53), not recomputed from `skill_demand`.
- **Small cells:** no table. The basis goes in the gap response (`basis`, AI-113).
- **`job_skills`:** PK `(job_id, skill_id)`; `extractor_version` NOT NULL (AI-48).
- **`skill_demand`:** unique on (career, level, market, source, skill, period_start); `computed_at` for `demand_snapshot_at`.
- **`kb_chunks.skill_id`** for ranking boost (AI-95). **`eval_results`** (AI-112). **`quiz_questions`** separate from `questions` (AI-106).
- **`user_embeddings`:** PK `user_id`, FK ON DELETE CASCADE (AI-111).

## 4. Indexes
| Table | Index | Note |
|---|---|---|
| `jobs` | `(career_id, level, market, source, posted_at)` where `duplicate_of IS NULL` | Demand and trend queries |
| `job_skills` | PK `(job_id, skill_id)`, plus `(skill_id)` | Aggregation by skill |
| `skill_demand` | the unique key above | Cell lookup |
| `skill_aliases` | PK `(alias, lang)` | Mapper lookup |
| `ai_call_logs` | `(created_at)`, `(endpoint, created_at)` | Dashboard |
| **Vectors** | **No vector index in the MVP** (~4,400 vectors, exact search). If one is added later, it must use `halfvec`: pgvector's index limit is 2,000 dimensions and `text-embedding-3-large` has 3,072 | AI-79 |

Check every index with `EXPLAIN ANALYZE` before migration.

## 5. Still open
1. Trend storage (in `skill_demand` or computed when read) and `period_start` granularity.
2. Retention period for `ai_call_logs`.
