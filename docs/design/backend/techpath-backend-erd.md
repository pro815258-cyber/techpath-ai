# TechPath AI — Backend ERD
**Owner:** Kirolos Emad — Backend Dev 1  
**Architecture baseline:** `ARCHITECTURE.md` v2 — 21 Dec 2026  
**Document status:** Backend design draft, prepared for cross-team review  
**Repository destination:** `docs/design/backend/erd.md`

---

## 1. Scope and ownership

This document defines the **Backend-owned user domain**. It does not redefine the Data & AI schema.

### Backend owns and writes
- User accounts, profiles, education, experience, projects, interests and skills.
- CV upload metadata and the saved draft/review state.
- User targets and assessment attempts/answers.
- Gap reports and their items.
- Roadmaps, weeks, modules, lessons and daily tasks.
- Progress events.
- Chat sessions and messages.
- Refresh-token records (proposed persistence design for the auth flow).

### Data & AI owns and writes
- `careers`, `skills`, `skill_aliases`, `career_skills`.
- `questions`, `resources`.
- Jobs, job skills, demand, trends and unmatched terms.
- AI knowledge-base data, user embeddings and AI call logs.

The Backend may reference IDs from Data & AI-owned entities, but does not create or write those tables. The exact external ID types and constraints must match the Data & AI schema before migrations are created.

### Design labels
- **Architecture:** explicitly present in `ARCHITECTURE.md` v2.
- **Proposed:** a practical database detail added to implement an Architecture requirement; review it before migration.
- **Cross-team confirmation:** an ID, field shape or contract that must match Data & AI or Flutter.

The architecture requires one writer per table, Backend ownership of user-domain tables, and a unified BD-2 ERD with separate ownership sections.

---

## 2. Backend ER Diagram

The diagram below contains only Backend-owned tables. References to Data & AI-owned entities are listed in Section 4 so the diagram does not imply that Backend owns those tables.

