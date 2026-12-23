# 6. Contract review with AI and Flutter

**The review with the teams has not happened yet.** This file prepares it: what changed, what each team should check, and where to record the result. Fill in [the sign-off table](#5-sign-off) after the meeting.

## 1. Differences from ARCHITECTURE.md

[ARCHITECTURE.md section 8](../../../ARCHITECTURE.md#8-api-surface) calls its list "indicative only". This design changes these parts. If the reviewers agree, the architecture needs the same changes.

| Architecture | This design | Why |
|---|---|---|
| `PUT /me/profile`, `PUT /me/target` | `PATCH` | Both are partial updates. The target is set in two steps |
| `PUT /me/skills` with the whole list | `POST`, `PATCH`, `DELETE` for one skill | Replacing the list from the phone could erase a level that was measured in the meantime |
| `PUT /me/skills` after the CV review | `POST /me/cv/{upload_id}/confirm` | The student also reviews education, experience and projects. All are saved together or not at all |
| - | `GET /skills`, `GET /interests` | Autocomplete and the list of interests need a source |
| - | `GET /me/target` | The app needs it to resume onboarding |
| - | `GET /me/cv`, `DELETE /me/cv`, `GET /files/cv/{download_token}` | CV-04 in the Backend 1 SRS |
| - | `POST /me/onboarding/skip-quiz` | Only if the team agrees on [Q-05](07-open-questions.md#q-05) |
| - | `GET /quizzes/{quiz_id}` | There was an endpoint to submit a quiz and none to read it |
| - | `GET /chat/sessions` | Old sessions would be lost after reinstalling the app |
| - | `GET /admin/users`, `PATCH /admin/users/{user_id}` | ROLE-03 in the Backend 1 SRS |
| - | `GET /health` | Docker and the proxy need it |

## 2. AI Service: what the backend sends and expects

Contract BD-1 belongs to Data & AI, and it is not written yet. These shapes are the **backend's proposal** for it, not an agreed contract.

**For every call**

- Internal network only, with the headers `X-Service-Key` and `X-Request-Id`.
- Every answer has `model_version`.
- Errors have the same shape as the backend's: `{ "error": { "code", "message", "details", "request_id" } }`.
- The backend never sends name, email or phone as fields. The CV file does contain them, and the AI Service redacts them before the LLM call.

| Call | Time limit (proposed) | LLM retries | If it fails |
|---|---|---|---|
| `POST /v1/cv/extract` | What is left of the 30 s since the upload | 1, only for 429 and 5xx (decided, AI-27) | CV status `failed` |
| `POST /v1/career/match` | 10 s | No LLM call | 502, 503 or 504 |
| `POST /v1/gap/analyze` | 15 s | 1 (proposed) | The numbers come back without the explanation |
| `POST /v1/roadmap/generate` | 30 s | 1 (proposed) | 502, 503 or 504. The old roadmap stays |
| `POST /v1/chat` | 15 s. The target is under 5 s | 1 (proposed) | 502, 503 or 504 |

### POST /v1/cv/extract

Request: `multipart/form-data` with `file` and `file_type` (`pdf` or `docx`).

```json
{
  "skills": [
    { "skill_id": "sql", "level": "intermediate", "estimated": true, "confidence": 0.93, "evidence": "Project: Sales dashboard", "suggested": false }
  ],
  "unmatched_skills": ["Team spirit"],
  "education": [
    { "institution": "Cairo University", "degree": "bachelor", "field_of_study": "Information Systems", "start_date": "2022-09", "end_date": "2026-06", "is_current": false, "grade": null }
  ],
  "experience": [
    { "title": "Data Analyst Intern", "organization": "Example Co", "type": "internship", "start_date": "2025-07", "end_date": "2025-09", "is_current": false, "description": "Built weekly sales reports.", "skill_ids": ["excel"] }
  ],
  "projects": [
    { "title": "Sales dashboard", "description": "Dashboard over a public dataset.", "skill_ids": ["sql"], "link": null, "date": null }
  ],
  "model_version": "profile-wf-1.0"
}
```

Errors: `CV_NOT_PARSEABLE`, `CV_TOO_MANY_PAGES`, `CV_TIMEOUT`.

To check: `degree` and `type` use the same allowed values as the backend. What does the AI return when a CV has no start date, which the backend requires? ([Q-16](07-open-questions.md#q-16))

### POST /v1/career/match

```json
{
  "user_id": "7c1f3a52-0b1e-4c57-9a55-2f6f0c1d8e10",
  "skills": [ { "skill_id": "sql", "level": "intermediate", "estimated": true } ],
  "level": "junior",
  "market": "both"
}
```

The answer is the body of [`GET /careers/match`](04-api-reference.md#get-careersmatch) without the English names, which the backend adds. `user_id` is there because the AI Service stores the student's embedding.

### POST /v1/gap/analyze

```json
{
  "skills": [ { "skill_id": "sql", "level": "intermediate", "estimated": false } ],
  "career_id": "data_analyst",
  "level": "junior",
  "market": "both",
  "language": "en"
}
```

The answer is the body of [`POST /me/gap`](04-api-reference.md#post-megap) without `gap_report_id`, `outdated`, `created_at` and the names. No market data is an error with the code `MARKET_DATA_UNAVAILABLE`.

### POST /v1/roadmap/generate

```json
{
  "career_id": "data_analyst",
  "level": "junior",
  "market": "both",
  "gaps": [
    { "skill_id": "power_bi", "current_level": null, "target_level": "advanced", "priority": 1.74 },
    { "skill_id": "sql", "current_level": "intermediate", "target_level": "advanced", "priority": 0.72 }
  ],
  "language": "en"
}
```

```json
{
  "skills": [
    {
      "skill_id": "power_bi",
      "order": 1,
      "hours": 30,
      "resources": [
        { "resource_id": "res_101", "type": "video", "title": "Getting started", "url": "https://example.com/power-bi", "duration_min": 45, "level": "beginner" }
      ]
    }
  ],
  "explanation": "Start with Power BI, then deepen SQL.",
  "model_version": "learning-wf-1.0"
}
```

Only gaps with status `missing` or `weak` are sent. `resources` may be empty. The backend builds weeks and tasks from this, as contract BD-4 describes.

To check: who names the modules and lessons, and who chooses the quiz questions? ([Q-18](07-open-questions.md#q-18))

### POST /v1/chat

```json
{
  "user_id": "7c1f3a52-0b1e-4c57-9a55-2f6f0c1d8e10",
  "text": "ايه أكتر مهارة مطلوبة للـ data analyst؟",
  "preferred_language": "en",
  "history": [ { "role": "user", "content": "Hi" }, { "role": "assistant", "content": "Hello! How can I help?" } ]
}
```

```json
{
  "content": "أكتر مهارة مطلوبة هي SQL: موجودة في 72% من الوظايف.",
  "sources": [ { "title": "Skill demand, Egypt + Remote", "url": null, "type": "market_data", "date": "2026-12-01" } ],
  "quick_replies": ["إزاي أتعلم SQL؟"],
  "no_data": false,
  "model_version": "chatbot-1.0"
}
```

The chatbot must use only the `user_id` in the request when it reads the views. The text of the message can never change whose data it reads.

## 3. Checklist for the review

### Data & AI

- [ ] The five shapes above match what the workflows can return
- [ ] The time limits and retries are realistic
- [ ] `demand_pct` is a percentage from 0 to 100, not a fraction
- [ ] The question shape (DF-1), gap (DF-2), chat reply (DF-3), resource (DF-4) and match (DF-5) fit
- [ ] Questions marked "Data & AI" in [07](07-open-questions.md) are answered

### Flutter

- [ ] Every screen has the data it needs. Screens and endpoints:

| Screen | Endpoints |
|---|---|
| Register, Login | `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout` |
| Onboarding: level and market | `PATCH /me/target` |
| CV upload and review | `POST /me/cv`, `GET /me/cv/{upload_id}/status`, `POST /me/cv/{upload_id}/confirm` |
| Profile | `GET /me/profile`, `PATCH /me/profile`, `/me/education`, `/me/experience`, `/me/projects`, `/me/interests`, `/me/skills`, `GET /skills` |
| Career match | `GET /careers/match`, `PATCH /me/target` |
| Assessment | `POST /assessments`, `POST /assessments/{assessment_id}/answers`, `GET /assessments/{assessment_id}/result` |
| Market gap and trends | `POST /me/gap`, `GET /me/gap`, `GET /market/trends` |
| Roadmap and learning | `POST /me/roadmap`, `GET /me/roadmap`, `GET /me/plan/week/{week}`, `POST /tasks/{task_id}/complete`, `GET /quizzes/{quiz_id}`, `POST /quizzes/{quiz_id}/submit` |
| Progress | `GET /me/progress` |
| Chat | `POST /chat/sessions`, `GET /chat/sessions`, `GET /chat/sessions/{session_id}`, `POST /chat/sessions/{session_id}/messages` |
| Settings | `DELETE /me`, `GET /me/cv`, `DELETE /me/cv` |

- [ ] The app can handle every code in the [error table](05-errors-and-validation.md#all-error-codes)
- [ ] The app runs one token refresh at a time
- [ ] The mock server works with the app
- [ ] Questions marked "Flutter" in [07](07-open-questions.md) are answered

### Kirolos (Backend 2)

- [ ] Field names match the database design
- [ ] The Career, Gap, Roadmap and Progress endpoints cover the Backend 2 SRS
- [ ] The missing tables and columns below are in the ERD

## 4. What the database design needs

API field names follow the ERD in [ARCHITECTURE.md section 5](../../../ARCHITECTURE.md#5-data-model-and-table-ownership) where it has them. These are needed and are not there yet. Names are proposals.

**New tables**

| Table | Needed by | Main columns |
|---|---|---|
| `refresh_tokens` | Auth | `user_id`, `token_hash`, `expires_at`, `used_at`, `revoked_at` |
| `interests` | `GET /interests` | `interest_id`, `name_en`, `name_ar` |
| `user_interests` | `/me/interests` | `user_id`, `interest_id` |
| `quizzes` | Roadmap quizzes | `id`, `lesson_id`, `skill_id`, and the questions it contains |
| `quiz_attempts` | Quiz results | `quiz_id`, `user_id`, `attempt_number`, `score_percent`, answers, `created_at` |

**New columns**

| Table | Columns |
|---|---|
| `users` | `account_status`, `onboarding_status`, `terms_accepted_at`, `created_at`, `last_login_at`, and the failed-login count and lock time |
| `cv_uploads` | `file_ref`, `file_type`, `file_size`, `original_name`, `status`, `draft`, `error_code`, `model_version`, `uploaded_at`, `processed_at` |
| `user_targets` | `career_id` must allow `null` until step 2 |
| `gap_reports` | `basis`, `explanation`, `outdated`, `model_version`, `created_at` |
| `gap_items` | `current_level`, `estimated`, `target_level`, `distance`. Skills in "also requested" have no priority |
| `roadmaps` | `hours_per_day`, `days_per_week`, `total_weeks`, `explanation`, `outdated`, `active`, `model_version` |
| `daily_tasks` | `quiz_id`, `completed_at` |
| `chat_messages` | `client_message_id` (unique in a session), `sources`, `quick_replies`, `no_data` |

**Names that differ between the API and the table**

| API | Table |
|---|---|
| `full_name` in `UserSummary` | Owned by `profiles` in the SRS, not by `users` |
| `education_id`, `gap_report_id`, `task_id` and other `<name>_id` | `id` of that table |
| `assessment_id` | `assessment_attempts.id` |
| `estimated: null` in the gap | No row in `user_skills` |

## 5. Sign-off

| Reviewer | Team | Date | Result | Changes asked for |
|---|---|---|---|---|
| Kirolos Emad | Backend 2 | | pending | |
| | Flutter 1 | | pending | |
| | Flutter 2 | | pending | |
| | Data & AI | | pending | |

## 6. Decisions made in the review

| # | Question | Decision | Date |
|---|---|---|---|
| | | | |
