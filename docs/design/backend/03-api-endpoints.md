<!-- Generated from openapi.yaml by tools/build_docs.py. Edit openapi.yaml, not this file. -->

# 3. API endpoints

65 endpoints, grouped by module. Details of each one are in [04-api-reference.md](04-api-reference.md).

- **Works with** says whether the endpoint uses the database only, or also calls the AI Service.
- **New** marks an endpoint that [ARCHITECTURE.md section 8.1](../../../ARCHITECTURE.md#81-backend-public-api-flutter-and-dashboard) does not list. The reason is in [06-contract-review.md](06-contract-review.md#1-differences-from-architecturemd).
- `*` marks a table that is not in the ERD of ARCHITECTURE.md section 5 yet.

## Auth

| Method | Path | Purpose | Role | Works with | Tables | Requirement | New |
|---|---|---|---|---|---|---|---|
| POST | [`/auth/register`](04-api-reference.md#post-authregister) | Create a student account | Guest | DB | `users`, `profiles`, `refresh_tokens*` | AUTH-01 |  |
| POST | [`/auth/login`](04-api-reference.md#post-authlogin) | Sign in | Guest | DB | `users`, `refresh_tokens*` | AUTH-02 |  |
| POST | [`/auth/refresh`](04-api-reference.md#post-authrefresh) | Get new tokens | Guest | DB | `users`, `refresh_tokens*` | AUTH-03 |  |
| POST | [`/auth/logout`](04-api-reference.md#post-authlogout) | Sign out | Student, Admin | DB | `refresh_tokens*` | AUTH-04 |  |
| DELETE | [`/me`](04-api-reference.md#delete-me) | Delete the account and all data | Student, Admin | DB | `users`, all tables with user_id, CV storage | AUTH-05 |  |

## Profile

| Method | Path | Purpose | Role | Works with | Tables | Requirement | New |
|---|---|---|---|---|---|---|---|
| GET | [`/me/profile`](04-api-reference.md#get-meprofile) | Get my full profile | Student | DB | `profiles`, `education`, `experience`, `projects`, `user_skills`, `user_interests*`, `user_targets` | PRF-01 |  |
| PATCH | [`/me/profile`](04-api-reference.md#patch-meprofile) | Edit basic information | Student | DB | `profiles` | PRF-02 |  |
| GET | [`/me/education`](04-api-reference.md#get-meeducation) | List my education | Student | DB | `education` | PRF-03 |  |
| POST | [`/me/education`](04-api-reference.md#post-meeducation) | Add an education entry | Student | DB | `education` | PRF-03 |  |
| PUT | [`/me/education/{education_id}`](04-api-reference.md#put-meeducationeducation_id) | Replace an education entry | Student | DB | `education` | PRF-03 |  |
| DELETE | [`/me/education/{education_id}`](04-api-reference.md#delete-meeducationeducation_id) | Delete an education entry | Student | DB | `education` | PRF-03 |  |
| GET | [`/me/experience`](04-api-reference.md#get-meexperience) | List my experience | Student | DB | `experience` | PRF-04 |  |
| POST | [`/me/experience`](04-api-reference.md#post-meexperience) | Add an experience entry | Student | DB | `experience` | PRF-04 |  |
| PUT | [`/me/experience/{experience_id}`](04-api-reference.md#put-meexperienceexperience_id) | Replace an experience entry | Student | DB | `experience` | PRF-04 |  |
| DELETE | [`/me/experience/{experience_id}`](04-api-reference.md#delete-meexperienceexperience_id) | Delete an experience entry | Student | DB | `experience` | PRF-04 |  |
| GET | [`/me/projects`](04-api-reference.md#get-meprojects) | List my projects | Student | DB | `projects` | PRF-05 |  |
| POST | [`/me/projects`](04-api-reference.md#post-meprojects) | Add a project | Student | DB | `projects` | PRF-05 |  |
| PUT | [`/me/projects/{project_id}`](04-api-reference.md#put-meprojectsproject_id) | Replace a project | Student | DB | `projects` | PRF-05 |  |
| DELETE | [`/me/projects/{project_id}`](04-api-reference.md#delete-meprojectsproject_id) | Delete a project | Student | DB | `projects` | PRF-05 |  |
| GET | [`/interests`](04-api-reference.md#get-interests) | List the interests to choose from | Student | DB | `interests*` | PRF-07 | yes |
| GET | [`/me/interests`](04-api-reference.md#get-meinterests) | List my interests | Student | DB | `user_interests*` | PRF-07 |  |
| PUT | [`/me/interests`](04-api-reference.md#put-meinterests) | Replace my interests | Student | DB | `user_interests*` | PRF-07 |  |
| GET | [`/me/target`](04-api-reference.md#get-metarget) | Get my career target | Student | DB | `user_targets` | PRF-08 | yes |
| PATCH | [`/me/target`](04-api-reference.md#patch-metarget) | Set my career target | Student | DB | `user_targets`, `users` | PRF-08, CD-FR-003 |  |

## Skills

| Method | Path | Purpose | Role | Works with | Tables | Requirement | New |
|---|---|---|---|---|---|---|---|
| GET | [`/skills`](04-api-reference.md#get-skills) | Search the skill taxonomy | Student, Admin | DB | `skills`, `skill_aliases` | PRF-06 | yes |
| GET | [`/me/skills`](04-api-reference.md#get-meskills) | List my skills | Student | DB | `user_skills`, `skills` | PRF-06 |  |
| POST | [`/me/skills`](04-api-reference.md#post-meskills) | Add a skill | Student | DB | `user_skills`, `skills` | PRF-06 | yes |
| PATCH | [`/me/skills/{skill_id}`](04-api-reference.md#patch-meskillsskill_id) | Change the level of a skill | Student | DB | `user_skills` | PRF-06 | yes |
| DELETE | [`/me/skills/{skill_id}`](04-api-reference.md#delete-meskillsskill_id) | Remove a skill | Student | DB | `user_skills` | PRF-06 | yes |

## CV

| Method | Path | Purpose | Role | Works with | Tables | Requirement | New |
|---|---|---|---|---|---|---|---|
| POST | [`/me/cv`](04-api-reference.md#post-mecv) | Upload a CV | Student | DB + AI: `POST /v1/cv/extract` (in the background) | `cv_uploads`, CV storage | CV-01 |  |
| GET | [`/me/cv`](04-api-reference.md#get-mecv) | Get my CV details | Student | DB | `cv_uploads` | CV-04 | yes |
| DELETE | [`/me/cv`](04-api-reference.md#delete-mecv) | Delete my CV file | Student | DB | `cv_uploads`, CV storage | CV-04 | yes |
| GET | [`/me/cv/{upload_id}/status`](04-api-reference.md#get-mecvupload_idstatus) | Get the processing status | Student | DB | `cv_uploads` | CV-02 |  |
| POST | [`/me/cv/{upload_id}/confirm`](04-api-reference.md#post-mecvupload_idconfirm) | Save the reviewed draft | Student | DB | `cv_uploads`, `user_skills`, `education`, `experience`, `projects` | CV-03 | yes |
| GET | [`/files/cv/{download_token}`](04-api-reference.md#get-filescvdownload_token) | Download the CV file | Student | DB | `cv_uploads`, CV storage | CV-04 | yes |

## Careers

| Method | Path | Purpose | Role | Works with | Tables | Requirement | New |
|---|---|---|---|---|---|---|---|
| GET | [`/careers`](04-api-reference.md#get-careers) | List the 3 careers | Student | DB | `careers` | CD-FR-001 |  |
| GET | [`/careers/match`](04-api-reference.md#get-careersmatch) | Rank the 3 careers for me | Student | DB + AI: `POST /v1/career/match` | `user_skills`, `user_targets` | CD-FR-002, CD-FR-004 |  |

## Assessment

| Method | Path | Purpose | Role | Works with | Tables | Requirement | New |
|---|---|---|---|---|---|---|---|
| POST | [`/assessments`](04-api-reference.md#post-assessments) | Start an assessment | Student | DB | `assessment_attempts`, `questions`, `career_skills`, `user_targets` | MVP module 3 |  |
| POST | [`/assessments/{assessment_id}/answers`](04-api-reference.md#post-assessmentsassessment_idanswers) | Submit all answers | Student | DB | `assessment_attempts`, `attempt_answers`, `user_skills`, `users` | MVP module 3 |  |
| GET | [`/assessments/{assessment_id}/result`](04-api-reference.md#get-assessmentsassessment_idresult) | Get the result again | Student | DB | `assessment_attempts`, `attempt_answers` | MVP module 3 |  |
| POST | [`/me/onboarding/skip-quiz`](04-api-reference.md#post-meonboardingskip-quiz) | Skip the onboarding quiz | Student | DB | `users` | SRS section 10 | yes |

## Gap and Market

| Method | Path | Purpose | Role | Works with | Tables | Requirement | New |
|---|---|---|---|---|---|---|---|
| POST | [`/me/gap`](04-api-reference.md#post-megap) | Create my gap report | Student | DB + AI: `POST /v1/gap/analyze` | `user_skills`, `user_targets`, `gap_reports`, `gap_items` | MGA-FR-001 to 005 |  |
| GET | [`/me/gap`](04-api-reference.md#get-megap) | Get my latest gap report | Student | DB | `gap_reports`, `gap_items` | MGA-FR-001 |  |
| GET | [`/market/trends`](04-api-reference.md#get-markettrends) | Get skill demand trends | Student | DB | `skill_demand`, `skills` | MVP module 4 |  |
| GET | [`/market/jobs`](04-api-reference.md#get-marketjobs) | Browse jobs (optional) | Student | DB | `jobs`, `job_skills`, `user_skills` | MVP module 13 |  |

## Roadmap

| Method | Path | Purpose | Role | Works with | Tables | Requirement | New |
|---|---|---|---|---|---|---|---|
| POST | [`/me/roadmap`](04-api-reference.md#post-meroadmap) | Create my roadmap | Student | DB + AI: `POST /v1/roadmap/generate` | `gap_reports`, `gap_items`, `roadmaps`, `plan_weeks`, `plan_modules`, `plan_lessons`, `daily_tasks` | LR-FR-001 to 006 |  |
| GET | [`/me/roadmap`](04-api-reference.md#get-meroadmap) | Get my active roadmap | Student | DB | `roadmaps`, `plan_weeks`, `plan_modules`, `plan_lessons`, `daily_tasks` | LR-FR-006 |  |
| GET | [`/me/plan/week/{week}`](04-api-reference.md#get-meplanweekweek) | Get one week of the plan | Student | DB | `plan_weeks`, `plan_modules`, `plan_lessons`, `daily_tasks` | LR-FR-004 |  |
| POST | [`/tasks/{task_id}/complete`](04-api-reference.md#post-taskstask_idcomplete) | Mark a task as done | Student | DB | `daily_tasks`, `progress_events` | PT-FR-001, PT-FR-003, PT-FR-007 |  |
| GET | [`/quizzes/{quiz_id}`](04-api-reference.md#get-quizzesquiz_id) | Get the questions of a quiz | Student | DB | `quizzes*`, `questions` | PT-FR-002 | yes |
| POST | [`/quizzes/{quiz_id}/submit`](04-api-reference.md#post-quizzesquiz_idsubmit) | Submit a quiz | Student | DB | `quiz_attempts*`, `daily_tasks`, `progress_events`, `user_skills` | PT-FR-002, PT-FR-005, PT-FR-006 |  |

## Progress

| Method | Path | Purpose | Role | Works with | Tables | Requirement | New |
|---|---|---|---|---|---|---|---|
| GET | [`/me/progress`](04-api-reference.md#get-meprogress) | Get my progress | Student | DB | `roadmaps`, `daily_tasks`, `progress_events`, `quiz_attempts*`, `user_skills` | PT-FR-004 to 008 |  |

## Chat

| Method | Path | Purpose | Role | Works with | Tables | Requirement | New |
|---|---|---|---|---|---|---|---|
| POST | [`/chat/sessions`](04-api-reference.md#post-chatsessions) | Start a chat session | Student | DB | `chat_sessions` | MVP module 9 |  |
| GET | [`/chat/sessions`](04-api-reference.md#get-chatsessions) | List my chat sessions | Student | DB | `chat_sessions` | MVP module 9 | yes |
| GET | [`/chat/sessions/{session_id}`](04-api-reference.md#get-chatsessionssession_id) | Get a session with its messages | Student | DB | `chat_sessions`, `chat_messages` | MVP module 9 |  |
| POST | [`/chat/sessions/{session_id}/messages`](04-api-reference.md#post-chatsessionssession_idmessages) | Send a message | Student | DB + AI: `POST /v1/chat` | `chat_messages`, `chat_sessions` | MVP module 9 |  |

## Admin

| Method | Path | Purpose | Role | Works with | Tables | Requirement | New |
|---|---|---|---|---|---|---|---|
| GET | [`/admin/users`](04-api-reference.md#get-adminusers) | List users | Admin | DB | `users`, `profiles` | ROLE-03 | yes |
| PATCH | [`/admin/users/{user_id}`](04-api-reference.md#patch-adminusersuser_id) | Deactivate or reactivate a user | Admin | DB | `users`, `refresh_tokens*` | ROLE-03 | yes |
| GET | [`/admin/analytics/users`](04-api-reference.md#get-adminanalyticsusers) | User analytics | Admin | DB | `users` | MVP module 11 |  |
| GET | [`/admin/analytics/learning`](04-api-reference.md#get-adminanalyticslearning) | Learning analytics | Admin | DB | `roadmaps`, `daily_tasks`, `progress_events` | MVP module 11 |  |
| GET | [`/admin/analytics/skill-demand`](04-api-reference.md#get-adminanalyticsskill-demand) | Skill demand | Admin | DB | `skill_demand`, `skills` | MVP module 11 |  |
| GET | [`/admin/analytics/market-trends`](04-api-reference.md#get-adminanalyticsmarket-trends) | Market trends | Admin | DB | `skill_demand`, `skills` | MVP module 11 |  |
| GET | [`/admin/analytics/system`](04-api-reference.md#get-adminanalyticssystem) | System health and AI usage | Admin | DB | `ai_call_logs`, request metrics (Q-23) | MVP module 11 |  |
| GET | [`/admin/analytics/model-metrics`](04-api-reference.md#get-adminanalyticsmodel-metrics) | Model quality metrics | Admin | DB | ml/eval results (Q-23) | MVP module 11 |  |

## System

| Method | Path | Purpose | Role | Works with | Tables | Requirement | New |
|---|---|---|---|---|---|---|---|
| GET | [`/health`](04-api-reference.md#get-health) | Health check | Guest | DB | - | - | yes |
