# TechPath AI: Unified ERD, Data & AI section (BD-2)

**Owner:** Data & AI (abdurhman)
**Status:** Approved by abdurhman (AI-139), 25 Dec 2026. Next: Kirolos reviews it (AI-60).
**Pairs with:** `docs/design/backend/techpath-backend-erd.md` (Kirolos, Backend section).
**Labels:** **Decided (AI-n)** = decision n in the AI decisions log. **Proposed** = a database detail needed to build a decision; review before migration.

---

## 1. Ownership

| Tables | Written by | Read by |
|---|---|---|
| `careers`, `skills`, `skill_aliases`, `career_skills` | Data & AI (taxonomy file, seeded) | Backend, AI Service |
| `jobs_raw`, `jobs`, `job_skills`, `unmatched_terms`, `skill_demand` | Data & AI pipeline (cron) | AI Service, Backend dashboard |
| `resources`, `questions`, `quiz_questions` | Data & AI (LLM draft + human review) | Backend, AI Service |
| `kb_documents`, `kb_chunks` | AI Service | AI Service |
| `user_embeddings`, `ai_call_logs`, `eval_results` | AI Service | Backend dashboard reads `ai_call_logs` and `eval_results` |
| 3 chat views over Backend tables | Defined by Backend, read-only | AI Service chatbot only |

One writer per table. The Backend gets no write grant on AI tables (AI-111).

## 2. ER diagram

```mermaid
erDiagram
  CAREERS ||--o{ CAREER_SKILLS : requires
  SKILLS ||--o{ CAREER_SKILLS : top_10_of
  SKILLS ||--o{ SKILL_ALIASES : known_as
  SKILLS ||--o{ RESOURCES : taught_by
  SKILLS ||--o{ QUESTIONS : tested_by
  SKILLS ||--o{ QUIZ_QUESTIONS : quizzed_by
  JOBS_RAW ||--o| JOBS : cleaned_into
  JOBS ||--o{ JOB_SKILLS : mentions
  SKILLS ||--o{ JOB_SKILLS : appears_in
  JOBS ||--o{ UNMATCHED_TERMS : leaves
  SKILLS ||--o{ SKILL_DEMAND : measured_in
  CAREERS ||--o{ SKILL_DEMAND : for_career
  KB_DOCUMENTS ||--o{ KB_CHUNKS : split_into
  SKILLS ||--o{ KB_CHUNKS : boosts
  USERS ||--o| USER_EMBEDDINGS : has
  USERS ||--o{ AI_CALL_LOGS : made
```

## 3. Tables

### 3.1 Taxonomy
| Table | Key columns | Notes | Label |
|---|---|---|---|
| `careers` | `career_id varchar(40) PK` (`backend_developer`, `data_analyst`, `ml_engineer`), `name_en`, `name_ar` | | Decided (AI-104) |
| `skills` | `skill_id varchar(40) PK` CHECK `^[a-z0-9_]{1,40}$`, `name_en`, `name_ar`, `category`, `merged_into varchar(40) NULL` self-FK | IDs written once by a person in the taxonomy file and never changed. Names can change. Merges use `merged_into` | Decided (AI-104) |
| `skill_aliases` | `alias`, `lang` (`ar`/`en`), `skill_id` FK; PK `(alias, lang)` | Exact alias match = confidence 1.0 | Decided (AI-22); PK Proposed |
| `career_skills` | `career_id` FK, `skill_id` FK, `rank 1..10`, `is_top3 bool`; PK `(career_id, skill_id)` | Top 10 per career, frozen at taxonomy freeze (~week 8). Top 3 get the target one level higher | Decided (AI-42, AI-53) |

### 3.2 Market (pipeline)
| Table | Key columns | Notes | Label |
|---|---|---|---|
| `jobs_raw` | `id uuid PK`, `source`, `external_id`, `payload jsonb`, `fetched_at`; UNIQUE `(source, external_id)` | Kept even when extraction pauses at 80% budget | Decided (AI-21, AI-56) |
| `jobs` | as in ARCHITECTURE §5.2: `career_id`, `career_confidence`, `level`, `level_confidence`, `experience_min/max_years`, `market`, `duplicate_of`, `taxonomy_version`, `embedding vector(3072)`, `posted_at` | Embedding text = title + tasks + requirements | Decided (AI-21, AI-33, AI-40, AI-79, AI-81) |
| `job_skills` | `job_id` FK, `skill_id` FK, `requirement_type`, `confidence`, `evidence`, `method`, `extractor_version`; PK `(job_id, skill_id)` | `confidence` < 0.6 does not count in demand | Decided (AI-18, AI-22) |
| `unmatched_terms` | `term`, `count`, `first_seen`, `last_seen`, `suggestions varchar(40)[3]`, `status` (`open`, `alias_added`, `new_skill`, `ignored`) | First review: top 100, then top 20 weekly | Decided (AI-23, AI-87, AI-88); columns Proposed |
| `skill_demand` | `career_id`, `level`, `market`, `source`, `skill_id`, `period_start`, `period_end`, `job_count`, `demand_pct`, `trend_available`, `computed_at` | `computed_at` feeds `basis.demand_snapshot_at` in the gap report | Decided (AI-22, AI-41, AI-113) |