```mermaid
erDiagram
    USERS ||--|| PROFILES : has
    USERS ||--o{ EDUCATION : has
    USERS ||--o{ EXPERIENCE : has
    USERS ||--o{ PROJECTS : has
    USERS ||--o{ USER_INTERESTS : has
    USERS ||--o{ USER_SKILLS : has
    USERS ||--o{ CV_UPLOADS : uploads
    USERS ||--o| USER_TARGETS : selects
    USERS ||--o{ REFRESH_TOKENS : owns

    USERS ||--o{ ASSESSMENT_ATTEMPTS : takes
    ASSESSMENT_ATTEMPTS ||--o{ ATTEMPT_ANSWERS : contains

    USERS ||--o{ GAP_REPORTS : receives
    GAP_REPORTS ||--o{ GAP_ITEMS : contains

    USERS ||--o{ ROADMAPS : follows
    ROADMAPS ||--o{ PLAN_WEEKS : contains
    PLAN_WEEKS ||--o{ PLAN_MODULES : contains
    PLAN_MODULES ||--o{ PLAN_LESSONS : contains
    PLAN_LESSONS ||--o{ DAILY_TASKS : schedules

    USERS ||--o{ PROGRESS_EVENTS : generates
    USERS ||--o{ CHAT_SESSIONS : opens
    CHAT_SESSIONS ||--o{ CHAT_MESSAGES : contains

    USERS {
        uuid id PK
        varchar email UK
        text password_hash
        varchar role
        timestamptz created_at
        timestamptz updated_at
    }

    PROFILES {
        uuid user_id PK, FK
        varchar full_name
        varchar headline
        text bio
        varchar phone
        timestamptz created_at
        timestamptz updated_at
    }

    EDUCATION {
        uuid id PK
        uuid user_id FK
        varchar institution
        varchar degree
        varchar field_of_study
        date start_date
        date end_date
        boolean is_current
        timestamptz created_at
        timestamptz updated_at
    }

    EXPERIENCE {
        uuid id PK
        uuid user_id FK
        varchar company
        varchar job_title
        varchar employment_type
        date start_date
        date end_date
        boolean is_current
        text description
        timestamptz created_at
        timestamptz updated_at
    }

    PROJECTS {
        uuid id PK
        uuid user_id FK
        varchar name
        text description
        text project_url
        date start_date
        date end_date
        timestamptz created_at
        timestamptz updated_at
    }

    USER_INTERESTS {
        uuid id PK
        uuid user_id FK
        varchar interest
        varchar category
        timestamptz created_at
    }

    USER_SKILLS {
        uuid user_id PK, FK
        string skill_id PK, FK
        varchar level
        varchar source
        boolean estimated
        real confidence
        text evidence
        timestamptz updated_at
    }

    CV_UPLOADS {
        uuid id PK
        uuid user_id FK
        varchar original_file_name
        varchar mime_type
        bigint file_size_bytes
        text private_storage_key
        varchar status
        jsonb draft_profile
        varchar error_code
        varchar model_version
        timestamptz uploaded_at
        timestamptz processed_at
        timestamptz reviewed_at
    }

    USER_TARGETS {
        uuid user_id PK, FK
        string career_id FK
        varchar level
        varchar market
        timestamptz updated_at
    }

    REFRESH_TOKENS {
        uuid id PK
        uuid user_id FK
        text token_hash UK
        uuid token_family_id
        timestamptz expires_at
        timestamptz revoked_at
        uuid replaced_by_token_id FK
        timestamptz created_at
    }

    ASSESSMENT_ATTEMPTS {
        uuid id PK
        uuid user_id FK
        string skill_id FK
        varchar status
        real score_pct
        varchar measured_level
        timestamptz started_at
        timestamptz submitted_at
    }

    ATTEMPT_ANSWERS {
        uuid attempt_id PK, FK
        uuid question_id PK, FK
        jsonb answer
        boolean is_correct
        timestamptz answered_at
    }

    GAP_REPORTS {
        uuid id PK
        uuid user_id FK
        string career_id
        varchar target_level
        varchar market
        jsonb calculation_basis
        text explanation
        timestamptz generated_at
    }

    GAP_ITEMS {
        uuid gap_report_id PK, FK
        string skill_id PK, FK
        real demand_pct
        varchar student_level
        boolean estimated
        varchar status
        real priority
    }

    ROADMAPS {
        uuid id PK
        uuid user_id FK
        string career_id
        varchar level
        varchar market
        numeric hours_per_day
        smallint days_per_week
        integer total_weeks
        varchar model_version
        varchar status
        timestamptz created_at
    }

    PLAN_WEEKS {
        uuid id PK
        uuid roadmap_id FK
        integer week_number
    }

    PLAN_MODULES {
        uuid id PK
        uuid plan_week_id FK
        varchar skill_id
        varchar title
        integer sort_order
    }

    PLAN_LESSONS {
        uuid id PK
        uuid plan_module_id FK
        string resource_id
        varchar lesson_type
        varchar title
        text resource_url
        integer duration_min
        integer sort_order
    }

    DAILY_TASKS {
        uuid id PK
        uuid plan_lesson_id FK
        integer day
        varchar type
        integer minutes
        varchar status
        timestamptz completed_at
    }

    PROGRESS_EVENTS {
        uuid id PK
        uuid user_id FK
        varchar event_type
        varchar entity_type
        uuid entity_id
        jsonb payload
        timestamptz created_at
    }

    CHAT_SESSIONS {
        uuid id PK
        uuid user_id FK
        timestamptz created_at
        timestamptz updated_at
    }

    CHAT_MESSAGES {
        uuid id PK
        uuid session_id FK
        varchar sender
        text content
        jsonb sources
        jsonb quick_replies
        boolean no_data
        varchar model_version
        timestamptz created_at
    }
```

---

## 3. Table specifications

> Column lengths and several operational fields below are **Proposed** where Architecture v2 did not define them. The logical fields explicitly stated in Architecture v2 are preserved.

### 3.1 `users` — account

| Column | PostgreSQL type | Key / constraint | Status |
|---|---|---|---|
| `id` | `uuid` | PK, generated UUID | Architecture |
| `email` | `varchar(255)` | NOT NULL, unique | Architecture field; unique constraint Proposed |
| `password_hash` | `text` | NOT NULL; hashed password only | Architecture |
| `role` | `varchar(20)` | NOT NULL; `user` or `admin` | Architecture |
| `created_at` | `timestamptz` | NOT NULL, default `now()` | Proposed |
| `updated_at` | `timestamptz` | NOT NULL | Proposed |

Password hashing must use bcrypt or Argon2. No plaintext password is stored.

### 3.2 `profiles` — one-to-one user profile

| Column | PostgreSQL type | Key / constraint | Status |
|---|---|---|---|
| `user_id` | `uuid` | PK + FK → `users.id` | Architecture relationship; PK implementation Proposed |
| `full_name` | `varchar(150)` | Nullable | Proposed |
| `headline` | `varchar(180)` | Nullable | Proposed |
| `bio` | `text` | Nullable | Proposed |
| `phone` | `varchar(30)` | Nullable; collect only if needed | Proposed |
| `created_at`, `updated_at` | `timestamptz` | Audit timestamps | Proposed |

