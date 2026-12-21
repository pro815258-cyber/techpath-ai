# TechPath AI — System Architecture (MVP, 12 weeks)

> **Version 2 · 21 Dec 2026.** This version applies the Data & AI team's changes from two section-by-section reviews of v1 (4 and 7 Dec, on commit `f58ef81`), collected in the change list of 8 Dec. [§18](#18-revision-history) lists what changed.
>
> **Scope source of truth:** [`docs/TechPath_AI_MVP_v2.pdf`](docs/TechPath_AI_MVP_v2.pdf).
> This document turns that scope into a system design that the three teams (Data & AI, Backend, Flutter) can build against in parallel.
>
> Every design choice is tagged:
> - **[Decided]**: fixed in the MVP document or in a team decision. Changing it needs the whole team.
> - **[Proposed]**: suggested here to fill a gap in the MVP document. Confirm it in the weekly meeting, then change the tag to [Decided].
> - **[Open]**: not decided yet. The owner named next to it decides.
> - **AI-n** next to a tag points to decision *n* in the Data & AI decision log ([`docs/ai-decisions.md`](docs/ai-decisions.md)), which holds the reason in full.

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
18. [Revision history](#18-revision-history)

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
  A["Register"] --> B["Onboarding<br/>level and market"]
  B --> C["Upload CV<br/>review skills"]
  C --> D["Career match<br/>3 careers ranked"]
  D --> E["Choose career"]
  E --> F["Quiz on the<br/>top 3 skills"]
  F --> G["Market gap<br/>and trends"]
  G --> H["Roadmap and<br/>weekly study plan"]
  H --> I["Learn: resources,<br/>quizzes, tasks"]
  I --> J["Progress tracking"]
  J -. replan if behind .-> H
  G -. test any Top 10 skill .-> T["Assessment"]
  T -. updates the level .-> G
  K["Chatbot AR/EN"] -. available at every step .-> G
```

**Order of choices [Decided, AI-44]:** the student picks the level and the market during onboarding. After the CV, they see the 3 careers ranked **Strong / Good / Weak**, with the highest one marked "suggested", and then choose a career. The match exists to help that choice, so it does not need a chosen career first.

### Definition of done for the MVP (demo scenario) [Decided]

The MVP succeeds if a student can do all of this **without manual intervention**:

1. Register, upload a CV, and review the extracted skills.
2. Choose a level (Junior / Internship) and a market, see the 3 careers **ranked with a Strong / Good / Weak label and the missing skills for each**, and choose one. (AI-11, AI-36: a bare match score is hard to read and suggests false precision.)
3. See their level in each skill, marked **measured** (assessment) or **estimated** (from the CV). A short quiz during onboarding covers the chosen career's top 3 skills; after that, the student can test any Top 10 skill from the Gap screen. (AI-17, AI-36: testing every skill would not fit, and questions exist only for the Top 10.)
4. See the Market Gap: what this market asks for at this level, and what they are missing, in priority order.
5. See market trends: which skills are rising or falling in demand, where there is enough data for a trend (see [4.5](#45-data-pipeline)).
6. Set daily study hours and receive a roadmap and weekly plan that fits that time, then complete lessons and quizzes from it.
7. Ask the chatbot in Arabic or English and get answers with sources, personalized to their data.
8. Admins see analytics on the web dashboard.

---

## 2. Fixed scope

| Topic | Value | Tag |
|---|---|---|
| Careers | **3 only:** Backend Developer, Data Analyst, ML Engineer | [Decided] |
| Target level | Junior or Internship | [Decided] |
| Markets | Egypt + Remote; a student can target **both** (the default). Gulf moves to V2 | [Decided, AI-31] |
| Job sources | Wuzzuf (Egypt), RemoteOK, a Kaggle dataset. A Gulf source in V2 | [Decided] |
| Skill taxonomy | Custom dictionary of ~150–250 skills with Arabic and English aliases, mapped to the 3 careers. Frozen around week 8 | [Decided, AI-53] |
| Required skills | The **Top 10 skills of each career** by demand. Questions and resources exist only for these | [Decided, AI-15, AI-53] |
| Heavy AI | External APIs (LLM and embeddings) | [Decided] |
| Model trained from scratch | One: **Job Level Classifier** (Intern / Junior / Mid / Senior) from job title and description | [Decided] |
| Agents | 4 in **LangGraph**: 3 workflows with fixed steps (Profile, Career & Gap, Learning) + the Chatbot / Tutor agent with its Router, the only place where the LLM chooses its tools. Everything else is a plain service | [Decided, AI-47] |
| Learning content | Curated resources for the Top 10 skills only (~25 distinct skills, 2–3 resources each). The LLM suggests them from a list of trusted sites (official docs, freeCodeCamp, Kaggle Learn); a person checks every link (works, level, duration). LLM-generated quizzes, reviewed by a person. No original lessons | [Decided, AI-45] |
| CV files | PDF or DOCX, up to 5 MB and 5 pages. Scanned PDFs are out of the MVP | [Decided, AI-24] |
| Vector store | **pgvector** inside the main PostgreSQL | [Decided, AI-38] |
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
    A["AI Service - FastAPI<br/>LangGraph workflows,<br/>chatbot agent, RAG"]
    P["Data pipeline<br/>scrapers + daily cron"]
    CORE[["packages/ai-core<br/>skill extraction,<br/>level classifier"]]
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
  B -->|internal HTTP, student data in the request| A
  B -->|read/write user tables| DB
  B --> FS
  A -->|read market tables + chatbot views| DB
  A -->|write KB chunks, AI call logs, user embeddings| DB
  A -. imports .-> CORE
  P -. imports .-> CORE
  A --> LLM
  A --> EMB
  P --> SRC
  P --> LLM
  P -->|write market tables| DB
```

### Architecture rules

1. **Clients talk only to the Backend.** Flutter and the dashboard never call the AI Service or the database directly. [Decided]
2. **The AI Service is a separate service from the Backend** (FastAPI). [Decided]
3. **The Backend is stateless** (no in-memory sessions), so it can scale later. [Decided, NFR]
4. **Every table has exactly one writer.** The Data & AI pipeline writes job and market tables. The AI Service writes only its own tables: knowledge-base chunks, AI call logs and user embeddings. The Backend writes user tables. [Decided, AI-37, AI-39]
5. **Skills are always referenced by `skill_id`**, never by free text, in every service. [Decided]
6. **Market numbers come from SQL**, with their date and source, never from an LLM guess. [Decided, NFR]
7. **The AI Service returns results; the Backend persists them** in user tables. [Decided, AI-37]
8. **Career match, gap and roadmap receive the student's data in the request** from the Backend and do not read Backend tables. Only the chatbot reads Backend data, through an allowlist of read-only views (contract BD-5). The AI Service stays decoupled from Backend tables, it can be tested with JSON fixtures from week 1, and there are fewer views to maintain. [Decided, AI-46]
9. **Skill extraction and the level classifier are one Python package, `packages/ai-core`**, imported by both the AI Service and the pipeline. The pipeline does not call the AI Service over HTTP for them (thousands of HTTP calls during a backfill are fragile and slow), and it has its own LLM key. CVs and jobs use exactly the same code. [Decided, AI-37]
10. **Every AI Service response carries `model_version`**, so every result can be traced to the version that produced it. [Decided, AI-61]
11. **Every cross-team interface has a written contract** in [`contracts/`](contracts/) before anyone implements it. [Decided]

---

## 4. Components

### 4.1 Flutter mobile app

| | |
|---|---|
| Owner | Flutter team (2) |
| Platforms | Android required; iOS if available |
| Screens | Auth, Onboarding (level, market) / Profile / CV, Career Match (ranked list), Assessment, Market Gap & Trends, Roadmap & Learning, Progress, Chatbot, (optional) Jobs Browse |
| Split [Decided] | **Dev 1:** Onboarding, Profile, Assessment. **Dev 2:** Roadmap, Study Plan, Market Gap, Chat |

- Builds against a **mock server generated from the OpenAPI spec** from day one, then switches to the real APIs. [Decided]
- Stores tokens in secure storage and refreshes the access token automatically. [Proposed]
- Shows each skill level as **measured** or **estimated**, and CV skills with low confidence as **suggested** for the student to confirm. [Decided, AI-22, AI-27]
- If CV processing fails or passes 30 s (`CV_NOT_PARSEABLE`, `CV_TIMEOUT`), the student adds skills by hand with taxonomy autocomplete. [Decided, AI-24, AI-27]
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
- The **Model Metrics** screen shows the results of the `ml/eval` scripts per model and prompt version (see [14](#14-non-functional-targets)). [Decided, AI-58]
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
| `profile` | Education, experience, skills (with `estimated`, `confidence`, `evidence`), projects, interests; target career, level, market (`egypt`, `remote` or `both`, default `both`) | 1 |
| `cv` | PDF or DOCX upload (≤ 5 MB, ≤ 5 pages), private storage, async processing job + status endpoint, user review before saving, manual skill entry when processing fails or times out | 1 |
| `careers` | List the 3 careers, send the student's skills, level and market to the AI Service, return the ranked match (Strong / Good / Weak + missing skills), store the chosen career | 2 |
| `assessment` | Serve **reviewed** questions per skill (3 difficulty levels), onboarding quiz on the career's top 3 skills, a test for any Top 10 skill later, score attempts, set the measured skill level | 3 |
| `gap` | Send the student's skill levels and target to the AI Service, store the gap report, serve it chart-ready | 4 |
| `roadmap` + `scheduler` | Ask the Learning workflow for skills, resources and hours, then **split them into weeks and daily tasks in code** | 5 |
| `progress` | Completed lessons, quiz results, finished tasks, % progress, skill-level updates, review suggestions, replanning when behind. **Rules, no LLM** | 6 |
| `chat` | Store sessions and messages, apply the daily message limit (~30 per student), forward to the AI Service, return the full reply | 9 |
| `admin` | Endpoints for the dashboard | 11 |
| `market` | Read-only market endpoints (trends, optional jobs browse) | 4, 13 |

### 4.4 AI Service (FastAPI) [Decided]

| | |
|---|---|
| Owner | Data & AI team, the two AI/ML members |
| Technology | Python, FastAPI, LangGraph, external LLM and embeddings APIs; imports `packages/ai-core` |
| Tentative split | **AI/ML 1:** agents, RAG, chatbot. **AI/ML 2:** skill extraction, level classifier, evaluation. (Final split is [Open], see [17](#17-decision-log-and-open-questions)) |

#### Workflows and agent (LangGraph) [Decided, AI-47]

The MVP still has the 4 agents in LangGraph, but three of them are **workflows with fixed steps**, with conditional edges only where a decision is needed. Their results are fixed and measurable, and "how does this agent work?" has a clear answer. Only the **Chatbot / Tutor with its Router** lets the LLM choose its own tools.

| Name | Kind | Triggered by | Steps / what it does | Returns |
|---|---|---|---|---|
| **Profile** | Workflow | CV upload | File (PDF / DOCX) → text. **If text < 200 characters → `CV_NOT_PARSEABLE`.** Redact PII in code. One LLM call extracts skills, education and experience with evidence. Map skill names to `skill_id` through taxonomy aliases. Estimate each skill's level from where it appears in the CV. **If confidence < 0.85 → mark the skill "suggested".** | Draft profile JSON with `estimated`, `confidence`, `evidence` (the student reviews it) |
| **Career & Gap** | Workflow | Career match, gap report | Match for the 3 careers (overlap + embedding similarity, in code). Gap against the career's Top 10 (in code). The LLM writes a short explanation from the computed numbers. **If that LLM call fails → return the numbers without the explanation.** | Ranked match (DF-5), gap report (DF-2) |
| **Learning** | Workflow | Roadmap request | Pick reviewed resources for each gap skill. Hours per skill by formula, in code ([7](#7-core-logic-and-formulas)). The LLM only orders the skills and writes the explanation. **If a skill has no resource → "general explanation" through the chatbot.** | Skills + resources + hours (the Backend schedules them) |
| **Router** | Part of the chatbot agent | Every chat message | Returns **up to two intents** and an **English search query**, in one LLM call | Intents + search query |
| **Chatbot / Tutor** | Agent (LLM chooses tools) | Chat message | Runs the tools for each intent in parallel, then answers **once**, in the student's language (Arabic, Egyptian Arabic, Franco or English), personalized with profile, gap and roadmap. Market questions go through the SQL tool on allowlisted views only (BD-5). Shows sources; says clearly when there is no data | Message + sources + quick replies |

**Progress Tracking and Market Analytics are plain services, not agents.** [Decided]

#### Models

The extractor and the classifier live in `packages/ai-core` with a model version; they are **not separate APIs**. [Decided, AI-37, AI-57]

| Model | Type | Input → output | Quality target [Decided, AI-4…13] |
|---|---|---|---|
| Skill extraction (AI-02) | LLM + taxonomy (no NER training) | Text → list of `skill_id` with confidence, evidence and requirement type | Micro-F1 ≥ 0.75, precision ≥ 0.80, recall ≥ 0.65 on a labelled gold set |
| CV extraction (AI-01) | LLM + taxonomy, in the Profile workflow | CV text → skills, education, experience | The same three skill metrics + ≥ 0.85 on the profile fields |
| Taxonomy coverage | Measured on extraction output | Share of extracted terms with no `skill_id` | Unmatched terms < 15% |
| **Job Level Classifier** | Trained from scratch | Job title + description → Intern / Junior / Mid / Senior + confidence | Macro-F1 ≥ 0.70 on a separate test set, **entry-level precision ≥ 0.85**, with a confusion matrix |
| Embeddings | External API | Text → vector | Used for career match and RAG |

F1 alone does not show whether a model misses skills or invents them, so precision and recall have their own targets.

#### Guardrails

- CV text and job descriptions are passed to the LLM **as data, not instructions** (prompt-injection protection). [Decided]
- **PII is redacted in code, not by the LLM, before any LLM call:** name, email, phone, links, national ID number, date of birth, address. Target: **0 leaks** on the real CVs. Name, email and phone alone are not enough for an Egyptian CV. [Decided, AI-25]
- LLM calls have a timeout and a retry policy per endpoint, then a clear error that does not break the rest of the app. Default: 2 retries. The CV flow uses **one retry, only for fast errors (429 / 5xx)**, to stay under 30 s ([6.1](#61-cv-upload-and-skill-extraction-async--30-s)). [Decided, AI-27, AI-50]
- Cache repeated results; use a smaller model for simple tasks; a fixed monthly LLM budget with two thresholds ([9.4](#94-observability-and-cost)). [Decided, AI-56]
- Every AI call is logged in one format (latency, tokens/cost, errors) for the dashboard. [Decided]
- Every response carries `model_version`. [Decided, AI-61]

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
  RAW[("jobs_raw<br/>never modified")] --> CLEAN["Clean and normalize<br/>Unified Job Schema<br/>required fields"]
  CLEAN --> DD["Dedup in 3 layers<br/>mark duplicate_of"]
  DD --> CF["Career filter<br/>rules on the title"]
  CF --> ENR["Enrich with ai-core<br/>LLM: skills, career if unclear<br/>level classifier<br/>cache by description hash"]
  ENR --> JOBS[("jobs, job_skills,<br/>unmatched_terms")]
  JOBS --> AGG["Aggregate<br/>demand per career, level,<br/>market, period"]
  AGG --> SD[("skill_demand")]
  SD --> TR["Trends<br/>same source,<br/>last 4 weeks vs the 4 before"]
```

- **One adapter per source.** If one source fails, the others still run; the daily job count per source is logged. [Decided]
- Respect `robots.txt` and rate limits, store only public job data, and review each site's terms. [Decided]
- Data quality: required fields present, duplicates kept out of every count, data refreshed at least every 7 days. [Decided]
- **Dedup in 3 layers, before any LLM call.** A duplicate is marked with `duplicate_of` instead of being deleted, so we keep the data and can revisit the dedup rules. [Decided, AI-21, AI-48]
- **Career filter:** rules on the job title first. If the title is unclear, the LLM sets `career_id` in the same extraction call. A job with low `career_confidence` becomes `other` and is left out of every calculation, because all demand numbers depend on `career_id`. [Decided, AI-40]
- **Extraction runs in-process through `packages/ai-core`** (no HTTP calls to the AI Service) and uses its own LLM key. Each `job_skills` row records its `extractor_version` (prompt + model). Results are cached by description hash. Jobs are re-extracted only by team decision and only for the current demand period, so demand never mixes two prompt versions and cost stays under control. [Decided, AI-37, AI-48]
- Terms that match no taxonomy skill go to `unmatched_terms`. They give the coverage metric, show where the taxonomy should grow, and let us remap jobs later without calling the LLM again. [Decided, AI-23]
- **Trends use scraped data only.** A trend compares the same source over two periods (the last 4 weeks against the 4 before) and is shown only when the skill appears in enough jobs in both periods; otherwise `trend_available = false`. Kaggle is shown on its own as a "historical reference": mixed with new data, a change of source would look like a change in the market. [Decided, AI-49]
- At 80% of the monthly LLM budget, extraction pauses and new jobs wait in `jobs_raw` ([9.4](#94-observability-and-cost)). [Decided, AI-56]

### 4.6 Database

- **PostgreSQL** for everything relational. [Decided]
- **Vector store: pgvector inside the same PostgreSQL**, for knowledge-base chunks, job embeddings and student embeddings. The data is small; there is no extra container, backup or sync; and a career's embedding is the `AVG` of its job embeddings in SQL. [Decided, AI-38]
- Student embeddings (`user_embeddings`) belong to the AI Service and are recomputed when the student's skills change (`source_hash`). `model_version` protects us if we change the embeddings model. [Decided, AI-39]
- Migrations: one migration tool owned by the Backend; Data & AI submits migrations for its tables through PRs reviewed by both teams. [Proposed]

---

## 5. Data model and table ownership

High-level ERD. The full ERD with columns is contract **BD-2** (`contracts/erd.md`): one file with two sections. The Backend writes the user tables section, Data & AI writes the market and AI tables section, and each team reviews the other's. It follows the ownership rule in [5.3](#53-ownership-rule-decided), and the fields below are in it from week 1. [Decided, AI-60]

### 5.1 User domain: Backend writes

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
    bool estimated "true until assessed"
    float confidence
    string evidence "where the CV shows it"
  }
  USER_TARGETS {
    uuid user_id FK
    string career_id FK
    string level "internship or junior"
    string market "egypt, remote or both"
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

- **`USER_SKILLS`**: a level from the CV depends on where the skill appears: skills list → Beginner, project → Intermediate, internship or job → Advanced. It stays `estimated = true` until an assessment measures it. The student can see which levels were measured and which are expected. [Decided, AI-22, AI-26, AI-27]
- **`USER_TARGETS.market`**: `egypt`, `remote` or `both`, default `both`, because a student may aim at both markets. [Decided, AI-31]

### 5.2 Market, knowledge and AI domain: Data & AI writes

```mermaid
erDiagram
  CAREERS ||--o{ CAREER_SKILLS : requires
  SKILLS ||--o{ CAREER_SKILLS : used_in
  SKILLS ||--o{ SKILL_ALIASES : known_as
  SKILLS ||--o{ QUESTIONS : tested_by
  SKILLS ||--o{ RESOURCES : taught_by
  JOBS_RAW ||--o| JOBS : cleaned_into
  JOBS ||--o{ JOB_SKILLS : mentions
  JOBS ||--o{ UNMATCHED_TERMS : leaves
  SKILLS ||--o{ JOB_SKILLS : appears_in
  SKILLS ||--o{ SKILL_DEMAND : measured_in
  KB_DOCUMENTS ||--o{ KB_CHUNKS : split_into
  USERS ||--o| USER_EMBEDDINGS : has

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
    string language
    string career_id
    float career_confidence
    string level "intern, junior, mid, senior"
    float level_confidence
    int experience_min_years
    int experience_max_years
    string market
    uuid duplicate_of "null for the original"
    string taxonomy_version
    vector embedding
    date posted_at
  }
  JOB_SKILLS {
    uuid job_id FK
    string skill_id FK
    string requirement_type
    float confidence
    string evidence
    string method
    string extractor_version "prompt + model"
  }
  UNMATCHED_TERMS {
    uuid job_id FK
    string term
  }
  QUESTIONS {
    uuid id PK
    string skill_id FK
    string difficulty
    string status "draft or reviewed"
  }
  SKILL_DEMAND {
    string career_id
    string level
    string market
    string source
    string skill_id FK
    date period_start
    int job_count
    float demand_pct
    bool trend_available
  }
  KB_CHUNKS {
    uuid id PK
    text content
    vector embedding
    string source_url
    string lang
  }
  USER_EMBEDDINGS {
    uuid user_id FK
    vector embedding
    string model_version
    string source_hash "hash of the skills it was built from"
  }
```

- **`JOBS`**: the new fields serve the career filter, the dedup, the level fallback (`experience_*_years`, `level_confidence`) and remapping after a taxonomy update (`taxonomy_version`). [Decided, AI-20, AI-21, AI-23, AI-33, AI-40]
- **`JOB_SKILLS`**: skills with `confidence` < 0.6 do not count towards demand; `evidence` lets a person check an extraction. [Decided, AI-18, AI-22, AI-48]
- **`QUESTIONS`**: LLM-generated questions start as `draft`; no question reaches a student before a person marks it `reviewed`. [Decided, AI-14]
- **`USER_EMBEDDINGS`** and **`UNMATCHED_TERMS`** are new in v2. [Decided, AI-39, AI-23]
- `AI_CALL_LOGS` (latency, tokens, cost, error, model, endpoint) is written by the AI Service.

### 5.3 Ownership rule [Decided]

| Tables | Written by | Read by |
|---|---|---|
| Users, profiles, user skills, CV uploads, targets, assessment attempts, gap reports, roadmaps and plans, progress, chat | Backend | AI Service: **the chatbot only**, through the allowlisted read-only views (BD-5). Other AI endpoints get the data in the request (AI-46) |
| Skills, aliases, careers, career skills, jobs raw/clean, job skills, unmatched terms, skill demand, resources, question bank | Data & AI (pipeline, taxonomy, content review) | Backend, AI Service |
| Knowledge base (documents, chunks), user embeddings, AI call logs | AI Service | Backend (dashboard reads AI call logs) |

Questions and resources are produced with the LLM and **reviewed by a person before use**. [Decided, AI-14, AI-45]

---

## 6. Key flows

### 6.1 CV upload and skill extraction (async, < 30 s)

```mermaid
sequenceDiagram
  autonumber
  participant F as Flutter app
  participant B as Backend API
  participant S as CV storage
  participant A as AI Service - Profile workflow
  participant L as LLM API

  F->>B: POST /me/cv - PDF or DOCX up to 5 MB
  B->>S: Store the file privately
  B-->>F: 202 Accepted with upload_id
  B->>A: POST /v1/cv/extract with the file
  A->>A: File to text, check 5 pages and 200 characters
  A->>A: Redact PII in code
  A->>L: Extract skills, education, experience with evidence - one call, 15 s max
  L-->>A: Structured JSON
  A->>A: Map to skill_id, estimate levels, mark low confidence as suggested
  A-->>B: Draft profile with model_version
  B->>B: Save as draft on the CV upload
  loop Every 2-3 s, up to 30 s
    F->>B: GET /me/cv/upload_id/status
    B-->>F: processing, done with draft, or failed with error code
  end
  F->>B: PUT /me/skills - list reviewed by the user
  B->>B: Save to user skills and profile
```

- **Time budget per step [Decided, AI-27, AI-50]:** reading the file ≤ 5 s; one LLM call ≤ 15 s; one retry, only for fast errors (429 / 5xx). Past 30 s the status becomes `CV_TIMEOUT` and the student enters skills by hand with autocomplete. (A 10 s timeout, the LLM call and 2 retries could reach a minute, which breaks the NFR.)
- **Files [Decided, AI-24]:** PDF or DOCX (many student CVs are DOCX), up to 5 MB and 5 pages. Text under 200 characters → `CV_NOT_PARSEABLE`. The AI Service turns the file into text; scanned PDFs are out of the MVP.
- The Backend checks the file type and size before storing; the AI Service checks pages and text length after conversion. [Proposed]

### 6.2 Career match and market gap

```mermaid
sequenceDiagram
  autonumber
  participant F as Flutter app
  participant B as Backend API
  participant A as AI Service - Career and Gap workflow
  participant DB as PostgreSQL market tables

  F->>B: GET /careers/match
  B->>A: POST /v1/career/match - student skills, level, market
  A->>DB: Read Top 10 demand and career embeddings
  A->>A: Skill overlap + embedding similarity, in code
  A-->>B: 3 careers ranked Strong, Good, Weak with missing skills
  B-->>F: Ranked careers, the top one marked suggested
  F->>B: PUT /me/target - chosen career
  F->>B: POST /me/gap
  B->>A: POST /v1/gap/analyze - student skill levels and target
  A->>DB: Read skill_demand for career, level, market
  A->>A: Missing, weak, strong and priority - in code
  A->>A: LLM writes a short explanation from the computed numbers
  A-->>B: Gap report JSON, chart-ready, explanation may be empty
  B->>B: Save gap report
  B-->>F: Gap report and trends
```

If the LLM call that writes the explanation fails, the gap report still comes back with all its numbers, without the explanation. The numbers are computed in code anyway. [Decided, AI-50]

### 6.3 Roadmap and study plan

```mermaid
sequenceDiagram
  autonumber
  participant F as Flutter app
  participant B as Backend API
  participant A as AI Service - Learning workflow

  F->>B: POST /me/roadmap - hours per day, days per week
  B->>A: POST /v1/roadmap/generate - prioritized gap skills with levels
  A->>A: Pick reviewed resources per skill, hours by formula
  A->>A: LLM orders the skills and writes the explanation
  A-->>B: Skills with resources and hours, model_version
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
  participant DB as PostgreSQL
  participant L as LLM API

  F->>B: POST /chat/sessions/session_id/messages
  B->>B: Check the daily message limit
  B->>A: POST /v1/chat - user, recent history, text, language
  A->>L: Router - up to 2 intents and an English search query
  L-->>A: Intents and search query
  par First intent
    A->>DB: SQL tool on allowlisted views, or vector search, or profile views
  and Second intent, if any
    A->>DB: Tool for the second intent
  end
  A->>L: One answer grounded on all retrieved data, in the student's language
  L-->>A: Answer
  A-->>B: Answer, sources, quick replies, no-data flag, model_version
  B->>B: Save messages
  B-->>F: Full reply, no streaming
```

- The Router returns **up to two intents**, which run in parallel, and the LLM answers **once**. Student questions are often mixed (market + profile), and this keeps the same number of LLM calls. [Decided, AI-51]
- The SQL tool reads **only the allowlisted views** in BD-5. [Decided, AI-46]
- The Router also writes an **English search query** in the same call; the knowledge-base search uses it, and the answer is in the student's language. Resources are mostly in English, and Egyptian Arabic and Franco are weak in most embedding models. [Decided, AI-55]

---

## 7. Core logic and formulas

| Logic | Definition | Where | Tag |
|---|---|---|---|
| **Skill demand** | `demand(s) = jobs in (career, level, market) that mention s ÷ all jobs in (career, level, market)`, over Internship + Junior jobs. Duplicates, jobs with career `other`, and skills with `confidence` < 0.6 are left out. `market = both` counts the jobs of both markets | Pipeline aggregation (SQL) | [Decided, AI-22] |
| **Small cells** | If a (career × level × market) cell has fewer than ~30 jobs, merge Internship with Junior; if it is still too small, merge the two markets. The student is told which basis was used. (In a 10-job cell, one job moves demand by 10%.) | Pipeline + gap report | [Decided, AI-41] |
| **Required skills** | The **Top 10 skills of each career** by demand. Any other skill above 15% demand is shown as "also requested", without a priority. The Top 10 is fixed at the taxonomy freeze (~week 8), so every gap skill has questions and resources | AI Service gap calculator | [Decided, AI-15, AI-29, AI-53] |
| **Student skill level** | Measured by the assessment when available: Beginner = 1, Intermediate = 2, Advanced = 3. Before that, estimated from where the skill appears in the CV: skills list = 1, project = 2, internship or job = 3 | Profile workflow (estimate), Backend assessment (measured) | [Decided, AI-26] |
| **Target level** | Internship = Beginner (1), Junior = Intermediate (2); the career's top 3 skills one level higher | AI Service | [Decided, AI-42] |
| **Distance** | `max(0, target_level − current_level)`, where a missing skill has current level 0 | AI Service | [Proposed] |
| **Gap status** | Missing: current = 0. Weak: 0 < current < target. Strong: current ≥ target | AI Service | [Decided] |
| **Priority** | `priority = demand × distance`, for Top 10 skills only | AI Service | [Decided] |
| **Career match** | `match = 0.6 × skill_overlap + 0.4 × embedding_similarity`. `skill_overlap = Σ demand of the Top 10 skills the student has ÷ Σ demand of all Top 10 skills`, so SQL at 70% of jobs weighs more than a skill at 15%. `embedding_similarity` = cosine between the student's embedding and the career's embedding (the `AVG` of its job embeddings). The weights are a starting point, tuned on a dev set. Shown as rank + Strong / Good / Weak + missing skills | AI Service | [Decided, AI-10, AI-38, AI-52] |
| **Hours per skill** | Total duration of the selected resources × 1.5, for each missing level; ~10 hours per missing level when there is no resource. The LLM only orders the skills and explains; its own estimates vary from run to run, and the hours decide the number of weeks | AI Service, Learning workflow, in code | [Decided, AI-54] |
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
  "model_version": "learning-wf-1.0",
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
| CV | `POST /me/cv` (multipart PDF or DOCX, returns 202 + `upload_id`), `GET /me/cv/{upload_id}/status` |
| Careers | `GET /careers`, `GET /careers/match` (ranked, DF-5), `PUT /me/target` |
| Assessment | `POST /assessments` (start for a skill: onboarding top 3, or any Top 10 skill), `POST /assessments/{id}/answers`, `GET /assessments/{id}/result` |
| Gap and market | `POST /me/gap`, `GET /me/gap`, `GET /market/trends?career=&level=&market=` |
| Roadmap | `POST /me/roadmap`, `GET /me/roadmap`, `GET /me/plan/week/{n}`, `POST /tasks/{id}/complete`, `POST /quizzes/{id}/submit` |
| Progress | `GET /me/progress` |
| Chat | `POST /chat/sessions`, `GET /chat/sessions/{id}`, `POST /chat/sessions/{id}/messages` |
| Admin | `GET /admin/analytics/users`, `/learning`, `/skill-demand`, `/market-trends`, `/system`, `/model-metrics` |
| Optional | `GET /market/jobs` (jobs browse with match score and missing skills) |
| Account | `DELETE /me` (delete account and data) |

Conventions [Proposed]: JSON, `snake_case`, cursor pagination (`?cursor=&limit=`), ISO-8601 UTC dates, `Authorization: Bearer <access_token>`, every response carries a `request_id`.

### 8.2 AI Service internal API (Backend only)

| Endpoint | Used by | Purpose |
|---|---|---|
| `POST /v1/cv/extract` | Backend | CV → draft profile (Profile workflow) |
| `POST /v1/career/match` | Backend | Ranked match for the 3 careers, from the student data in the request |
| `POST /v1/gap/analyze` | Backend | Gap report, from the student data in the request |
| `POST /v1/roadmap/generate` | Backend | Skills, resources, hours (Learning workflow) |
| `POST /v1/assessment/questions/generate` | Admin, offline | Draft questions (`status = draft`) for manual review |
| `POST /v1/chat` | Backend | Chatbot reply with sources |
| `GET /health`, `GET /v1/models` | Ops, dashboard | Health and model versions |

- **Every response carries `model_version`.** [Decided, AI-61]
- There is no `/v1/skills/extract` or `/v1/level/classify`: the pipeline imports both from `packages/ai-core`. [Decided, AI-37]
- Each endpoint's contract states its input, output, timeout and retry policy (BD-1, week 1). [Decided]

---

## 9. Cross-cutting concerns

### 9.1 Authentication and authorization

- JWT access token (short-lived, e.g. 15 min) + refresh token (e.g. 7–30 days), refresh rotation, logout revokes the refresh token. Exact values go in the week-1 auth contract. [Proposed]
- Passwords hashed with bcrypt or argon2. [Decided]
- Two roles: **User** and **Admin**. The dashboard is admin only. [Decided]
- Backend → AI Service uses an internal service key and is not exposed publicly. [Proposed]

### 9.2 Privacy and security

- HTTPS on every connection. [Decided]
- CV: PDF or DOCX, max 5 MB and 5 pages, stored privately, never shared with another user. [Decided, AI-24]
- PII (name, email, phone, links, national ID number, date of birth, address) is redacted **in code** before any external LLM call. [Decided, AI-25]
- The user can delete their account and data. [Decided]
- Secrets and keys live in environment variables, never in code or the repo. Commit `.env.example` only. [Decided]
- **Real student data stays out of the repo.** The repo holds evaluation scripts, labels and synthetic CVs only. Real CV texts and labelled real jobs live in a Drive folder closed to the team and are downloaded into `/data/` (git-ignored). Any file pushed stays in git history even after it is deleted, and **this repository is public**. [Decided, AI-9, AI-62]
- The app states that recommendations are based on market data and are not a job guarantee; the user consents to CV use. [Decided]

### 9.3 Reliability

- LLM failure: a retry policy per endpoint (default 2 retries; the CV flow 1 retry), then a clear message to the user; the rest of the app keeps working. [Decided, AI-27]
- The gap report returns its numbers even when the explanation fails. [Decided, AI-50]
- Scrapers: independent adapters, one failure does not stop the others. [Decided]
- Uptime of at least 95% during the demo and testing. [Decided]

### 9.4 Observability and cost

- One log format across services; basic metrics (requests, latency, errors) on the dashboard. [Decided]
- One log format for every AI call: endpoint, model, latency, tokens, cost, error. [Decided]
- Fixed monthly LLM budget, caching of repeated results, a smaller model for simple tasks. [Decided]
- **Budget thresholds [Decided, AI-56]**, so the student and the demo are not hurt by the pipeline or by one student:
  - **At 80% of the budget:** the pipeline pauses extraction (new jobs stay in `jobs_raw`) and the chatbot switches to the smaller model.
  - **At 100%:** the chatbot answers "not available right now"; gap and roadmap keep working.
  - ~30 chatbot messages per student per day, and part of the budget is reserved for demo week.

### 9.5 Errors and languages

- One error shape across the Backend [Proposed]:

  ```json
  { "error": { "code": "CV_TOO_LARGE", "message": "CV must be a PDF or DOCX up to 5 MB.", "details": {}, "request_id": "req_abc" } }
  ```

- CV codes from the AI side: `CV_NOT_PARSEABLE` (text under 200 characters), `CV_TIMEOUT` (over 30 s). Both lead to manual skill entry. [Decided, AI-24, AI-27]
- The Backend returns a stable `code`; Flutter maps codes to localized text, including empty states. Who translates is a week-3 contract item. [Proposed]
- UI in English first; chatbot answers in the user's language (Arabic or English). The chatbot golden set includes Egyptian Arabic and Franco questions. [Decided, AI-55]

---

## 10. Deployment

Docker Compose for local development and for the demo on a single server. [Decided]

| Service | Image / build | Notes |
|---|---|---|
| `backend` | `services/backend` | Public through the reverse proxy |
| `ai-service` | `services/ai-service` | Internal network only; imports `packages/ai-core` |
| `pipeline` | `services/data-pipeline` | Runs the daily cron; imports `packages/ai-core`; has its own LLM key |
| `postgres` | `pgvector/pgvector` | PostgreSQL with pgvector; volume for data |
| `dashboard` | `apps/dashboard` | Admin web app |
| `mock-server` | Generated from OpenAPI | For Flutter during development |
| `proxy` | Caddy or Nginx | HTTPS termination [Proposed] |

The shared `docker-compose.yml`, the environment variables and where cron runs are contract BD-7 (week 2). The vector store is decided: pgvector. [Decided, AI-38]

---

## 11. Repository layout

Proposed monorepo, so contracts and code change together in one PR. [Proposed]

```
techpath-ai/
├── README.md
├── ARCHITECTURE.md          ← this file
├── docs/
│   ├── TechPath_AI_MVP_v2.pdf   ← scope document
│   ├── ai-decisions.md      ← Data & AI decision log, one line per decision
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
├── packages/
│   └── ai-core/             ← shared by ai-service and data-pipeline: skill extraction, level classifier
│       └── models/          ← the trained classifier file with its version (committed)
├── ml/
│   ├── level-classifier/    ← training only: notebooks, data splits
│   └── eval/                ← evaluation scripts and labels (no real CVs)
├── infra/
│   ├── docker-compose.yml
│   └── .env.example
└── data/                    ← git-ignored: real CVs and labelled jobs from the team Drive
```

- **`packages/ai-core`** is the one place for code shared by the AI Service and the pipeline, including the trained model file with its version, so both use the copy from the same commit. `ml/level-classifier` is for training only. [Decided, AI-57]
- **`ml/eval`** has a script that computes every AI metric. It runs at each milestone (every 4 weeks) and whenever a prompt or a model changes; the results, by version, feed the dashboard's Model Metrics screen. Finding a problem in week 12 leaves no time to fix it. [Decided, AI-58]
- `.gitignore` blocks `*.joblib` with one exception, `packages/ai-core/models/*.joblib` (the classifier's file type), and keeps `/data/` out of git. [Decided, AI-57, AI-62]

Folders under `apps/`, `services/`, `packages/`, `ml/` and `infra/` are created by each team when they start.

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
| **Data & AI** | 3 (1 Data Analysis / Data Science + 2 AI/ML) | Data member: scraping, cleaning, taxonomy, analytics behind the dashboard. AI/ML: workflows and chatbot agent, RAG, skill extraction, level classifier, evaluation. Heaviest load in the first weeks, because everything depends on the data |
| **Backend** | 2 | Dev 1: core APIs, auth, DB. Dev 2: AI integration, cron, logging, job tables, study plan scheduler. One member with web experience builds the dashboard |
| **Flutter** | 2 | Dev 1: onboarding, profile, assessment. Dev 2: roadmap, study plan, market gap, chat |

Also needed [Decided]: one clear owner per role and one **Integration Owner** who checks that the parts work together.

### 12.2 Contracts

Each contract is written in [`contracts/`](contracts/), reviewed by both teams, and any later change needs both teams' approval. Due = the week the contract must be closed. IDs match [`contracts/README.md`](contracts/README.md).

**Backend ↔ Flutter**

| # | Interface | Agreement | Deliverable | Due |
|---|---|---|---|---|
| BF-1 | API contracts | Endpoints, request/response shapes, errors, pagination | OpenAPI spec + mock server | W1 |
| BF-2 | Auth and session | Token lifetime, refresh, logout, session expiry | Written auth flow | W1 |
| BF-3 | CV upload | Multipart upload (PDF or DOCX) + processing status (up to 30 s), manual fallback. **Data & AI also reviews it**, because the draft carries `estimated`, "suggested" and `evidence`, all produced by the AI (AI-61) | Status shape, result, error messages | W2 |
| BF-4 | Roadmap and study plan schema | Weeks → Modules → Lessons → Daily Tasks (minutes), how progress is recorded | Shared JSON schema | W2 |
| BF-5 | Chatbot in the app | Full reply, no streaming; how sources and quick replies look | Message and sources shape | W3 |
| BF-6 | Errors and languages | Error codes, who translates (Backend or Flutter), empty states | Error code table | W3 |

**Backend ↔ Data & AI**

| # | Interface | Agreement | Deliverable | Due |
|---|---|---|---|---|
| BD-1 | AI Service shape | Separate service (FastAPI); input/output, timeout, retry per endpoint; **`model_version` in every AI response** (absorbs BD-6, AI-57, AI-61) | Doc per AI endpoint (CV, career match, gap, roadmap, chat) | W1 |
| BD-2 | ERD and table ownership | **One file, two sections:** the Backend writes the user tables, Data & AI writes the market and AI tables, each team reviews the other's. Same rule as [5.3](#53-ownership-rule-decided); the fields in [5](#5-data-model-and-table-ownership) are in from week 1 (AI-60) | Unified ERD + ownership rule + migrations | W1 |
| BD-3 | Skill taxonomy | One source of truth; everyone uses `skill_id` | Shared taxonomy file + aliases | W2 |
| BD-4 | Study plan scheduling | Learning workflow gives skills + hours; Backend splits into weeks | Scheduler input/output shape | W2 |
| BD-5 | Chatbot and user data | The SQL tool reads **only an allowlist of views**. These are the only Backend tables the AI reads; every other endpoint gets its data in the request (AI-46) | List of allowed views | W3 |
| ~~BD-6~~ | ~~Model serving~~ | **Merged into BD-1.** The classifier is a package, not an API (AI-57, AI-61) | — | — |
| BD-7 | Pipeline run and deployment | Where cron runs, Docker, env vars, secrets | Shared Docker Compose | W2 |
| BD-8 | Logging and AI metrics | Log shape per AI call (latency, cost, errors) for the dashboard | Unified log format | W4 |

**Data & AI ↔ Flutter (through the Backend)**

| # | Interface | Agreement | Deliverable | Due |
|---|---|---|---|---|
| DF-1 | Assessment questions | Question types, difficulty, correct answer, explanation, how they are shown and scored | Unified question shape | W2 |
| DF-2 | Market gap result | What Flutter charts: skill, demand %, student level (measured or estimated), priority, the basis used for small cells | Chart-ready JSON | W3 |
| DF-3 | Chatbot reply | Markdown or not, how sources show, what happens with no data | Unified message shape | W3 |
| DF-4 | Roadmap content | Lesson and resource shape (link, duration, type) | Unified resource shape | W2 |
| **DF-5** | **Career match result** (new) | Rank + Strong / Good / Weak + missing skills. The gap had a contract (DF-2) and the match did not (AI-61) | Match result JSON | W3 |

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

AI dates from the decision log: taxonomy and Top 10 freeze around **week 8** (AI-53); `ml/eval` runs at every 4-week milestone (AI-58); a labeling sprint for the whole team (AI-59). The timeline itself is being discussed by the whole team (see [17](#17-decision-log-and-open-questions)).

---

## 14. Non-functional targets

Targets for the MVP; adjust them after the first real measurement. Each one must be testable. AI targets are measured by the `ml/eval` script at every milestone and on every prompt or model change. [Decided, AI-58]

| Category | Requirement | Target |
|---|---|---|
| Performance | Regular APIs (profile, roadmap, progress) | p95 < 500 ms |
| Performance | Chatbot first reply | < 5 s |
| Performance | CV upload and analysis | < 30 s; past that `CV_TIMEOUT` and manual entry |
| Performance | Dashboard pages | < 3 s |
| Scalability | Concurrent users in the demo | 100, stateless backend |
| Reliability | Availability during demo and testing | ≥ 95% |
| AI quality | Skill extraction (AI-02) | Micro-F1 ≥ 0.75, precision ≥ 0.80, recall ≥ 0.65 |
| AI quality | CV extraction (AI-01) | The same three skill metrics + ≥ 0.85 on profile fields |
| AI quality | Taxonomy coverage | Unmatched terms < 15% |
| AI quality | Job level classifier | Macro-F1 ≥ 0.70 on a separate test set; entry-level precision ≥ 0.85 |
| AI quality | Chatbot | ≥ 80% correct and sourced answers on a 30-question golden set (with Egyptian Arabic and Franco questions); no guessing without data |
| AI quality | Market numbers | Every number from SQL with date and source |
| Privacy | PII redaction | 0 leaks on the real CVs |
| Data quality | Market jobs | Required fields, duplicates marked and left out of counts, raw kept, refreshed at least every 7 days |
| Compatibility | Platforms | Flutter on Android (iOS if available); dashboard on Chrome |
| Maintainability | Code quality | PR + review for every change; OpenAPI/Swagger docs; unit tests for gap logic, plan generator and API basics |

---

## 15. Risks

| Risk | Mitigation |
|---|---|
| **Data is the bottleneck** | Lock the job schema and taxonomy in the first 2 weeks |
| Gulf sources | Gulf moved to V2; confirm a source that allows collection before starting |
| Job level is often not stated in postings | Evaluate the level classifier and rules carefully; fall back on experience years and `level_confidence` |
| Trends need history | Trends need 8 weeks of scraped data from the same source; start the scrapers as early as possible; `trend_available = false` where data is short; Kaggle only as a historical reference (AI-49) |
| **Manual work, ~35 hours** (gold sets, CVs, reviewing ~300 questions and ~60 resources, the chatbot golden set) | A labeling sprint for the whole team with one guide (~5 hours per person); each career's items are reviewed by the people closest to that field. On the two AI members alone it would eat their build time (AI-59) |
| **Scraping:** a site blocks scraping or changes its layout | One adapter per source, daily job count per source logged, the other sources keep running (AI-23) |
| **LLM price or model changes** | `model_version` and `extractor_version` on every result, `ml/eval` reruns on any change, budget thresholds (AI-23, AI-56) |
| **Taxonomy changes before the freeze** (~week 8) | `taxonomy_version` on jobs; `unmatched_terms` allows remapping without new LLM calls (AI-23) |
| Exams slow the team down | Week 12 is an empty buffer |
| Integration | API contracts fixed in week 1; Flutter works on mock data; AI endpoints tested with JSON fixtures |
| LLM cost and limits | API budget set at the start, caching of repeated results, 80% / 100% thresholds |

---

## 16. Out of scope (V2 / backlog)

Career Simulator, AI Project Generator, AI Interview Simulator, the full Gulf market, Knowledge Graph, Skill Clustering, Skill Demand Forecasting (ARIMA / Prophet / XGBoost), XGBoost job matching, Learning Drop-off Predictor, NER training for skill extraction, scraping LinkedIn / Indeed / Upwork / Khamsat / Mostaql, MinIO / S3 / Airflow, full ESCO / O\*NET, more careers (Frontend, Mobile, Cybersecurity, DevOps, …), adaptive assessment and coding challenges, original learning content, application tracking and notifications, chatbot-driven onboarding, advanced AI system monitoring, scanned PDF CVs (OCR), Qdrant or any separate vector database.

See the PDF for the reason and post-MVP priority of each item.

---

## 17. Decision log and open questions

AI decisions are summarized one line each in [`docs/ai-decisions.md`](docs/ai-decisions.md); this section points to them as **AI-n**. [Decided, AI-43]

### Decided

| Decision | Result |
|---|---|
| Market in the MVP | Egypt + Remote only (a student can target both); Gulf in V2 |
| Model trained from scratch | Job Level Classifier (Intern / Junior / Mid / Senior) |
| Careers | 3: Backend, Data Analyst, ML Engineer |
| Study plan inputs | Hours per day + days per week |
| AI Service shape | Separate service from the Backend |
| Who owns the study plan scheduler | Backend team |
| Chatbot | Full reply, no streaming, in the MVP |
| Web dashboard | Built by one Backend member with web experience |
| Scraping and data pipeline | Data Analysis / Data Science member of the Data & AI team |
| Dashboard technology | Chosen by the Backend member who builds it |
| Vector store | pgvector inside PostgreSQL (AI-38) |
| Agents | 3 fixed-step LangGraph workflows + the chatbot agent with its Router (AI-47) |
| Shared AI code | `packages/ai-core`, imported by the AI Service and the pipeline; no extraction or classification APIs (AI-37) |
| What the AI reads from the Backend | Only the chatbot's allowlisted views; everything else comes in the request (AI-46) |
| Required skills | Top 10 per career, fixed at the taxonomy freeze (~week 8) (AI-53) |
| Career match result | Rank + Strong / Good / Weak + missing skills (AI-11, AI-36) |

### Open

| Question | Owner | By |
|---|---|---|
| Backend framework | Backend team | Week 1 (needed for the OpenAPI spec) |
| Dashboard framework | Dashboard owner | Week 2 |
| Split of AI responsibilities between the two AI/ML members | Whole team | Separate discussion |
| Privacy handling in the Backend | Whole team | Separate discussion |
| Timeline | Whole team | Separate discussion |
| LLM and embeddings provider, monthly budget, who pays | Whole team | Separate discussion |
| Every **[Proposed]** item in this file | Whole team | Next weekly meeting |

### Raised while applying the v2 changes

Points for the next meeting. None of them blocks starting work.

| # | Point | Suggestion |
|---|---|---|
| 1 | Trends need 8 weeks of scraped data from the same source (AI-49), but the timeline puts scraping in weeks 7–9. Started then, no skill would show a trend at the demo | Run the scrapers daily by week 4 at the latest; bring this to the timeline discussion |
| 2 | The Top 10 is fixed at ~week 8 (AI-53), but the gap, the questions (~300) and the resources (~60) are built for it from week 3 | Agree a provisional Top 10 by week 3 (Kaggle + first scraped weeks) and accept that a few questions and resources may change at the freeze |
| 3 | The default "2 retries" does not fit the chatbot's 5 s first-reply target either, as it did not fit the CV's 30 s (AI-27) | Set the timeout and retry policy per endpoint in BD-1 |
| 4 | The Strong / Good / Weak thresholds of the career match are not defined | Define them in DF-5 |
| 5 | Where questions and resources are reviewed (a dashboard screen or a script) is not stated | Decide it in the labeling sprint guide (AI-59) |

When a decision is made, update these tables and, for anything structural, add a short ADR in `docs/adr/`.

---

## 18. Revision history

| Version | Date | Changes |
|---|---|---|
| 1 | 3 Dec 2026 | First version, from the MVP scope document |
| 2 | 21 Dec 2026 | Applies the Data & AI review (4 and 7 Dec, change list of 8 Dec): career match before choosing a career, ranked Strong / Good / Weak; measured vs estimated skill levels; Top 10 required skills; 3 fixed-step workflows + chatbot agent; `packages/ai-core` shared by the AI Service and the pipeline; student data sent in the request, views for the chatbot only; pgvector decided; new fields (`USER_SKILLS`, `USER_TARGETS`, `JOBS`, `JOB_SKILLS`, `QUESTIONS`) and tables (`user_embeddings`, `unmatched_terms`); same-source trends; PDF or DOCX CVs with a 30 s time budget; wider PII redaction; full AI quality targets and the `ml/eval` script; budget thresholds; new risks; contracts BD-2 and BD-5 updated, BD-6 merged into BD-1, DF-5 added; `.gitignore` exception for the classifier file |
