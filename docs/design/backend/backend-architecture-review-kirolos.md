# TechPath AI – Backend Architecture Review

**Owner:** Kirolos Emad  
**Role:** Backend Dev 1 – Core APIs, Authentication, Database  
**Reference:** `ARCHITECTURE.md` – Version 2, 21 Dec 2026  
**Status:** Reviewed – ready for team confirmation

## 1. Scope of my responsibility

According to the architecture, Backend Dev 1 owns:
- Core Backend APIs.
- Authentication and authorization.
- User-domain database design and migrations.

Backend Dev 2 owns AI Service integration, cron, logging, job tables, and the study-plan scheduler. These responsibilities should remain separate unless the Backend team agrees otherwise.

## 2. Architecture rules that Backend must follow

1. Flutter and the admin dashboard communicate only with the Backend. They must not call the AI Service or database directly.
2. The Backend is stateless; user sessions must not depend on in-memory server state.
3. Every database table has one writer. Backend writes user-domain tables; Data & AI writes market and AI tables; AI Service writes its own knowledge-base, embedding, and AI-call-log tables.
4. The Backend persists AI results in user-domain tables.
5. Career Match, Gap, and Roadmap requests send the required student data to AI Service in the request body. AI Service must not read Backend user tables for these workflows.
6. Only the Chatbot may read Backend data, and only through an agreed allowlist of read-only views (BD-5).
7. Cross-team interfaces must have written contracts before implementation.

## 3. User-domain database owned by Backend

The high-level ERD identifies these Backend-owned entities:

- `USERS`
- `PROFILES`
- `EDUCATION`
- `EXPERIENCE`
- `PROJECTS`
- `USER_SKILLS`
- `CV_UPLOADS`
- `USER_TARGETS`
- `ASSESSMENT_ATTEMPTS`
- `ATTEMPT_ANSWERS`
- `GAP_REPORTS`
- `GAP_ITEMS`
- `ROADMAPS`
- `PLAN_WEEKS`
- `PLAN_MODULES`
- `PLAN_LESSONS`
- `DAILY_TASKS`
- `PROGRESS_EVENTS`
- `CHAT_SESSIONS`
- `CHAT_MESSAGES`

Important fields explicitly called out in the architecture:

- `USERS`: `id`, `email`, `password_hash`, `role` (`user` or `admin`).
- `USER_SKILLS`: `user_id`, `skill_id`, `level`, `source`, `estimated`, `confidence`, `evidence`.
- `USER_TARGETS`: `user_id`, `career_id`, `level`, `market` (`egypt`, `remote`, `both`; default `both`).
- `GAP_ITEMS`: `gap_report_id`, `skill_id`, `demand_pct`, `status`, `priority`.
- `DAILY_TASKS`: `id`, `day`, `type`, `minutes`, `status`.

The architecture shows a high-level ERD, while the full column-level design belongs in `contracts/erd.md` (BD-2). Do not invent missing columns; record them as design questions and agree them with the relevant team.

## 4. Core API areas in scope

The public API list in the architecture includes:

| Area | Required endpoints / operations |
|---|---|
| Auth | `POST /auth/register`, `/auth/login`, `/auth/refresh`, `/auth/logout` |
| Profile | `GET/PUT /me/profile`; CRUD for `/me/education`, `/me/experience`, `/me/projects`, `/me/interests`; `GET/PUT /me/skills` |
| CV | `POST /me/cv`; `GET /me/cv/{upload_id}/status` |
| Careers | `GET /careers`, `GET /careers/match`, `PUT /me/target` |
| Assessment | `POST /assessments`, `POST /assessments/{id}/answers`, `GET /assessments/{id}/result` |
| Gap / market | `POST /me/gap`, `GET /me/gap`, `GET /market/trends` |
| Roadmap / plan | `POST /me/roadmap`, `GET /me/roadmap`, `GET /me/plan/week/{n}`, task completion, quiz submission |
| Progress | `GET /me/progress` |
| Chat | Create/list sessions and send messages |
| Account | `DELETE /me` |

The admin analytics endpoints are also part of the Backend API surface, but dashboard implementation is assigned to the Backend member with web experience. Confirm the exact split with the Backend team.

## 5. Authentication and authorization requirements

- Passwords must be hashed using bcrypt or argon2.
- Roles are `User` and `Admin`; the dashboard is Admin-only.
- The architecture proposes short-lived JWT access tokens and refresh tokens with rotation. Exact lifetimes must be agreed in the auth contract (BF-2); examples in the architecture are not final values.
- Logout revokes the refresh token.
- Backend-to-AI Service communication should use an internal service key; confirm its final handling with the team.

## 6. CV, privacy, and security constraints

- Accept PDF or DOCX only; maximum 5 MB and 5 pages.
- Store uploaded CVs privately; do not expose one user's file to another user.
- Backend validates file type and size before storage. AI Service handles text conversion, page count, text length, and PII redaction before external LLM calls.
- The user must be able to delete their account and data.
- Secrets belong in environment variables. Commit `.env.example`, never real secrets.
- The repository is public according to the architecture: real student data and real CV contents must stay outside Git; use synthetic examples only.

## 7. Contracts that affect my work

| Contract | What must be agreed | My involvement |
|---|---|---|
| BF-1 | Public API endpoints, request/response formats, errors, pagination; OpenAPI spec and mock server | Owner with Backend team |
| BF-2 | Token lifetimes, refresh, logout, session expiry | Owner with Flutter review |
| BF-3 | CV multipart upload, status, result, error messages, manual fallback | Backend side; Data & AI reviews AI-produced draft fields |
| BD-2 | One ERD file with Backend user tables and Data & AI market/AI tables; migrations and ownership | Owner for Backend section; review Data & AI section |
| BD-5 | Allowlisted read-only views for Chatbot access | Coordinate with Backend Dev 2 and AI |

## 8. Open decisions to confirm – do not assume

1. Backend framework: the architecture marks this as open; Backend team must decide it in week 1.
2. Exact access-token and refresh-token lifetimes and refresh-token storage/rotation details: finalize in BF-2.
3. Exact column-level definitions, constraints, indexes, and deletion behavior for every user table: finalize in `contracts/erd.md`.
4. Privacy handling details in the Backend: the architecture lists this as a whole-team decision.
5. One consistent API error response shape and localization ownership: the error shape is proposed, and localization ownership is not finalized.
6. The exact allowlist of database views available to the Chatbot: finalize in BD-5.

## 9. Review checklist

- [ ] Backend Dev 1 / Dev 2 responsibility split confirmed.
- [ ] Backend framework selected and recorded.
- [ ] User-domain ERD columns, keys, constraints, and indexes reviewed.
- [ ] Data & AI ownership and shared references (`skill_id`, `career_id`) reviewed.
- [ ] BF-1 OpenAPI contract agreed with Flutter.
- [ ] BF-2 authentication contract agreed with Flutter.
- [ ] BF-3 CV upload contract reviewed with Flutter and Data & AI.
- [ ] BD-2 unified ERD reviewed by Backend and Data & AI.
- [ ] BD-5 allowlisted views agreed with AI.
- [ ] All open questions recorded instead of assumed.

## 10. Expected output of this task

Save this review under `docs/design/backend/architecture-review.md`, review the open decisions with the Backend team, and then proceed to the Use Case Diagram and the detailed Backend ERD.