The architecture does not specify the exact profile columns. Confirm the fields with the product/UI team and avoid collecting unnecessary personal data.

### 3.3 `education`

| Column | PostgreSQL type | Key / constraint | Status |
|---|---|---|---|
| `id` | `uuid` | PK | Proposed |
| `user_id` | `uuid` | FK → `users.id`, NOT NULL | Architecture relationship |
| `institution` | `varchar(200)` | NOT NULL | Proposed |
| `degree` | `varchar(150)` | Nullable | Proposed |
| `field_of_study` | `varchar(150)` | Nullable | Proposed |
| `start_date` | `date` | Nullable | Proposed |
| `end_date` | `date` | Nullable | Proposed |
| `is_current` | `boolean` | NOT NULL, default false | Proposed |
| `created_at`, `updated_at` | `timestamptz` | Audit timestamps | Proposed |

### 3.4 `experience`

| Column | PostgreSQL type | Key / constraint | Status |
|---|---|---|---|
| `id` | `uuid` | PK | Proposed |
| `user_id` | `uuid` | FK → `users.id`, NOT NULL | Architecture relationship |
| `company` | `varchar(200)` | NOT NULL | Proposed |
| `job_title` | `varchar(180)` | NOT NULL | Proposed |
| `employment_type` | `varchar(40)` | Nullable | Proposed |
| `start_date`, `end_date` | `date` | `end_date` nullable | Proposed |
| `is_current` | `boolean` | NOT NULL, default false | Proposed |
| `description` | `text` | Nullable | Proposed |
| `created_at`, `updated_at` | `timestamptz` | Audit timestamps | Proposed |

### 3.5 `projects`

| Column | PostgreSQL type | Key / constraint | Status |
|---|---|---|---|
| `id` | `uuid` | PK | Proposed |
| `user_id` | `uuid` | FK → `users.id`, NOT NULL | Architecture relationship |
| `name` | `varchar(180)` | NOT NULL | Proposed |
| `description` | `text` | Nullable | Proposed |
| `project_url` | `text` | Nullable | Proposed |
| `start_date`, `end_date` | `date` | Nullable | Proposed |
| `created_at`, `updated_at` | `timestamptz` | Audit timestamps | Proposed |

### 3.6 `user_interests` — proposed addition

The Profile API lists CRUD `/me/interests`, but Architecture v2 does not show an interests table. This table is proposed so the API has a clear persistence target.

| Column | PostgreSQL type | Key / constraint | Status |
|---|---|---|---|
| `id` | `uuid` | PK | Proposed |
| `user_id` | `uuid` | FK → `users.id`, NOT NULL | Proposed |
| `interest` | `varchar(120)` | NOT NULL | Proposed |
| `category` | `varchar(80)` | Nullable | Proposed |
| `created_at` | `timestamptz` | NOT NULL, default `now()` | Proposed |

Suggested unique constraint: `UNIQUE (user_id, interest)`.

### 3.7 `user_skills` — skill proficiency

| Column | PostgreSQL type | Key / constraint | Status |
|---|---|---|---|
| `user_id` | `uuid` | PK part + FK → `users.id` | Architecture |
| `skill_id` | **Must match Data & AI `skills.skill_id` type exactly** | PK part + external FK | Architecture |
| `level` | `varchar(20)` | `beginner`, `intermediate`, `advanced` | Architecture |
| `source` | `varchar(20)` | `cv`, `assessment`, `manual` | Architecture |
| `estimated` | `boolean` | NOT NULL; true until assessed | Architecture |
| `confidence` | `real` | 0–1 | Architecture field; range constraint Proposed |
| `evidence` | `text` | Evidence showing where the skill appeared | Architecture |
| `updated_at` | `timestamptz` | NOT NULL | Proposed |

**Suggested primary key:** `(user_id, skill_id)` because the high-level model shows one current proficiency record per user/skill. If skill-level history is needed, it should be modeled separately rather than allowing accidental duplicate current rows.

CV-derived proficiency remains estimated until an assessment measures it. The architecture's estimate mapping is: CV skill list → Beginner; project → Intermediate; internship/job → Advanced.

### 3.8 `cv_uploads` — CV upload and extraction draft

