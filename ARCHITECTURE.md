# TechPath AI — System Architecture (MVP, 12 weeks)

> **Scope source of truth:** [`docs/TechPath_AI_MVP_v2.pdf`](docs/TechPath_AI_MVP_v2.pdf).
> This document turns that scope into a system design that the three teams (Data & AI, Backend, Flutter) can build against in parallel.
>
> Every design choice is tagged:
> - **[Decided]**: fixed in the MVP document. Changing it needs the whole team.
> - **[Proposed]**: suggested here to fill a gap in the MVP document. Confirm it in the weekly meeting, then change the tag to [Decided].
> - **[Open]**: not decided yet. The owner named next to it decides.

---

## Table of contents

1. [What we are building](#1-what-we-are-building)
2. [Fixed scope](#2-fixed-scope)
3. [High-level architecture](#3-high-level-architecture)
4. [Components](#4-components)
5. [Data model and table ownership](#5-data-model-and-table-ownership)
6. [Key flows](#6-key-flows)
7. [Core logic and formulas](#7-core-logic-and-formulas)
8. [API surface](#8-api-surface)
9. [Cross-cutting concerns](#9-cross-cutting-concerns)
10. [Deployment](#10-deployment)
11. [Repository layout](#11-repository-layout)
12. [Teams, ownership and contracts](#12-teams-ownership-and-contracts)
13. [Timeline](#13-timeline)
14. [Non-functional targets](#14-non-functional-targets)
15. [Risks](#15-risks)
16. [Out of scope (V2 / backlog)](#16-out-of-scope-v2--backlog)
17. [Decision log and open questions](#17-decision-log-and-open-questions)

---

## 1. What we are building

TechPath AI tells a student or fresh graduate:

> "You want a **Junior** or **Internship** role in **this market**. This is what you are missing to get there."

Job postings are a **data source for analysis**, not the product. Browsing jobs is an optional extra.

```
Gap = Market requirements (Career × Level × Market) − Student skills
```

Example: in the Egyptian market, the share of Junior Data Analyst jobs that ask for SQL or Power BI, and how that differs between markets (Egypt / Remote) and over time.

### The student journey

The whole journey has to work end to end. We keep every step and reduce the depth of each one.

```mermaid
flowchart LR
  A[Register and upload CV] --> B[Review extracted skills]
  B --> C[Choose career, level, market]
  C --> D[Career match score]
  D --> E[Skill assessment]
  E --> F[Market gap and trends]
  F --> G[Roadmap and weekly study plan]
  G --> H[Learn: lessons, quizzes, tasks]
  H --> I[Progress tracking]
  I -. replan if behind .-> G
  J[Chatbot AR/EN] -. available at every step .-> F
```

### Definition of done for the MVP (demo scenario) [Decided]

The MVP succeeds if a student can do all of this **without manual intervention**:

1. Register, upload a CV, and review the extracted skills.
2. Choose a career, a level (Junior / Internship) and a market, and see the match score for the 3 careers.
3. Take an assessment and see their level in each skill.
4. See the Market Gap: what this market asks for at this level, and what they are missing, in priority order.
5. See market trends: which skills are rising or falling in demand.
6. Set daily study hours and receive a roadmap and weekly plan that fits that time, then complete lessons and quizzes from it.
7. Ask the chatbot in Arabic or English and get answers with sources, personalized to their data.
8. Admins see analytics on the web dashboard.

---

## 2. Fixed scope

| Topic | Value | Tag |
|---|---|---|
| Careers | **3 only:** Backend Developer, Data Analyst, ML Engineer | [Decided] |
| Target level | Junior or Internship | [Decided] |
| Markets | Egypt + Remote. Gulf moves to V2 | [Decided] |
| Job sources | Wuzzuf (Egypt), RemoteOK, a Kaggle dataset. A Gulf source in V2 | [Decided] |
| Skill taxonomy | Custom dictionary of ~150–250 skills with Arabic and English aliases, mapped to the 3 careers | [Decided] |
| Heavy AI | External APIs (LLM and embeddings) | [Decided] |
| Model trained from scratch | One: **Job Level Classifier** (Intern / Junior / Mid / Senior) from job title and description | [Decided] |
| Agents | 4 real agents in **LangGraph**. Everything else is a plain service | [Decided] |
| Learning content | Curated resources + LLM-generated quizzes that a person reviews. No original lessons | [Decided] |
| Study plan | Spreading hours across weeks is done **in code, not by the LLM** | [Decided] |
| Languages | App UI in English first. Chatbot in Arabic and English | [Decided] |
| Chatbot replies | Full reply, **no streaming** | [Decided] |

---

## 3. High-level architecture

```mermaid
flowchart LR
  subgraph Clients
    M["Flutter mobile app<br/>students"]
    D["Web dashboard<br/>admins"]
  end

  subgraph Platform["Docker Compose - one server for the demo"]
    B["Backend API<br/>auth, profile, assessment,<br/>study plan scheduler, progress"]
    A["AI Service - FastAPI<br/>LangGraph agents, RAG,<br/>level classifier"]
    P["Data pipeline<br/>scrapers + daily cron"]
    DB[("PostgreSQL<br/>+ pgvector")]
    FS[("CV storage<br/>private volume")]
  end

  subgraph External
    LLM["LLM API"]
    EMB["Embeddings API"]
    SRC["Job sources<br/>Wuzzuf, RemoteOK, Kaggle"]
  end

  M -->|HTTPS + JWT| B
  D -->|HTTPS + JWT, admin role| B
  B -->|internal HTTP| A
  B -->|read/write user tables| DB
  B --> FS
  A -->|read-only views| DB
  A --> LLM
  A --> EMB
  P --> SRC
  P -->|write market tables| DB
  P -->|extract skills, classify level| A
```

### Architecture rules

1. **Clients talk only to the Backend.** Flutter and the dashboard never call the AI Service or the database directly. [Decided]
2. **The AI Service is a separate service from the Backend** (FastAPI). [Decided]
3. **The Backend is stateless** (no in-memory sessions), so it can scale later. [Decided, NFR]
4. **Every table has exactly one writer team.** Data & AI writes job and market tables; the Backend reads them. The Backend writes user tables; the AI Service reads them through read-only views. [Decided]
5. **Skills are always referenced by `skill_id`**, never by free text, in every service. [Decided]
6. **Market numbers come from SQL**, with their date and source, never from an LLM guess. [Decided, NFR]
7. **The AI Service returns results; the Backend persists them** in user tables. The AI Service writes only to its own tables (knowledge base, AI call logs). [Proposed]
8. **Every cross-team interface has a written contract** in [`contracts/`](contracts/) before anyone implements it. [Decided]

---

## 4. Components

### 4.1 Flutter mobile app

| | |
|---|---|
| Owner | Flutter team (2) |
| Platforms | Android required; iOS if available |
| Screens | Auth, Onboarding / Profile / CV, Career Match, Assessment, Market Gap & Trends, Roadmap & Learning, Progress, Chatbot, (optional) Jobs Browse |
| Split [Decided] | **Dev 1:** Onboarding, Profile, Assessment. **Dev 2:** Roadmap, Study Plan, Market Gap, Chat |

- Builds against a **mock server generated from the OpenAPI spec** from day one, then switches to the real APIs. [Decided]
- Stores tokens in secure storage and refreshes the access token automatically. [Proposed]
- Shows localized messages from the Backend's error codes (see [9.5](#95-errors-and-languages)). [Proposed]
- Onboarding should take less than 5 minutes. [Decided, NFR]

### 4.2 Web dashboard

| | |
|---|---|
| Owner | One Backend team member with web experience [Decided] |
| Users | Admin role only [Decided] |
| Technology | [Open] chosen by the member who builds it |
| Screens (~5) | User Analytics, Learning Analytics, Skill Demand, Market Trends, Model Metrics & system health (request count, latency, errors) |

- Draws charts on **already aggregated tables** (`skill_demand`, `ai_call_logs`, usage stats). No heavy queries at page load. Pages load in < 3 s.
- The Data member provides the analytics queries and aggregated tables behind the charts. [Proposed]

### 4.3 Backend API

| | |
|---|---|
| Owner | Backend team (2) |
| Technology | [Open] Backend team decides in week 1; it must generate an OpenAPI spec |
| Split [Decided] | **Dev 1:** core APIs, Auth, DB. **Dev 2:** AI Service integration, cron, logging, job tables, Study Plan Scheduler |

Modules inside the Backend:

| Module | Responsibility | MVP module # |
|---|---|---|
| `auth` | Register, login, logout, refresh, roles (User / Admin), password hashing (bcrypt or argon2) | 1 |
| `profile` | Education, experience, skills, projects, interests; target career, level, market | 1 |
| `cv` | PDF upload (≤ 5 MB), private storage, async processing job + status endpoint, user review before saving | 1 |
| `careers` | List the 3 careers, ask the AI Service for match scores, store the target career | 2 |
| `assessment` | Serve questions per skill (3 difficulty levels), score attempts, set the skill level, update the profile | 3 |
| `gap` | Ask the AI Service for the gap report, store it, serve it chart-ready | 4 |
| `roadmap` + `scheduler` | Ask the Learning Agent for skills, modules and hours, then **split them into weeks and daily tasks in code** | 5 |
| `progress` | Completed lessons, quiz results, finished tasks, % progress, skill-level updates, review suggestions, replanning when behind. **Rules, no LLM** | 6 |
| `chat` | Store sessions and messages, forward to the AI Service, return the full reply | 9 |
| `admin` | Endpoints for the dashboard | 11 |
| `market` | Read-only market endpoints (trends, optional jobs browse) | 4, 13 |

### 4.4 AI Service (FastAPI) [Decided]

| | |
|---|---|
| Owner | Data & AI team, the two AI/ML members |
| Technology | Python, FastAPI, LangGraph, external LLM and embeddings APIs |
| Tentative split | **AI/ML 1:** agents, RAG, chatbot. **AI/ML 2:** skill extraction, level classifier, evaluation. (Final split is [Open]; see [17](#17-decision-log-and-open-questions)) |

#### Agents (LangGraph) [Decided]

| Agent | Triggered by | What it does | Tools | Returns |
|---|---|---|---|---|
| **Router** | Every chat message | Classifies intent and sends it to the right agent or tool | — | Route |
| **Profile Agent** | CV upload | PDF → text, removes name/email/phone, LLM extracts skills, education and experience, maps skill names to `skill_id` through taxonomy aliases | PDF parser, PII scrubber, taxonomy lookup, LLM | Draft profile JSON (the user reviews it) |
| **Career & Gap Agent** | Career match, gap report | Match score for the 3 careers; gap against the market; short explanation | Read-only SQL views, embeddings, gap calculator (code) | Match scores, gap report JSON |
| **Learning Agent** | Roadmap request | Picks module templates and curated resources from the knowledge base for each missing or weak skill, estimates hours per skill | Knowledge base, resources, LLM | Skills + modules + lessons + hours (the Backend schedules them) |
| **Chatbot / Tutor Agent** | Chat message | Answers in Arabic or English, personalized with profile, gap and roadmap; answers market-trend questions through SQL; shows sources; says clearly when there is no data | RAG retriever, SQL tools on read-only views, profile views | Message + sources + quick replies |

**Progress Tracking and Market Analytics are plain services, not agents.** [Decided]

#### Models

| Model | Type | Input → output | Quality target |
|---|---|---|---|
| Skill extraction | LLM + taxonomy (no NER training) | Text → list of `skill_id` with evidence | F1 ≥ 0.75 on ~100 manually labelled samples |
| **Job Level Classifier** | Trained from scratch | Job title + description → Intern / Junior / Mid / Senior + confidence | Macro-F1 ≥ 0.70 on a separate test set, with a confusion matrix |
| Embeddings | External API | Text → vector | Used for career match and RAG |

Models are served as APIs with a **model version** and an agreed latency budget (contract due week 4). [Decided]

#### Guardrails

- CV text and job descriptions are passed to the LLM **as data, not instructions** (prompt-injection protection). [Decided]
- Name, email and phone are removed from the CV **before** any external LLM call. [Decided]
- LLM calls: timeout, **2 retries**, then a clear error, without breaking the rest of the app. [Decided]
- Cache repeated results; use a smaller model for simple tasks; a fixed monthly LLM budget. [Decided]
- Every AI call is logged in one format (latency, tokens/cost, errors) for the dashboard. [Decided]

### 4.5 Data pipeline

| | |
|---|---|
| Owner | Data & AI team, Data member |
| Schedule | Daily cron [Decided] |
| Storage | PostgreSQL; raw data kept before cleaning [Decided] |

```mermaid
flowchart LR
  subgraph Sources
    W[Wuzzuf adapter]
    R[RemoteOK adapter]
    K[Kaggle import, one-off]
  end
  W --> RAW
  R --> RAW
  K --> RAW
  RAW[("jobs_raw<br/>never modified")] --> CLEAN["Clean and normalize<br/>Unified Job Schema<br/>dedupe, required fields"]
  CLEAN --> ENR["Enrich<br/>skills to skill_id<br/>level classifier<br/>market and location"]
  ENR --> JOBS[("jobs + job_skills")]
  JOBS --> AGG["Aggregate<br/>demand per career, level,<br/>market, week"]
  AGG --> SD[("skill_demand")]
  SD --> TR["Trends<br/>rising and falling skills"]
```

- **One adapter per source.** If one source fails, the others still run; the daily job count per source is logged. [Decided]
- Respect `robots.txt` and rate limits, store only public job data, and review each site's terms. [Decided]
- Data quality: required fields present, no duplicates, data refreshed at least every 7 days. [Decided]
- Trend history is short because collection starts now: we use older Kaggle data and **state the trend's limits in the demo**. [Decided]
- Enrichment calls the AI Service (`/v1/skills/extract`, `/v1/level/classify`) so CV and job skills use the same extraction. [Proposed]

### 4.6 Database

- **PostgreSQL** for everything relational. [Decided]
- **Vector store:** pgvector or Qdrant. [Open, Data & AI decides in week 2]. Recommendation: **pgvector**, since it is one less container, shares backups with the main database, and is enough for the knowledge base size. [Proposed]
- Migrations: one migration tool owned by the Backend; Data & AI submits migrations for its tables through PRs reviewed by both teams. [Proposed]

---

## 5. Data model and table ownership

High-level ERD. The full ERD with columns is a week-1 contract (`contracts/erd.md`).

### 5.1 User domain: Backend writes, AI Service reads through views

```mermaid
erDiagram
  USERS ||--|| PROFILES : has
  USERS ||--o{ EDUCATION : has
  USERS ||--o{ EXPERIENCE : has
  USERS ||--o{ PROJECTS : has
  USERS ||--o{ USER_SKILLS : has
  USERS ||--o{ CV_UPLOADS : uploads
  USERS ||--o| USER_TARGETS : chooses
  USERS ||--o{ ASSESSMENT_ATTEMPTS : takes
  ASSESSMENT_ATTEMPTS ||--o{ ATTEMPT_ANSWERS : contains
  USERS ||--o{ GAP_REPORTS : gets
  GAP_REPORTS ||--o{ GAP_ITEMS : lists
  USERS ||--o{ ROADMAPS : follows
  ROADMAPS ||--o{ PLAN_WEEKS : spans
  PLAN_WEEKS ||--o{ PLAN_MODULES : contains
  PLAN_MODULES ||--o{ PLAN_LESSONS : contains
  PLAN_LESSONS ||--o{ DAILY_TASKS : splits_into
  USERS ||--o{ PROGRESS_EVENTS : logs
  USERS ||--o{ CHAT_SESSIONS : opens
  CHAT_SESSIONS ||--o{ CHAT_MESSAGES : contains

  USERS {
    uuid id PK
    string email
    string password_hash
    string role "user or admin"
  }
  USER_SKILLS {
    uuid user_id FK
    string skill_id FK
    string level "beginner, intermediate, advanced"
    string source "cv, assessment, manual"
  }
  USER_TARGETS {
    uuid user_id FK
    string career_id FK
    string level "internship or junior"
    string market "egypt or remote"
  }
  GAP_ITEMS {
    uuid gap_report_id FK
    string skill_id FK
    float demand_pct
    string status "missing, weak, strong"
    float priority
  }
  DAILY_TASKS {
    uuid id PK
    int day
    string type "lesson, quiz, task, project"
    int minutes
    string status
  }
```

### 5.2 Market and knowledge domain: Data & AI writes, Backend reads

```mermaid
erDiagram
  CAREERS ||--o{ CAREER_SKILLS : requires
  SKILLS ||--o{ CAREER_SKILLS : used_in
  SKILLS ||--o{ SKILL_ALIASES : known_as
  SKILLS ||--o{ QUESTIONS : tested_by
  SKILLS ||--o{ RESOURCES : taught_by
  JOBS_RAW ||--o| JOBS : cleaned_into
  JOBS ||--o{ JOB_SKILLS : mentions
  SKILLS ||--o{ JOB_SKILLS : appears_in
  SKILLS ||--o{ SKILL_DEMAND : measured_in
  KB_DOCUMENTS ||--o{ KB_CHUNKS : split_into

  SKILLS {
    string skill_id PK
    string name_en
    string name_ar
    string category
  }
  SKILL_ALIASES {
    string alias
    string lang "ar or en"
    string skill_id FK
  }
  JOBS {
    uuid id PK
    string source
    string title
    string level "intern, junior, mid, senior"
    string market
    string career_id
    date posted_at
  }
  SKILL_DEMAND {
    string career_id
    string level
    string market
    string skill_id FK
    date period_start
    int job_count
    float demand_pct
  }
  KB_CHUNKS {
    uuid id PK
    text content
    vector embedding
    string source_url
    string lang
  }
```

`AI_CALL_LOGS` (latency, tokens, cost, error, model, endpoint) is written by the AI Service.

### 5.3 Ownership rule [Decided]

| Tables | Written by | Read by |
|---|---|---|
| Users, profiles, CV uploads, targets, assessments attempts, gap reports, roadmaps and plans, progress, chat | Backend | AI Service (read-only views) |
| Skills, aliases, careers, career skills, jobs raw/clean, job skills, skill demand, knowledge base, resources, question bank | Data & AI | Backend |
| AI call logs | AI Service | Backend (dashboard) |

The question bank is generated by the LLM and **reviewed by hand before use**. [Decided]

---

## 6. Key flows

### 6.1 CV upload and skill extraction (async, < 30 s)

```mermaid
sequenceDiagram
  autonumber
  participant F as Flutter app
  participant B as Backend API
  participant S as CV storage
  participant A as AI Service - Profile Agent
  participant L as LLM API

  F->>B: POST /me/cv - multipart PDF up to 5 MB
  B->>S: Store the file privately
  B-->>F: 202 Accepted with upload_id
  B->>A: POST /v1/cv/extract with the file
  A->>A: PDF to text, remove name, email, phone
  A->>L: Extract skills, education, experience - CV text passed as data
  L-->>A: Structured JSON
  A->>A: Map skill names to skill_id through aliases
  A-->>B: Draft profile
  B->>B: Save as draft on the CV upload
  loop Every 2-3 s, up to 30 s
    F->>B: GET /me/cv/upload_id/status
    B-->>F: processing, done with draft, or failed with error code
  end
  F->>B: PUT /me/skills - list reviewed by the user
  B->>B: Save to user skills and profile
```

### 6.2 Career match and market gap

```mermaid
sequenceDiagram
  autonumber
  participant F as Flutter app
  participant B as Backend API
  participant A as AI Service - Career and Gap Agent
  participant DB as PostgreSQL read-only views

  F->>B: GET /careers/match
  B->>A: POST /v1/career/match
  A->>DB: Read user skills and career skills
  A->>A: Skill overlap + embedding similarity
  A-->>B: Score for each of the 3 careers
  B-->>F: Match scores
  F->>B: PUT /me/target - career, level, market
  F->>B: POST /me/gap
  B->>A: POST /v1/gap/analyze
  A->>DB: Read user skill levels
  A->>DB: Read skill_demand for career, level, market
  A->>A: Missing, weak, strong and priority - in code
  A->>A: LLM writes a short explanation from the computed numbers
  A-->>B: Gap report JSON, chart-ready
  B->>B: Save gap report
  B-->>F: Gap report and trends
```

### 6.3 Roadmap and study plan

```mermaid
sequenceDiagram
  autonumber
  participant F as Flutter app
  participant B as Backend API
  participant A as AI Service - Learning Agent

  F->>B: POST /me/roadmap - hours per day, days per week
  B->>A: POST /v1/roadmap/generate - prioritized gap skills
  A->>A: Pick module templates and curated resources per skill
  A-->>B: Skills with modules, lessons, estimated hours
  B->>B: Scheduler in code - split into weeks and daily tasks in minutes
  B->>B: Save roadmap and plan
  B-->>F: Roadmap JSON - shared schema
  F->>B: POST /tasks/task_id/complete
  B->>B: Progress rules - update percent, skill level, replan if behind
```

### 6.4 Chatbot

```mermaid
sequenceDiagram
  autonumber
  participant F as Flutter app
  participant B as Backend API
  participant A as AI Service - Router and Tutor
  participant DB as PostgreSQL read-only
  participant L as LLM API

  F->>B: POST /chat/sessions/session_id/messages
  B->>A: POST /v1/chat - user, recent history, text, language
  A->>A: Router picks the intent
  alt Market question
    A->>DB: SQL tool on market views
  else Learning or concept question
    A->>DB: Vector search on knowledge base chunks
  else Question about my gap or plan
    A->>DB: Read profile, gap, roadmap views
  end
  A->>L: Answer grounded on the retrieved data, Arabic or English
  L-->>A: Answer
  A-->>B: Answer, sources, quick replies, no-data flag
  B->>B: Save messages
  B-->>F: Full reply, no streaming
```

---

## 7. Core logic and formulas

| Logic | Definition | Where | Tag |
|---|---|---|---|
| **Skill demand** | `demand(s) = jobs in (career, level, market) that mention s ÷ all jobs in (career, level, market)`, over Internship + Junior jobs | Pipeline aggregation (SQL) | [Decided] |
| **Required skills** | Skills whose demand passes a threshold (start at 15%) plus core skills from the taxonomy for that career | AI Service gap calculator | [Proposed] |
| **Student skill level** | From the assessment: Beginner = 1, Intermediate = 2, Advanced = 3. A skill only claimed in the CV counts as Beginner until assessed | Backend assessment | [Proposed] |
| **Distance** | `max(0, target_level − current_level)`, where a missing skill has current level 0. Target level comes from the taxonomy per career and level | AI Service | [Proposed] |
| **Gap status** | Missing: current = 0. Weak: 0 < current < target. Strong: current ≥ target | AI Service | [Decided] |
| **Priority** | `priority = demand × distance` | AI Service | [Decided] |
| **Career match** | `match = w1 × skill_overlap + w2 × embedding_similarity`; start with w1 = 0.6, w2 = 0.4 | AI Service | Method [Decided], weights [Proposed] |
| **Number of weeks** | `weeks = ceil(total skill hours ÷ (hours per day × days per week))` | Backend scheduler, plain code | [Decided] |
| **Plan structure** | Weeks → Modules → Lessons → Daily Tasks (minutes) | Shared JSON schema | [Decided] |
| **Progress rules** | Quiz under 60% → suggest reviewing that topic. Behind schedule → spread remaining tasks over the remaining weeks. Skill level goes up after passing its module quizzes | Backend progress | Rules [Decided], thresholds [Proposed] |

Example plan JSON (illustrative only; the real schema is `contracts/schemas/roadmap.schema.json`, due week 2):

```json
{
  "roadmap_id": "rm_123",
  "career_id": "data_analyst",
  "level": "junior",
  "market": "egypt",
  "hours_per_day": 2,
  "days_per_week": 5,
  "total_weeks": 6,
  "weeks": [
    {
      "week": 1,
      "modules": [
        {
          "module_id": "mod_sql_basics",
          "skill_id": "sql",
          "title": "SQL Fundamentals",
          "lessons": [
            {
              "lesson_id": "les_01",
              "title": "SELECT, WHERE, ORDER BY",
              "resource": { "type": "video", "url": "https://example.com", "duration_min": 45 },
              "tasks": [
                { "task_id": "t_01", "day": 1, "type": "lesson", "minutes": 45, "status": "todo" },
                { "task_id": "t_02", "day": 1, "type": "quiz", "minutes": 15, "status": "todo" }
              ]
            }
          ]
        }
      ]
    }
  ]
}
```

---

## 8. API surface

Indicative only. The real specs are OpenAPI files in `contracts/` (due week 1).

### 8.1 Backend public API (Flutter and dashboard)

| Area | Endpoints |
|---|---|
| Auth | `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout` |
| Profile | `GET/PUT /me/profile`, CRUD `/me/education`, `/me/experience`, `/me/projects`, `/me/interests`, `GET/PUT /me/skills` |
| CV | `POST /me/cv` (multipart, returns 202 + `upload_id`), `GET /me/cv/{upload_id}/status` |
| Careers | `GET /careers`, `GET /careers/match`, `PUT /me/target` |
| Assessment | `POST /assessments` (start for a skill), `POST /assessments/{id}/answers`, `GET /assessments/{id}/result` |
| Gap and market | `POST /me/gap`, `GET /me/gap`, `GET /market/trends?career=&level=&market=` |
| Roadmap | `POST /me/roadmap`, `GET /me/roadmap`, `GET /me/plan/week/{n}`, `POST /tasks/{id}/complete`, `POST /quizzes/{id}/submit` |
| Progress | `GET /me/progress` |
| Chat | `POST /chat/sessions`, `GET /chat/sessions/{id}`, `POST /chat/sessions/{id}/messages` |
| Admin | `GET /admin/analytics/users`, `/learning`, `/skill-demand`, `/market-trends`, `/system` |
| Optional | `GET /market/jobs` (jobs browse with match score and missing skills) |
| Account | `DELETE /me` (delete account and data) |

Conventions [Proposed]: JSON, `snake_case`, cursor pagination (`?cursor=&limit=`), ISO-8601 UTC dates, `Authorization: Bearer <access_token>`, every response carries a `request_id`.

### 8.2 AI Service internal API (Backend and pipeline only)

| Endpoint | Used by | Purpose |
|---|---|---|
| `POST /v1/cv/extract` | Backend | CV → draft profile (Profile Agent) |
| `POST /v1/skills/extract` | Pipeline, Profile Agent | Text → `skill_id` list |
| `POST /v1/level/classify` | Pipeline | Job title + description → level, confidence, `model_version` |
| `POST /v1/career/match` | Backend | Match scores for the 3 careers |
| `POST /v1/gap/analyze` | Backend | Gap report |
| `POST /v1/roadmap/generate` | Backend | Skills, modules, lessons, hours (Learning Agent) |
| `POST /v1/assessment/questions/generate` | Admin, offline | Draft questions for manual review |
| `POST /v1/chat` | Backend | Chatbot reply with sources |
| `GET /health`, `GET /v1/models` | Ops, dashboard | Health and model versions |

Each endpoint's contract states its input, output, timeout and retry policy (contract due week 1). [Decided]

---

## 9. Cross-cutting concerns

### 9.1 Authentication and authorization

- JWT access token (short-lived, e.g. 15 min) + refresh token (e.g. 7–30 days), refresh rotation, logout revokes the refresh token. Exact values go in the week-1 auth contract. [Proposed]
- Passwords hashed with bcrypt or argon2. [Decided]
- Two roles: **User** and **Admin**. The dashboard is admin only. [Decided]
- Backend → AI Service uses an internal service key and is not exposed publicly. [Proposed]

### 9.2 Privacy and security

- HTTPS on every connection. [Decided]
- CV: PDF only, max 5 MB, stored privately, never shared with another user. [Decided]
- PII (name, email, phone) is removed before any external LLM call. [Decided]
- The user can delete their account and data. [Decided]
- Secrets and keys live in environment variables, never in code or the repo. Commit `.env.example` only. [Decided]
- The app states that recommendations are based on market data and are not a job guarantee; the user consents to CV use. [Decided]

### 9.3 Reliability

- LLM failure: 2 retries, then a clear message to the user; the rest of the app keeps working. [Decided]
- Scrapers: independent adapters, one failure does not stop the others. [Decided]
- Uptime of at least 95% during the demo and testing. [Decided]

### 9.4 Observability and cost

- One log format across services; basic metrics (requests, latency, errors) on the dashboard. [Decided]
- One log format for every AI call: endpoint, model, latency, tokens, cost, error. [Decided]
- Fixed monthly LLM budget, caching of repeated results, a smaller model for simple tasks. [Decided]

### 9.5 Errors and languages

- One error shape across the Backend [Proposed]:

  ```json
  { "error": { "code": "CV_TOO_LARGE", "message": "CV must be a PDF up to 5 MB.", "details": {}, "request_id": "req_abc" } }
  ```

- The Backend returns a stable `code`; Flutter maps codes to localized text, including empty states. Who translates is a week-3 contract item. [Proposed]
- UI in English first; chatbot answers in the user's language (Arabic or English). [Decided]

---

## 10. Deployment

Docker Compose for local development and for the demo on a single server. [Decided]

| Service | Image / build | Notes |
|---|---|---|
| `backend` | `services/backend` | Public through the reverse proxy |
| `ai-service` | `services/ai-service` | Internal network only |
| `pipeline` | `services/data-pipeline` | Runs the daily cron |
| `postgres` | `pgvector/pgvector` | Volume for data; pgvector if chosen |
| `dashboard` | `apps/dashboard` | Admin web app |
| `mock-server` | Generated from OpenAPI | For Flutter during development |
| `proxy` | Caddy or Nginx | HTTPS termination [Proposed] |
| `qdrant` | Only if Qdrant is chosen over pgvector | [Open] |

The shared `docker-compose.yml`, the environment variables, where cron runs and where the vector store lives are a week-2 contract. [Decided]

---

## 11. Repository layout

Proposed monorepo, so contracts and code change together in one PR. [Proposed]

```
techpath-ai/
├── README.md
├── ARCHITECTURE.md          ← this file
├── docs/
│   ├── TechPath_AI_MVP_v2.pdf   ← scope document
│   └── adr/                 ← one short file per architecture decision
├── contracts/               ← cross-team agreements (see contracts/README.md)
│   ├── openapi/
│   ├── schemas/
│   └── taxonomy/
├── apps/
│   ├── mobile/              ← Flutter
│   └── dashboard/           ← admin web dashboard
├── services/
│   ├── backend/
│   ├── ai-service/          ← FastAPI + LangGraph
│   └── data-pipeline/       ← scrapers, cleaning, aggregation, cron
├── ml/
│   ├── level-classifier/    ← training notebooks, data splits, evaluation
│   └── eval/                ← skill-extraction labels, chatbot golden set
└── infra/
    ├── docker-compose.yml
    └── .env.example
```

Folders under `apps/`, `services/`, `ml/` and `infra/` are created by each team when they start.

### Git workflow [Decided]

- One branch per feature: `feature/<area>-<short-name>` (for example `feature/backend-auth`).
- Every change goes through a Pull Request reviewed by another member.
- `main` is protected: no direct pushes.
- Any change to `contracts/` needs approval from **both** teams involved.

---

## 12. Teams, ownership and contracts

### 12.1 Teams (7 members)

| Team | Size | Owns |
|---|---|---|
| **Data & AI** | 3 (1 Data Analysis / Data Science + 2 AI/ML) | Data member: scraping, cleaning, taxonomy, analytics behind the dashboard. AI/ML: agents, RAG, chatbot, skill extraction, level classifier, evaluation. Heaviest load in the first weeks, because everything depends on the data |
| **Backend** | 2 | Dev 1: core APIs, auth, DB. Dev 2: AI integration, cron, logging, job tables, study plan scheduler. One member with web experience builds the dashboard |
| **Flutter** | 2 | Dev 1: onboarding, profile, assessment. Dev 2: roadmap, study plan, market gap, chat |

Also needed [Decided]: one clear owner per role and one **Integration Owner** who checks that the parts work together.

### 12.2 Contracts

Each contract is written in [`contracts/`](contracts/), reviewed by both teams, and any later change needs both teams' approval. Due week = the week the contract must be closed.

**Backend ↔ Flutter**

| # | Interface | Agreement | Deliverable | Due |
|---|---|---|---|---|
| 1 | API contracts | Endpoints, request/response shapes, errors, pagination | OpenAPI spec + mock server | W1 |
| 2 | Auth and session | Token lifetime, refresh, logout, session expiry | Written auth flow | W1 |
| 3 | CV upload | Multipart upload + processing status (up to 30 s) | Status shape, result, error messages | W2 |
| 4 | Roadmap and study plan schema | Weeks → Modules → Lessons → Daily Tasks (minutes), how progress is recorded | Shared JSON schema | W2 |
| 5 | Chatbot in the app | Full reply, no streaming; how sources and quick replies look | Message and sources shape | W3 |
| 6 | Errors and languages | Error codes, who translates (Backend or Flutter), empty states | Error code table | W3 |

**Backend ↔ Data & AI**

| # | Interface | Agreement | Deliverable | Due |
|---|---|---|---|---|
| 1 | AI Service shape | Separate service (FastAPI); input/output, timeout, retry per endpoint | Doc per AI endpoint (CV, chat, roadmap, level) | W1 |
| 2 | Table and DB ownership | Who writes which table; how migrations work | Unified ERD + ownership rule | W1 |
| 3 | Skill taxonomy | One source of truth; everyone uses `skill_id` | Shared taxonomy file + aliases | W2 |
| 4 | Study plan scheduling | Learning Agent gives skills + hours; Backend splits into weeks | Scheduler input/output shape | W2 |
| 5 | Chatbot and user data | How the chatbot reads profile, gap, roadmap (API or read-only DB); SQL tool permissions | List of allowed views/endpoints | W3 |
| 6 | Model serving | Level classifier and matching as APIs, version number, latency budget | Model API doc + versioning | W4 |
| 7 | Pipeline run and deployment | Where cron runs, Docker, env vars, secrets, vector DB location | Shared Docker Compose | W2 |
| 8 | Logging and AI metrics | Log shape per AI call (latency, cost, errors) for the dashboard | Unified log format | W4 |

**Data & AI ↔ Flutter (through the Backend)**

| # | Interface | Agreement | Deliverable | Due |
|---|---|---|---|---|
| 1 | Assessment questions | Question types, difficulty, correct answer, explanation, how they are shown and scored | Unified question shape | W2 |
| 2 | Market gap result | What Flutter charts: skill, demand %, student level, priority | Chart-ready JSON | W3 |
| 3 | Chatbot reply | Markdown or not, how sources show, what happens with no data | Unified message shape | W3 |
| 4 | Roadmap content | Lesson and resource shape (link, duration, type) | Unified resource shape | W2 |

---

## 13. Timeline

| Weeks | Goal | Deliverables |
|---|---|---|
| 1–2 | Foundation | Skill taxonomy, unified job schema, ERD, API contracts, roadmap schema, auth, screen designs, mock APIs |
| 3–6 | Core slice | Profile and CV, career match, assessment, market gap, roadmap and hours plan |
| 7–9 | Market data and chatbot | Scraping and data accumulation, level classifier, skill demand and trends, progress tracking, RAG chatbot and router |
| 10–11 | Dashboard and integration | Web dashboard, connecting all parts, bug fixing |
| 12 | Testing and evaluation | End-to-end test, model evaluation, demo, **empty buffer** |

Milestone review every 4 weeks on the mini demo, plus supervisor reviews on their schedule. Two-week sprints on one board (GitHub Projects or Trello), each task with a clear Definition of Done. [Decided]

---

## 14. Non-functional targets

Targets for the MVP; adjust them after the first real measurement. Each one must be testable.

| Category | Requirement | Target |
|---|---|---|
| Performance | Regular APIs (profile, roadmap, progress) | p95 < 500 ms |
| Performance | Chatbot first reply | < 5 s |
| Performance | CV upload and analysis | < 30 s |
| Performance | Dashboard pages | < 3 s |
| Scalability | Concurrent users in the demo | 100, stateless backend |
| Reliability | Availability during demo and testing | ≥ 95% |
| AI quality | Skill extraction | F1 ≥ 0.75 on ~100 labelled samples |
| AI quality | Job level classifier | Macro-F1 ≥ 0.70 on a separate test set |
| AI quality | Chatbot | ≥ 80% correct and sourced answers on a 30-question golden set; no guessing without data |
| AI quality | Market numbers | Every number from SQL with date and source |
| Data quality | Market jobs | Required fields, no duplicates, raw kept, refreshed at least every 7 days |
| Compatibility | Platforms | Flutter on Android (iOS if available); dashboard on Chrome |
| Maintainability | Code quality | PR + review for every change; OpenAPI/Swagger docs; unit tests for gap logic, plan generator and API basics |

---

## 15. Risks

| Risk | Mitigation |
|---|---|
| **Data is the bottleneck** | Lock the job schema and taxonomy in the first 2 weeks |
| Gulf sources | Gulf moved to V2; confirm a source that allows collection before starting |
| Job level is often not stated in postings | Evaluate the level classifier and rules carefully |
| Trends need history | Start collecting now, use older datasets, state the trend's limits in the demo |
| Exams slow the team down | Week 12 is an empty buffer |
| Integration | API contracts fixed in week 1; Flutter works on mock data |
| LLM cost and limits | API budget set at the start, caching of repeated results |

---

## 16. Out of scope (V2 / backlog)

Career Simulator, AI Project Generator, AI Interview Simulator, the full Gulf market, Knowledge Graph, Skill Clustering, Skill Demand Forecasting (ARIMA / Prophet / XGBoost), XGBoost job matching, Learning Drop-off Predictor, NER training for skill extraction, scraping LinkedIn / Indeed / Upwork / Khamsat / Mostaql, MinIO / S3 / Airflow, full ESCO / O\*NET, more careers (Frontend, Mobile, Cybersecurity, DevOps, …), adaptive assessment and coding challenges, original learning content, application tracking and notifications, chatbot-driven onboarding, advanced AI system monitoring.

See the PDF for the reason and post-MVP priority of each item.

---

## 17. Decision log and open questions

### Decided

| Decision | Result |
|---|---|
| Market in the MVP | Egypt + Remote only; Gulf in V2 |
| Model trained from scratch | Job Level Classifier (Intern / Junior / Mid / Senior) |
| Careers | 3: Backend, Data Analyst, ML Engineer |
| Study plan inputs | Hours per day + days per week |
| AI Service shape | Separate service from the Backend |
| Who owns the study plan scheduler | Backend team |
| Chatbot | Full reply, no streaming, in the MVP |
| Web dashboard | Built by one Backend member with web experience |
| Scraping and data pipeline | Data Analysis / Data Science member of the Data & AI team |
| Dashboard technology | Chosen by the Backend member who builds it |

### Open

| Question | Owner | By |
|---|---|---|
| Backend framework | Backend team | Week 1 (needed for the OpenAPI spec) |
| Dashboard framework | Dashboard owner | Week 2 |
| pgvector or Qdrant | Data & AI | Week 2 |
| Final split between the two AI/ML members (agents vs ML) | Data & AI | Later; does not block starting work |
| LLM and embeddings provider, monthly budget, who pays | Whole team | Week 1 |
| Every **[Proposed]** item in this file | Whole team | Next weekly meeting |

When a decision is made, update this table and, for anything structural, add a short ADR in `docs/adr/`.
