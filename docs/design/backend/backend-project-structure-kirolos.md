# TechPath AI — Backend Project Structure

**Owner:** Kirolos Emad — Backend Dev 1  
**Scope:** Backend project organization only (no implementation code)  
**Proposed stack:** Node.js + Express + Supabase (managed PostgreSQL database)  
**Status:** Structure draft — Supabase is the expected database platform, subject to final team confirmation.

## 1. Directory Tree

```text
backend/
├── docs/
│   ├── design/
│   │   ├── architecture-review.md
│   │   ├── use-case-diagram/             # Diagram source and exported images
│   │   ├── erd.md
│   │   └── authentication-flow.md
│   └── api/                              # OpenAPI specification and API examples
│
├── src/
│   ├── app.js                            # Express app configuration
│   ├── server.js                         # Server startup
│   │
│   ├── config/
│   │   ├── env.js                        # Environment configuration
│   │   ├── supabase.js                   # Supabase client configuration
│   │   └── security.js                   # Security-related configuration
│   │
│   ├── modules/
│   │   ├── auth/
│   │   │   ├── routes/
│   │   │   ├── controllers/
│   │   │   ├── services/
│   │   │   ├── repositories/
│   │   │   └── validations/
│   │   │
│   │   ├── profile/
│   │   ├── cv/
│   │   ├── careers/
│   │   ├── assessment/
│   │   ├── gap/
│   │   ├── roadmap/
│   │   ├── progress/
│   │   ├── chat/
│   │   ├── market/
│   │   └── admin/
│   │
│   ├── middlewares/                      # Authentication, authorization, validation, errors
│   ├── integrations/                    # AI Service and other service boundaries
│   ├── shared/                          # Shared utilities, constants, and common components
│   └── errors/                          # Application error definitions and handling
│
├── supabase/
│   ├── migrations/                      # Database schema migrations
│   ├── seed.sql                         # Development/test seed data (synthetic only)
│   └── config.toml                      # Supabase local project configuration
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/                        # Synthetic test data only
│
├── .env.example                         # Environment variable names/placeholders only
├── .gitignore
├── package.json
├── package-lock.json
└── README.md
```

> The repeated subfolders shown under `auth/` represent the standard feature-module layout. The same layout can be applied to the other modules when implementation starts. This document defines organization only; it does not create source code or API implementations.

## 2. Main Folder Responsibilities

| Folder | Responsibility |
|---|---|
| `config/` | Environment loading, Supabase client configuration, and application settings. |
| `modules/` | Feature-based organization of Backend functionality. |
| `routes/` | Express endpoint definitions for each module. |
| `controllers/` | HTTP request and response handling. |
| `services/` | Business logic for each module. |
| `repositories/` | Data access operations, keeping database access separate from business logic. |
| `validations/` | Request input validation rules. |
| `middlewares/` | Shared Express middleware, including authentication, authorization, and error handling. |
| `integrations/` | Communication boundaries for the AI Service and other external/internal services. |
| `shared/` | Reusable utilities and constants used across modules. |
| `errors/` | Consistent application error definitions and handling. |
| `supabase/migrations/` | Versioned PostgreSQL schema changes managed for the Supabase project. |
| `tests/` | Unit and integration tests, with synthetic fixtures. |
| `docs/` | Architecture, diagrams, ERD, API contracts, and technical documentation. |

## 3. Module Scope

The `modules/` directory follows the Backend areas defined in Architecture v2:

- `auth/` — registration, login, token refresh, and logout.
- `profile/` — user profile, education, experience, projects, interests, and skills.
- `cv/` — CV upload metadata and processing status.
- `careers/` — career browsing, matching endpoints, and user target selection.
- `assessment/` — assessment attempts, answers, and results.
- `gap/` — user skill-gap reports and gap items.
- `roadmap/` — roadmaps, weekly plans, modules, lessons, and daily tasks.
- `progress/` — user progress and progress events.
- `chat/` — chat sessions and messages.
- `market/` — market trends endpoints.
- `admin/` — admin-only endpoints and analytics.

## 4. Ownership Boundaries

- Express is the Backend API framework. Flutter and the admin dashboard communicate with the Backend API; they do not connect directly to the database or AI Service.
- Supabase is proposed as the hosted PostgreSQL platform. Backend database access is kept behind the module `repositories/` layer.
- Backend remains responsible for application authentication and authorization according to the current Architecture baseline. This structure does **not** assume that Supabase Auth will be used.
- Supabase Storage is not included as a committed choice; CV/file storage still needs a team decision.
- Backend-owned user-domain tables remain separate from Data & AI-owned tables. Shared identifiers and foreign-key details must follow the agreed ERD/contracts.
- AI Service communication belongs under `integrations/`; its implementation ownership remains coordinated with Backend Dev 2 and the AI team.

## 5. Decisions Still to Confirm

1. Confirm Supabase as the team's database platform.
2. Choose the server-side database access approach (`supabase-js` client or a PostgreSQL driver) and document it consistently.
3. Confirm whether Supabase Storage will be used for CV files or another private storage provider will be selected.
4. Keep the authentication implementation aligned with the agreed BF-2 contract; do not assume Supabase Auth without team approval.

## 6. Notes

1. This is a folder/file organization proposal, not an implementation. No application code is included.
2. `supabase/config.toml` and migration files are shown as project structure items; they are created/configured when the team initializes the Supabase project.
3. `.env.example` contains variable names/placeholders only; real credentials belong in an untracked `.env` file or the deployment secret manager.
4. Never commit real student records, CV contents, API keys, database passwords, or Supabase service-role secrets.
5. Database migrations must respect Backend/Data & AI table ownership and the approved ERD.