The binary file itself is stored in private file storage. The database stores metadata and processing state, not a public file URL.

| Column | PostgreSQL type | Key / constraint | Status |
|---|---|---|---|
| `id` | `uuid` | PK; returned as `upload_id` | Proposed |
| `user_id` | `uuid` | FK → `users.id`, NOT NULL | Architecture relationship |
| `original_file_name` | `varchar(255)` | NOT NULL | Proposed |
| `mime_type` | `varchar(100)` | PDF or DOCX | Proposed |
| `file_size_bytes` | `bigint` | > 0 and ≤ 5 MB | Proposed |
| `private_storage_key` | `text` | NOT NULL; private storage reference | Proposed |
| `status` | `varchar(20)` | `processing`, `done`, `failed` | Architecture flow; stored enum Proposed |
| `draft_profile` | `jsonb` | Nullable until extraction completes | Proposed |
| `error_code` | `varchar(50)` | Nullable | Proposed |
| `model_version` | `varchar(100)` | Nullable; version returned by AI | Architecture response field; persistence Proposed |
| `uploaded_at` | `timestamptz` | NOT NULL | Proposed |
| `processed_at` | `timestamptz` | Nullable | Proposed |
| `reviewed_at` | `timestamptz` | Nullable | Proposed |

The Backend validates PDF/DOCX and file size before storage. The AI Service validates page count and extracted text. Maximum: 5 MB and 5 pages; text below 200 characters returns `CV_NOT_PARSEABLE`; processing beyond 30 seconds returns `CV_TIMEOUT`. The draft is not promoted to the user's profile/skills until reviewed by the user.

### 3.9 `user_targets` — selected career target

The architecture models at most one current target per user. The career is chosen after the student sees the ranked matches.

| Column | PostgreSQL type | Key / constraint | Status |
|---|---|---|---|
| `user_id` | `uuid` | PK + FK → `users.id` | Architecture relationship |
| `career_id` | **Must match Data & AI `careers.career_id` type exactly** | External FK | Architecture |
| `level` | `varchar(20)` | `internship` or `junior` | Architecture |
| `market` | `varchar(20)` | `egypt`, `remote`, `both`; default `both` | Architecture |
| `updated_at` | `timestamptz` | NOT NULL | Proposed |

### 3.10 `refresh_tokens` — proposed auth persistence

Architecture requires refresh-token rotation and logout revocation, but does not define a token table. This is a proposed implementation to persist those requirements.

| Column | PostgreSQL type | Key / constraint | Status |
|---|---|---|---|
| `id` | `uuid` | PK | Proposed |
| `user_id` | `uuid` | FK → `users.id`, NOT NULL | Proposed |
| `token_hash` | `text` | NOT NULL, unique; never store raw token | Proposed |
| `token_family_id` | `uuid` | NOT NULL; groups a rotation chain | Proposed |
| `expires_at` | `timestamptz` | NOT NULL | Architecture behavior; column Proposed |
| `revoked_at` | `timestamptz` | Nullable | Architecture behavior; column Proposed |
| `replaced_by_token_id` | `uuid` | Nullable self-FK → `refresh_tokens.id` | Proposed |
| `created_at` | `timestamptz` | NOT NULL | Proposed |

The exact access/refresh lifetimes remain an Auth contract item. Rotation and revocation are required; numeric lifetimes are proposed in the architecture.

### 3.11 `assessment_attempts` — assessment attempts

| Column | PostgreSQL type | Key / constraint | Status |
|---|---|---|---|
| `id` | `uuid` | PK | Proposed |
| `user_id` | `uuid` | FK → `users.id`, NOT NULL | Architecture relationship |
| `skill_id` | **Must match Data & AI `skills.skill_id` type exactly** | External FK | Architecture relationship implied by skill assessment |
| `status` | `varchar(20)` | Suggested: `in_progress`, `submitted`, `expired` | Proposed |
| `score_pct` | `numeric(5,2)` | 0–100 | Proposed |
| `measured_level` | `varchar(20)` | `beginner`, `intermediate`, `advanced` | Proposed |
| `started_at` | `timestamptz` | NOT NULL | Proposed |
| `submitted_at` | `timestamptz` | Nullable | Proposed |

A user can have multiple attempts for a skill over time. Assessment questions themselves are owned by Data & AI.

### 3.12 `attempt_answers` — submitted answers

