# 2. Sequence diagrams

The main flows of the MVP, with their success and failure paths. Paths and error codes match [04-api-reference.md](04-api-reference.md).

1. [Register and log in](#1-register-and-log-in)
2. [Refresh an expired session](#2-refresh-an-expired-session)
3. [Upload and confirm a CV](#3-upload-and-confirm-a-cv)
4. [Career match and target](#4-career-match-and-target)
5. [Assessment](#5-assessment)
6. [Market gap](#6-market-gap)
7. [Create the roadmap](#7-create-the-roadmap)
8. [Tasks, quizzes and progress](#8-tasks-quizzes-and-progress)
9. [Chatbot](#9-chatbot)
10. [Admin deactivates a user](#10-admin-deactivates-a-user)

| Lifeline | Who |
|---|---|
| Student, Admin | The person |
| Mobile app, Dashboard | Flutter app, admin web app |
| Backend API | This design |
| Database | PostgreSQL. The backend writes user tables and reads market tables |
| CV storage | Private volume |
| AI Service | FastAPI, internal network only |
| LLM API | External. Only the AI Service calls it |

From diagram 3 on, every request carries a valid access token. The token check is shown once, in diagram 2.

## 1. Register and log in

Registering signs the student in, so the app does not call login after it.

```mermaid
sequenceDiagram
  autonumber
  actor S as Student
  participant M as Mobile app
  participant B as Backend API
  participant DB as Database

  S->>M: Fill in the form and accept the terms
  M->>B: POST /auth/register
  B->>B: Validate the fields and the password rules
  alt Invalid input
    B-->>M: 422 VALIDATION_ERROR, AUTH_WEAK_PASSWORD or AUTH_TERMS_NOT_ACCEPTED
  else Email already registered
    B->>DB: Find the email
    DB-->>B: Found
    B-->>M: 409 AUTH_EMAIL_TAKEN
  else Success
    B->>DB: Create the user, an empty profile and a refresh token
    B-->>M: 201 tokens and user, onboarding_status not_started
    M-->>S: Open onboarding
  end

  Note over S,DB: Later, on a new device
  S->>M: Email and password
  M->>B: POST /auth/login
  B->>DB: Find the user and compare the password hash
  alt Wrong email or password
    B->>DB: Count the failed login
    B-->>M: 401 AUTH_INVALID_CREDENTIALS
  else Too many failures
    B-->>M: 423 AUTH_ACCOUNT_LOCKED with retry_after_seconds
  else Account deactivated
    B-->>M: 403 AUTH_ACCOUNT_DISABLED
  else Success
    B->>DB: Save a new refresh token
    B-->>M: 200 tokens and user
    M-->>S: Resume onboarding or open home
  end
```

## 2. Refresh an expired session

The app refreshes in the background. A refresh token works once. If it is used twice, the backend treats it as stolen and ends every session of the user, so the app must run only one refresh at a time.

```mermaid
sequenceDiagram
  autonumber
  participant M as Mobile app
  participant B as Backend API
  participant DB as Database

  M->>B: GET /me/profile with the access token
  B->>B: Check signature, expiry and role
  B-->>M: 401 AUTH_TOKEN_EXPIRED
  M->>B: POST /auth/refresh with the refresh token
  B->>DB: Find the token by its hash
  alt Expired, unknown or revoked
    B-->>M: 401 AUTH_REFRESH_EXPIRED or AUTH_REFRESH_INVALID
    M->>M: Clear the tokens and open Login
  else Already used
    B->>DB: Revoke all refresh tokens of the user
    B-->>M: 401 AUTH_REFRESH_REUSED
    M->>M: Clear the tokens and open Login
  else Success
    B->>DB: Mark the old token used and save the new one
    B-->>M: 200 new token pair
    M->>B: GET /me/profile again, once
    B-->>M: 200 profile
  end
```

## 3. Upload and confirm a CV

The upload answers at once and the extraction runs in the background. Nothing reaches the profile before the student confirms. Any failure leads to manual skill entry, so a CV problem never blocks onboarding.

```mermaid
sequenceDiagram
  autonumber
  actor S as Student
  participant M as Mobile app
  participant B as Backend API
  participant FS as CV storage
  participant DB as Database
  participant A as AI Service
  participant L as LLM API

  S->>M: Choose a PDF or DOCX
  M->>B: POST /me/cv
  B->>B: Check type, signature, size, daily limit
  alt File rejected
    B-->>M: 4xx, for example 415 CV_INVALID_TYPE or 413 CV_TOO_LARGE
  else Accepted
    B->>FS: Store under a random name
    B->>DB: Create cv_uploads, status processing
    B-->>M: 202 with upload_id

    par Background job
      B->>A: POST /v1/cv/extract
      A->>A: File to text, check pages and length, redact PII
      A->>L: Extract skills, education, experience
      L-->>A: Structured JSON
      A->>A: Map to skill_id, estimate levels
      alt Extracted in time
        A-->>B: Draft with model_version
        B->>DB: Save the draft, status done
      else Not readable, too many pages, too slow or service down
        A-->>B: Error, or no answer before the deadline
        B->>DB: Status failed with the error code
      end
    and Every 2 to 3 seconds
      M->>B: GET /me/cv/upload_id/status
      B->>DB: Read the status
      B-->>M: 200 processing, done or failed
    end

    alt done
      M-->>S: Show the draft, suggested skills not pre-selected
      S->>M: Accept, edit or remove items
      M->>B: POST /me/cv/upload_id/confirm
      B->>DB: One transaction: merge into the profile, status confirmed
      B-->>M: 200 updated profile
    else failed
      M-->>S: Explain, offer to try again or add skills by hand
      S->>M: Search for a skill
      M->>B: GET /skills?q=sql
      B-->>M: 200 matching skills
      M->>B: POST /me/skills
      B-->>M: 201 skill, source manual
    end
  end
```

## 4. Career match and target

The student sets the level and the market first. The match needs those two and at least one skill. It does not need a career.

```mermaid
sequenceDiagram
  autonumber
  actor S as Student
  participant M as Mobile app
  participant B as Backend API
  participant DB as Database
  participant A as AI Service

  Note over S,DB: Step 1, at the start of onboarding
  S->>M: Choose level and market
  M->>B: PATCH /me/target with level and market
  B->>DB: Save user_targets, onboarding_status in_progress
  B-->>M: 200 target, career_id null

  Note over S,A: After the CV and the profile
  M->>B: GET /careers/match
  B->>DB: Read user_skills and user_targets
  alt No level or market, or no skills
    B-->>M: 409 TARGET_NOT_SET or PROFILE_NO_SKILLS
  else Ready
    B->>A: POST /v1/career/match with skills, level, market
    A->>DB: Read demand and career embeddings
    alt AI Service fails or is too slow
      A-->>B: Error or no answer
      B-->>M: 502, 503 or 504 with an AI_SERVICE code
      M-->>S: Offer to try again or choose from GET /careers
    else Success
      A-->>B: 3 careers with label and missing skills
      B->>B: Check the answer against the contract
      B-->>M: 200 ranked careers
    end
  end

  Note over S,DB: Step 2
  S->>M: Choose any of the 3
  M->>B: PATCH /me/target with career_id
  alt Step 1 is missing
    B-->>M: 409 TARGET_STEP_ORDER
  else Success
    B->>DB: Save career_id, mark gap report and roadmap outdated
    B-->>M: 200 target
  end
```

## 5. Assessment

The same endpoints serve the onboarding quiz and a later test of one skill. No AI call: the questions were generated and reviewed before.

```mermaid
sequenceDiagram
  autonumber
  actor S as Student
  participant M as Mobile app
  participant B as Backend API
  participant DB as Database

  opt The student skips the onboarding quiz, if the team allows it
    M->>B: POST /me/onboarding/skip-quiz
    B->>DB: onboarding_status completed
    B-->>M: 200, levels stay estimated
  end

  M->>B: POST /assessments, type onboarding or skill
  B->>DB: Read the target and reviewed questions
  alt No career, or no reviewed questions for the skill
    B-->>M: 409 TARGET_NOT_SET or 422 ASSESSMENT_SKILL_NOT_AVAILABLE
  else Ready
    B->>DB: Create assessment_attempts
    B-->>M: 201 questions without the answers
    S->>M: Answer
    M->>B: POST /assessments/assessment_id/answers
    alt Already submitted
      B-->>M: 409 ASSESSMENT_ALREADY_SUBMITTED
      M->>B: GET /assessments/assessment_id/result
      B-->>M: 200 saved result
    else First time
      B->>B: Score each skill
      B->>DB: Save answers, set measured levels, mark the gap report outdated
      B-->>M: 200 levels, answers and explanations
    end
  end
```

## 6. Market gap

The AI Service calculates the numbers in code. The LLM only writes the explanation, so the report is still useful without it.

```mermaid
sequenceDiagram
  autonumber
  participant M as Mobile app
  participant B as Backend API
  participant DB as Database
  participant A as AI Service
  participant L as LLM API

  M->>B: POST /me/gap
  B->>DB: Read user_skills and user_targets
  alt Target not complete or no skills
    B-->>M: 409 TARGET_NOT_SET or PROFILE_NO_SKILLS
  else Ready
    B->>A: POST /v1/gap/analyze with skill levels and target
    A->>DB: Read skill_demand
    alt No market data for this career
      A-->>B: No-data error
      B-->>M: 503 MARKET_DATA_UNAVAILABLE
    else AI Service fails or is too slow
      A-->>B: Error or no answer
      B-->>M: 502, 503 or 504 with an AI_SERVICE code
    else The LLM fails
      A->>A: Status, distance and priority, in code
      A->>L: Write a short explanation
      L--xA: Error
      A-->>B: Numbers, explanation null
      B->>DB: Save gap_reports and gap_items
      B-->>M: 201 report without explanation
    else Success
      A->>A: Status, distance and priority, in code
      A->>L: Write a short explanation
      L-->>A: Explanation
      A-->>B: Full report
      B->>DB: Save gap_reports and gap_items
      B-->>M: 201 report
    end
  end
  M->>B: GET /market/trends
  B->>DB: Read skill_demand
  B-->>M: 200 trends
```

## 7. Create the roadmap

The AI Service chooses the skills, resources and hours. The backend turns the hours into weeks and daily tasks, in code.

```mermaid
sequenceDiagram
  autonumber
  actor S as Student
  participant M as Mobile app
  participant B as Backend API
  participant DB as Database
  participant A as AI Service

  S->>M: Hours per day and days per week
  M->>B: POST /me/roadmap
  B->>DB: Read the latest gap report and the active roadmap
  alt No gap report, or it is outdated
    B-->>M: 404 GAP_REPORT_NOT_FOUND or 409 GAP_REPORT_OUTDATED
  else Active roadmap and replace is not true
    B-->>M: 409 ROADMAP_ALREADY_EXISTS
    M-->>S: Ask before replacing the plan
  else Nothing to learn
    B-->>M: 409 ROADMAP_NO_GAPS
  else Ready
    B->>A: POST /v1/roadmap/generate with the gap skills
    alt AI Service fails or is too slow
      A-->>B: Error or no answer
      B-->>M: 502, 503 or 504 with an AI_SERVICE code
      Note over B,DB: The old roadmap stays active
    else Success
      A-->>B: Ordered skills with resources and hours
      B->>B: Check the answer, then split hours into weeks, days and tasks
      B->>DB: One transaction: save the plan, archive the old one
      B-->>M: 201 roadmap
    end
  end
```

## 8. Tasks, quizzes and progress

Rules only, no AI call. Completing a task twice counts once.

```mermaid
sequenceDiagram
  autonumber
  participant M as Mobile app
  participant B as Backend API
  participant DB as Database

  M->>B: POST /tasks/task_id/complete
  B->>DB: Find the task in the student's roadmap
  alt Not found or not theirs
    B-->>M: 404 NOT_FOUND
  else It is a quiz task
    B-->>M: 409 TASK_REQUIRES_QUIZ
  else Already done
    B-->>M: 200 same result, nothing counted again
  else Success
    B->>DB: Task done, add a progress event
    B->>B: Behind schedule?
    opt Behind
      B->>DB: Spread the remaining tasks over the remaining weeks
    end
    B-->>M: 200 progress_percent and replanned
  end

  M->>B: GET /quizzes/quiz_id
  B-->>M: 200 questions without the answers
  M->>B: POST /quizzes/quiz_id/submit
  B->>B: Score the answers
  B->>DB: Save the attempt, complete the quiz task
  opt Score under 60 percent
    B->>B: Suggest a review of this lesson
  end
  opt All quizzes of the module passed
    B->>DB: Raise the skill level
  end
  B-->>M: 200 score, explanations, review_suggested
  M->>B: GET /me/progress
  B-->>M: 200 progress and review suggestions
```

## 9. Chatbot

The reply comes in one piece. `client_message_id` protects against sending the same message twice after a network problem.

```mermaid
sequenceDiagram
  autonumber
  actor S as Student
  participant M as Mobile app
  participant B as Backend API
  participant DB as Database
  participant A as AI Service
  participant L as LLM API

  M->>B: POST /chat/sessions
  B->>DB: Create chat_sessions
  B-->>M: 201 session_id
  S->>M: Ask in Arabic or English
  M->>B: POST /chat/sessions/session_id/messages
  B->>DB: Look for client_message_id and count today's messages
  alt Same client_message_id was already answered
    B-->>M: 200 saved reply
  else Daily limit reached
    B-->>M: 429 CHAT_DAILY_LIMIT with resets_at
  else Allowed
    B->>DB: Read the recent messages
    B->>A: POST /v1/chat with user id, history, text, language
    A->>L: Router: up to 2 intents and a search query
    L-->>A: Intents
    A->>DB: Allowed views and knowledge base
    A->>L: One answer from the retrieved data
    L-->>A: Answer
    alt Budget used up
      A-->>B: Budget error
      B-->>M: 503 CHAT_UNAVAILABLE
    else AI Service fails or is too slow
      A-->>B: Error or no answer
      B-->>M: 502, 503 or 504 with an AI_SERVICE code
    else No data for this question
      A-->>B: Reply with no_data true
      B->>DB: Save both messages
      B-->>M: 200 reply that says there is no data
    else Success
      A-->>B: Reply, sources, quick replies
      B->>DB: Save both messages
      B-->>M: 200 reply and remaining_today
    end
  end
```

## 10. Admin deactivates a user

```mermaid
sequenceDiagram
  autonumber
  actor AD as Admin
  participant D as Dashboard
  participant B as Backend API
  participant DB as Database

  D->>B: GET /admin/users
  B->>B: Check the role in the token
  alt Not an admin
    B-->>D: 403 FORBIDDEN
  else Admin
    B->>DB: Read user summaries
    B-->>D: 200 page of users
    AD->>D: Deactivate a user
    D->>B: PATCH /admin/users/user_id
    alt Their own account
      B-->>D: 409 ROLE_SELF_ACTION
    else Success
      B->>DB: account_status deactivated, revoke the refresh tokens
      B-->>D: 200 updated user
      Note over B: The user's next request gets 403 AUTH_ACCOUNT_DISABLED
    end
  end
```