### 3.3 Content
| Table | Key columns | Notes | Label |
|---|---|---|---|
| `resources` | `resource_id varchar(60) PK` = `res_<skill_id>_<nn>`, `skill_id` FK, `level`, `title`, `url`, `type`, `duration_min`, `status` (`draft`, `reviewed`) | Top 10 skills only, 2–3 per skill. A person checks each link | Decided (AI-45, AI-104) |
| `questions` | `id uuid PK`, `skill_id` FK, `difficulty` (`easy`, `medium`, `hard`), `body`, `options jsonb` (4), `correct_index`, `explanation`, `status` | Assessment bank: 6 per skill (2 per difficulty), one correct answer, code allowed | Decided (AI-14, AI-105) |
| `quiz_questions` | `id uuid PK`, `skill_id` FK, `level`, `body`, `options jsonb` (4), `correct_index`, `explanation`, `status` | Separate from the assessment bank. 6 per (skill, level) = ~300. A quiz never changes the level | Decided (AI-106, AI-107) |

### 3.4 AI Service
| Table | Key columns | Notes | Label |
|---|---|---|---|
| `kb_documents` | `id uuid PK`, `source_url`, `title`, `lang`, `fetched_at` | Official docs | Decided (ARCH §5.2) |
| `kb_chunks` | `id uuid PK`, `document_id` FK, `skill_id` FK NULL, `heading`, `content`, `token_count` (≤ 400), `embedding vector(3072)` | Split by headings, no overlap. `skill_id` boosts ranking, never filters | Decided (AI-94, AI-95) |
| `user_embeddings` | `user_id uuid PK` FK → `users.id` **ON DELETE CASCADE**, `embedding vector(3072)`, `model_version`, `source_hash`, `updated_at` | Built at match time from the confirmed profile. If the API fails, the last stored one is used | Decided (AI-39, AI-97, AI-111, AI-124) |
| `ai_call_logs` | `id`, `user_id` FK **ON DELETE SET NULL**, `endpoint`, `module`, `model`, `tokens_in`, `tokens_out`, `cost_usd`, `latency_ms`, `error_code`, `retried bool`, `extra jsonb` (e.g. `rejected_count`, `extraction_mode`), `created_at` | Written by the LLM client wrapper | Decided (ARCH, AI-111, AI-122); columns Proposed |
| `eval_results` | `run_id`, `module` (M-01..M-13), `model_version`, `prompt_version`, `metric`, `value`, `threshold`, `dataset_version`, `n`, `run_at` | Written by `ml/eval`; feeds the Model Metrics screen | Decided (AI-112) |

### 3.5 Chat views (BD-5)
Read-only, filtered by the `user_id` in the request, no name, email or phone (AI-101):
1. **Profile:** skills, levels (measured or estimated), target.
2. **Latest gap report:** missing and weak skills, priority.
3. **Roadmap progress:** current week, completed tasks, overdue.

## 4. Answers to the Backend ERD checklist (§8)
| Backend question | Answer | Decision |
|---|---|---|
| `skills.skill_id` type and format | `varchar(40)`, CHECK `^[a-z0-9_]{1,40}$`, readable, never changes | AI-104 |
| `careers.career_id` | Same rule. `backend_developer`, `data_analyst`, `ml_engineer` | AI-104 |
| `questions.id` and answer format | UUID. 4 options, one correct. Scoring: +1 right, −1/3 wrong, 0 for "don't know" | AI-105 |
| `resources` PK and fields | `resource_id varchar(60)` = `res_<skill_id>_<nn>`; `url`, `title`, `type`, `duration_min`, `level` | AI-45, AI-104 |
| `gap_reports.calculation_basis` | JSON = the `basis` object of `GapReport`: cell, levels, markets, `job_count`, `sources`, `period_start`, `period_end`, `widened`, `demand_snapshot_at` | AI-113 |
| `student_level` + `estimated` snapshot | Yes. Name it `current_level` like the contract | AI-113 |
| Chat views | The 3 views in §3.5 | AI-101 |
| Data & AI section | This document | AI-60 |

## 5. Notes on Backend tables (from AI decisions)
1. **`gap_items`:** add `target_level`, `distance` and `top3` (AI-113). Rename `student_level` to `current_level` to match the contract.
2. **`plan_lessons.lesson_type`:** allowed values must include `practice` (practice time, ×1.5 rule, `resource_id` NULL) (AI-107).
3. **Quizzes are missing:** one quiz per weekly module, 4 questions from `quiz_questions`, linked to the module, not the lesson. Submit returns `retest_suggested` and never changes `user_skills.level` (AI-106, AI-107).
4. **`user_skills.source`:** stays `cv`, `assessment`, `manual`, with no `quiz` (AI-106).
5. **Delete:** user deletion also removes `user_embeddings` through the FK cascade, and keeps `ai_call_logs` rows without the user (AI-111).