| Column | PostgreSQL type | Key / constraint | Status |
|---|---|---|---|
| `attempt_id` | `uuid` | PK part + FK → `assessment_attempts.id` | Architecture relationship |
| `question_id` | `uuid` | PK part + external FK → Data & AI `questions.id` | Architecture cross-reference |
| `answer` | `jsonb` | Submitted answer representation | Proposed; confirm with DF-1 |
| `is_correct` | `boolean` | Nullable until scored | Proposed |
| `answered_at` | `timestamptz` | NOT NULL | Proposed |

Suggested PK: `(attempt_id, question_id)` — one final answer per question per attempt. If the product requires multiple answer changes/history, use a separate answer ID and attempt sequence instead.

### 3.13 `gap_reports` — saved market-gap result

| Column | PostgreSQL type | Key / constraint | Status |
|---|---|---|---|
| `id` | `uuid` | PK | Proposed |
| `user_id` | `uuid` | FK → `users.id`, NOT NULL | Architecture relationship |
| `career_id` | **Must match Data & AI `careers.career_id` type exactly** | External reference | Proposed persistence detail |
| `target_level` | `varchar(20)` | `internship` or `junior` | Proposed |
| `market` | `varchar(20)` | `egypt`, `remote`, `both` | Proposed |
| `calculation_basis` | `jsonb` | Records effective market/level basis after small-cell fallback | Proposed |
| `explanation` | `text` | Nullable; numbers must remain available if explanation fails | Architecture behavior; persistence Proposed |
| `generated_at` | `timestamptz` | NOT NULL | Proposed |

`calculation_basis` lets the API explain whether Internship was combined with Junior and/or whether Egypt and Remote were combined when data cells were too small. The exact JSON schema should be agreed with Data & AI.

### 3.14 `gap_items` — per-skill gap rows

| Column | PostgreSQL type | Key / constraint | Status |
|---|---|---|---|
| `gap_report_id` | `uuid` | PK part + FK → `gap_reports.id` | Architecture relationship |
| `skill_id` | **Must match Data & AI `skills.skill_id` type exactly** | PK part + external FK | Architecture |
| `demand_pct` | `numeric(5,2)` | Demand percentage | Architecture |
| `status` | `varchar(20)` | `missing`, `weak`, `strong` | Architecture |
| `priority` | `numeric(8,4)` | Calculated priority | Architecture |
| `student_level` | `varchar(20)` | Student level at report time | Proposed snapshot |
| `estimated` | `boolean` | Whether that level was estimated | Proposed snapshot |

The `student_level` and `estimated` snapshots preserve the state used to generate an older report. These fields also support the chart-ready Gap result. They are proposed pending the Data & AI/Flutter contract review.

### 3.15 `roadmaps` — generated roadmap and scheduler inputs

| Column | PostgreSQL type | Key / constraint | Status |
|---|---|---|---|
| `id` | `uuid` | PK | Proposed |
| `user_id` | `uuid` | FK → `users.id`, NOT NULL | Architecture relationship |
| `career_id` | **Must match Data & AI `careers.career_id` type exactly** | External reference | Proposed persistence detail |
| `level` | `varchar(20)` | `internship` or `junior` | Architecture concept |
| `market` | `varchar(20)` | `egypt`, `remote`, `both` | Architecture/API output |
| `hours_per_day` | `numeric(4,2)` | > 0 | Architecture input |
| `days_per_week` | `smallint` | 1–7 | Architecture input |
| `total_weeks` | `integer` | > 0 | Architecture output |
| `model_version` | `varchar(100)` | AI model/workflow version | Architecture |
| `status` | `varchar(20)` | Suggested: `active`, `completed`, `paused`, `superseded` | Proposed |
| `created_at` | `timestamptz` | NOT NULL | Proposed |

The AI Learning workflow supplies skills, resources and hours. Backend code calculates the weekly/daily schedule and persists the roadmap.

### 3.16 `plan_weeks`

| Column | PostgreSQL type | Key / constraint | Status |
|---|---|---|---|
| `id` | `uuid` | PK | Proposed |
| `roadmap_id` | `uuid` | FK → `roadmaps.id`, NOT NULL | Architecture relationship |
| `week_number` | `integer` | > 0; unique within a roadmap | Proposed |

Suggested unique constraint: `UNIQUE (roadmap_id, week_number)`.

### 3.17 `plan_modules`

| Column | PostgreSQL type | Key / constraint | Status |
|---|---|---|---|
| `id` | `uuid` | PK | Proposed |
| `plan_week_id` | `uuid` | FK → `plan_weeks.id`, NOT NULL | Architecture relationship |
| `skill_id` | **Must match Data & AI `skills.skill_id` type exactly** | External reference | Proposed |
| `title` | `varchar(180)` | NOT NULL | Proposed |
| `sort_order` | `integer` | ≥ 0 | Proposed |

### 3.18 `plan_lessons`

| Column | PostgreSQL type | Key / constraint | Status |
|---|---|---|---|
| `id` | `uuid` | PK | Proposed |
| `plan_module_id` | `uuid` | FK → `plan_modules.id`, NOT NULL | Architecture relationship |
| `resource_id` | **Type must match Data & AI `resources` primary key** | Nullable external FK/reference | Cross-team confirmation |
| `lesson_type` | `varchar(40)` | Resource-backed or general explanation | Proposed |
| `title` | `varchar(200)` | NOT NULL | Proposed |
| `resource_url` | `text` | Nullable snapshot | Proposed |
| `duration_min` | `integer` | Nullable; ≥ 0 | Proposed |
| `sort_order` | `integer` | ≥ 0 | Proposed |

Keep resource details as a snapshot in the lesson so an already-created study plan does not unexpectedly change if a resource entry is edited later. `resource_id` is nullable because the architecture allows a general explanation when there is no suitable resource. Confirm the exact `resources` key and fields under DF-4 before adding a physical FK.

### 3.19 `daily_tasks`

| Column | PostgreSQL type | Key / constraint | Status |
|---|---|---|---|
| `id` | `uuid` | PK | Architecture |
| `plan_lesson_id` | `uuid` | FK → `plan_lessons.id`, NOT NULL | Architecture relationship |
| `day` | `integer` | Day number in the study plan | Architecture |
| `type` | `varchar(20)` | `lesson`, `quiz`, `task`, `project` | Architecture |
| `minutes` | `integer` | > 0 | Architecture |
| `status` | `varchar(20)` | Suggested: `todo`, `in_progress`, `completed` | Architecture field; values Proposed |
| `completed_at` | `timestamptz` | Nullable | Proposed |

### 3.20 `progress_events`

| Column | PostgreSQL type | Key / constraint | Status |
|---|---|---|---|
| `id` | `uuid` | PK | Proposed |
| `user_id` | `uuid` | FK → `users.id`, NOT NULL | Architecture relationship |
| `event_type` | `varchar(50)` | e.g. `task_completed`, `quiz_submitted`, `skill_level_updated`, `replanned` | Proposed |
| `entity_type` | `varchar(40)` | Type of related record | Proposed |
| `entity_id` | `uuid` | Related record ID; polymorphic reference | Proposed |
| `payload` | `jsonb` | Event details | Proposed |
| `created_at` | `timestamptz` | NOT NULL | Proposed |

Design rule: `daily_tasks.status` is the current state of a scheduled task; `progress_events` is the history/audit trail. Progress calculations and replanning are deterministic Backend logic, not an LLM.

### 3.21 `chat_sessions`

| Column | PostgreSQL type | Key / constraint | Status |
|---|---|---|---|
| `id` | `uuid` | PK | Proposed |
| `user_id` | `uuid` | FK → `users.id`, NOT NULL | Architecture relationship |
| `created_at` | `timestamptz` | NOT NULL | Proposed |
| `updated_at` | `timestamptz` | NOT NULL | Proposed |

### 3.22 `chat_messages`

| Column | PostgreSQL type | Key / constraint | Status |
|---|---|---|---|
| `id` | `uuid` | PK | Proposed |
| `session_id` | `uuid` | FK → `chat_sessions.id`, NOT NULL | Architecture relationship |
| `sender` | `varchar(20)` | `user` or `assistant` | Proposed |
| `content` | `text` | NOT NULL | Proposed |
| `sources` | `jsonb` | Sources from AI response | Proposed |
| `quick_replies` | `jsonb` | Quick replies from AI response | Proposed |
| `no_data` | `boolean` | NOT NULL, default false | Proposed |
| `model_version` | `varchar(100)` | AI response version | Architecture response field; persistence Proposed |
| `created_at` | `timestamptz` | NOT NULL | Proposed |

Backend stores chat sessions and messages and enforces the approximate 30-message-per-student daily limit.

---

## 4. Cross-team references — not Backend-owned tables

These references must be aligned with the Data & AI schema. The Backend must not independently create or migrate these tables.

| Backend table.column | References | Why it exists | Required confirmation |
|---|---|---|---|
| `user_skills.skill_id` | `skills.skill_id` | Student's normalized skill | Exact type, format and canonical ID |
| `user_targets.career_id` | `careers.career_id` | Selected target career | Exact type and allowed career IDs |
| `assessment_attempts.skill_id` | `skills.skill_id` | Skill being tested | Exact type and skill ID rules |
| `attempt_answers.question_id` | `questions.id` | Question answered | UUID and DF-1 question schema |
| `gap_items.skill_id` | `skills.skill_id` | Skill included in gap result | Exact type and taxonomy version behavior |
| `gap_reports.career_id` | `careers.career_id` | Career used for gap calculation | Exact career ID |
| `roadmaps.career_id` | `careers.career_id` | Career used for learning plan | Exact career ID |
| `plan_modules.skill_id` | `skills.skill_id` | Skill taught by a module | Exact type and ID |
| `plan_lessons.resource_id` | `resources` primary key | Curated learning resource | Exact PK type and DF-4 resource fields |

**Migration rule:** add a physical cross-team FK only after both teams agree on the referenced key's exact type and the Data & AI migration/table is available. Until then, document it as an external reference in the unified ERD.

---

## 5. Constraints and indexes

### Required or strongly recommended constraints

1. `users.email`: NOT NULL and unique. Prefer a unique index on `lower(email)` so case differences do not create duplicate accounts.
2. `users.role`: CHECK in (`user`, `admin`).
3. `user_skills`: composite PK `(user_id, skill_id)`; CHECK level in (`beginner`, `intermediate`, `advanced`); CHECK source in (`cv`, `assessment`, `manual`); CHECK confidence between 0 and 1.
4. `user_targets`: CHECK level in (`internship`, `junior`); CHECK market in (`egypt`, `remote`, `both`); default market `both`.
5. `user_interests`: unique `(user_id, interest)`.
6. `cv_uploads`: CHECK file size > 0 and ≤ 5 MB; CHECK status in (`processing`, `done`, `failed`).
7. `refresh_tokens.token_hash`: NOT NULL and unique. Never store the raw refresh token.
8. `assessment_attempts.score_pct`: if stored as percentage, CHECK between 0 and 100.
9. `attempt_answers`: composite PK `(attempt_id, question_id)`.
10. `gap_items`: composite PK `(gap_report_id, skill_id)`; demand percentage range 0–100; priority non-negative.
11. `roadmaps.hours_per_day`: > 0; `days_per_week` between 1 and 7; `total_weeks` > 0.
12. `plan_weeks`: unique `(roadmap_id, week_number)` and week number > 0.
13. `plan_modules` and `plan_lessons`: non-negative `sort_order`.
14. `daily_tasks`: minutes > 0; status and type restricted to approved values.
15. `chat_messages.sender`: CHECK in (`user`, `assistant`).

### Indexes for expected queries

- `users`: unique index on `lower(email)`.
- Every child table: index its `user_id` FK where user-scoped listing is expected.
- `cv_uploads`: `(user_id, uploaded_at DESC)`.
- `refresh_tokens`: `(user_id, expires_at)` and unique `token_hash`.
- `assessment_attempts`: `(user_id, skill_id, started_at DESC)`.
- `gap_reports`: `(user_id, generated_at DESC)`.
- `roadmaps`: `(user_id, created_at DESC)`.
- `plan_weeks`: unique `(roadmap_id, week_number)`.
- `plan_modules`: `(plan_week_id, sort_order)`.
- `plan_lessons`: `(plan_module_id, sort_order)`.
- `daily_tasks`: `(plan_lesson_id)` and `(status)`.
- `progress_events`: `(user_id, created_at DESC)`.
- `chat_sessions`: `(user_id, updated_at DESC)`.
- `chat_messages`: `(session_id, created_at)`.

Do not add indexes without a query/use case. PostgreSQL does not automatically create indexes on the referencing side of every foreign key.

---

## 6. Delete behavior and privacy

Proposed defaults:
- Deleting a user cascades to their profile, education, experience, projects, interests, skills, CV metadata, targets, refresh tokens, attempts, gap reports/items, roadmaps/plans/tasks, progress events and chat sessions/messages.
- Deleting an assessment attempt cascades to its answers.
- Deleting a gap report cascades to its gap items.
- Deleting a roadmap cascades through weeks, modules, lessons and daily tasks.
- Deleting a chat session cascades to its messages.
- Deleting the CV metadata row is not enough: the Backend must also delete the private file object from storage.
- External shared taxonomy/question/resource records should not be deleted by cascading from a user record.

Real CVs and student data must never be committed to the repository. Secrets remain in environment variables; only `.env.example` belongs in Git.

---

## 7. Backend API coverage

The Backend tables in this ERD support these documented API areas:

| API area | Tables involved |
|---|---|
| Auth | `users`, `refresh_tokens` |
| Profile | `profiles`, `education`, `experience`, `projects`, `user_interests`, `user_skills`, `user_targets` |
| CV | `cv_uploads`, then `profiles`, `education`, `experience`, `projects`, `user_skills` after user review |
| Careers | `user_skills`, `user_targets` (match response itself need not be persisted unless separately agreed) |
| Assessment | `assessment_attempts`, `attempt_answers`, `user_skills` |
| Gap and market | `gap_reports`, `gap_items`, `user_targets`, `user_skills` |
| Roadmap | `roadmaps`, `plan_weeks`, `plan_modules`, `plan_lessons`, `daily_tasks` |
| Progress | `daily_tasks`, `progress_events`, `user_skills` |
| Chat | `chat_sessions`, `chat_messages` |
| Admin | Aggregated queries/views; AI metrics are written by AI Service, not Backend |

The current public API list is in `ARCHITECTURE.md` §8.1. This ERD does not add endpoints beyond that list.

---

## 8. Cross-team review checklist (for the next AI review)

Only the following items need Data & AI confirmation. The Backend-owned structure is documented above.

- [ ] Confirm exact `skills.skill_id` type and ID format.
- [ ] Confirm exact `careers.career_id` type and canonical IDs.
- [ ] Confirm `questions.id` is UUID and confirm the answer format / question types under DF-1.
- [ ] Confirm `resources` primary key type and the resource fields under DF-4 (`url`, `duration`, `type`, title).
- [ ] Confirm whether `gap_reports.calculation_basis` should use a specific JSON shape or explicit columns for effective market/level.
- [ ] Confirm the `student_level` + `estimated` snapshot fields needed by the DF-2 chart-ready response.
- [ ] Confirm the exact allowlisted read-only views for the Chatbot under BD-5; AI must not query arbitrary Backend tables.
- [ ] Review Backend's section of the unified BD-2 ERD and provide the Data & AI-owned section in the same document.

### Backend decisions to confirm internally (not AI schema decisions)

- [ ] Product/UI confirms the minimal `profiles` fields.
- [ ] Backend team agrees on the proposed `user_interests` table because `/me/interests` CRUD exists in the API list.
- [ ] Backend team agrees on the proposed `refresh_tokens` persistence table and token-family/reuse-detection behavior.
- [ ] Backend team agrees on `progress_events` as an append-only event history alongside current `daily_tasks.status`.
- [ ] Backend team confirms whether `attempt_answers` permits one final answer per question per attempt or needs answer history.

---

## 9. Acceptance criteria for the ERD task

- [ ] All 20 Backend user-domain entities from Architecture v2 are represented.
- [ ] The proposed `user_interests` table is documented because the API exposes interests CRUD.
- [ ] The proposed `refresh_tokens` table is documented because refresh rotation/revocation must be persisted.
- [ ] Every Backend table has a primary key.
- [ ] Every Backend-to-Backend relationship has a documented foreign key.
- [ ] Cross-team references are identified without claiming ownership of Data & AI tables.
- [ ] Decided Architecture fields are preserved (`user_skills`, `user_targets`, `gap_items`, `daily_tasks`).
- [ ] Proposed fields, constraints and statuses are labeled for review.
- [ ] CV draft is stored separately from confirmed user skills/profile data.
- [ ] Roadmap hierarchy is Weeks → Modules → Lessons → Daily Tasks.
- [ ] Chatbot access is limited to allowlisted views, not unrestricted Backend table access.
- [ ] No real CVs, student data or secrets are included in the repository.

---

## 10. Architecture references

- §4.3 — Backend modules and team split.
- §5.1–§5.3 — User-domain ERD, field definitions and table ownership.
- §6.1–§6.4 — CV, Career/Gap, Roadmap and Chat flows.
- §7 — Skill levels, Gap priority, plan calculation and progress rules.
- §8.1–§8.2 — Backend public API and internal AI API.
- §9.1–§9.5 — Authentication, privacy, reliability, cost and error handling.
- §12.2 — Contracts BF-1…BF-6 and BD-1…BD-8, especially BD-2, BD-5, DF-1, DF-2 and DF-4.
