# 5. Error handling and validation

## One shape for every error

Every response with status 400 or higher has this body, including errors from the framework or the proxy:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Some fields are not valid.",
    "details": {
      "fields": [
        { "field": "graduation_year", "rule": "range", "message": "Must be between 2016 and 2032." },
        { "field": "education[0].end_date", "rule": "after_start", "message": "Must be on or after start_date." }
      ]
    },
    "request_id": "req_01JFABC"
  }
}
```

| Field | Meaning |
|---|---|
| `code` | Stable. The app uses it to choose the localized text. It never changes once it is agreed |
| `message` | Short English text for developers. The app does not show it to the student |
| `details` | Extra data for this code, or `{}` |
| `request_id` | The same id as in the `X-Request-Id` header and in the logs |

`details.fields` lists **every** invalid field, not only the first one. `rule` is one of `required`, `type`, `format`, `length`, `range`, `enum`, `unknown_field`, `after_start`, `must_be_true`, `not_allowed`.

## Which HTTP status

| Status | Use |
|---|---|
| 200, 201, 202, 204 | Success, created, accepted for background work, done with no body |
| 400 | The body cannot be read at all |
| 401 | The backend does not know who is calling |
| 403 | It knows, and the answer is no |
| 404 | The record does not exist, **or** belongs to another user. Both look the same, so ids cannot be guessed |
| 409 | The request is fine but does not fit the current state |
| 410 | It existed and expired |
| 413, 415 | The file is too large, or has the wrong type |
| 422 | The body was read, and a value breaks a rule |
| 423 | The account is locked for a while |
| 429 | Too many requests, or a daily limit |
| 500 | A bug or a failure in the backend |
| 502, 503, 504 | The AI Service gave a wrong answer, is down, or is too slow |

## Order of checks

The first check that fails gives the answer:

1. Rate limit → 429
2. Token → 401
3. Account status and role → 403
4. Body can be read → 400
5. Field rules → 422
6. The record exists and belongs to the caller → 404
7. State rules → 409 or 410
8. The AI Service call → 502, 503 or 504

## All error codes

<!-- error-table:start -->
| HTTP | Code | When | What the app does |
|---|---|---|---|
| 400 | `MALFORMED_REQUEST` | The body is not valid JSON or not valid multipart | Bug in the client. Show a general error |
| 401 | `AUTH_INVALID_CREDENTIALS` | Wrong email or password. Same message for both | Show one message. Do not say which one is wrong |
| 401 | `AUTH_REFRESH_EXPIRED` | The refresh token expired | Go to Login |
| 401 | `AUTH_REFRESH_INVALID` | The refresh token is unknown or revoked | Go to Login |
| 401 | `AUTH_REFRESH_REUSED` | The refresh token was already used. All sessions are revoked | Go to Login |
| 401 | `AUTH_TOKEN_EXPIRED` | The access token expired | Call `POST /auth/refresh`, then retry once |
| 401 | `AUTH_TOKEN_INVALID` | The access token is not valid | Go to Login |
| 401 | `AUTH_TOKEN_MISSING` | No access token was sent | Go to Login |
| 403 | `AUTH_ACCOUNT_DISABLED` | An Admin deactivated the account | Sign out and explain |
| 403 | `CV_LINK_EXPIRED` | The download link expired | Call `GET /me/cv` for a new link |
| 403 | `FORBIDDEN` | The role may not use this endpoint | Show a general error |
| 404 | `CV_NOT_FOUND` | The upload does not exist or belongs to another student | Go to CV upload |
| 404 | `GAP_REPORT_NOT_FOUND` | The student has no gap report yet | Offer to create one |
| 404 | `NOT_FOUND` | The record does not exist or belongs to another user | Show "not found" and reload the list |
| 404 | `PROFILE_NOT_FOUND` | The profile is missing. Should not happen; logged as a server error | Show a general error |
| 404 | `ROADMAP_NOT_FOUND` | The student has no roadmap yet | Offer to create one |
| 409 | `ASSESSMENT_ALREADY_SUBMITTED` | The answers were already submitted | Open the result |
| 409 | `ASSESSMENT_NOT_SUBMITTED` | The answers were not submitted yet | Go back to the questions |
| 409 | `AUTH_EMAIL_TAKEN` | The email is already registered | Suggest Login |
| 409 | `CV_ALREADY_PROCESSING` | Another CV of this student is still processing | Keep polling the current one |
| 409 | `CV_DRAFT_ALREADY_CONFIRMED` | The draft was already confirmed | Open the profile |
| 409 | `CV_DRAFT_NOT_READY` | Processing is not finished, or it failed | Go back to the status screen |
| 409 | `GAP_REPORT_OUTDATED` | Skills or target changed after the report | Call `POST /me/gap`, then retry |
| 409 | `ONBOARDING_STEP_REQUIRED` | An earlier onboarding step is missing. `details.missing` lists them | Go to the first missing step |
| 409 | `PROFILE_NO_SKILLS` | The student has no saved skills yet | Go to CV upload or manual skills |
| 409 | `ROADMAP_ALREADY_EXISTS` | There is an active roadmap and `replace` is not `true` | Ask the student to confirm, then send `replace: true` |
| 409 | `ROADMAP_NO_GAPS` | Every Top 10 skill is already strong | Congratulate. No roadmap is needed |
| 409 | `ROLE_LAST_ADMIN` | The last Admin account cannot be deleted | Explain |
| 409 | `ROLE_SELF_ACTION` | An Admin cannot deactivate their own account | Explain |
| 409 | `SKILL_DUPLICATE` | The skill is already in the student's list | Offer to edit its level |
| 409 | `SKILL_LEVEL_MEASURED` | The level was measured by an assessment, so it cannot be changed by hand | Offer to retake the assessment |
| 409 | `TARGET_NOT_SET` | The target is not complete. `details.missing` lists the fields | Go to the target screen |
| 409 | `TARGET_STEP_ORDER` | The career was sent before the level and market were set | Go back to step 1 |
| 409 | `TASK_REQUIRES_QUIZ` | A quiz task is completed by submitting its quiz | Open the quiz |
| 410 | `CV_DRAFT_EXPIRED` | The draft is older than 7 days | Ask to upload again |
| 413 | `CV_TOO_LARGE` | The file is larger than 5 MB | Ask for a smaller file |
| 415 | `CV_INVALID_TYPE` | The file is not a PDF or DOCX | Ask for another file |
| 422 | `ASSESSMENT_SKILL_NOT_AVAILABLE` | The skill is not in the career's Top 10, or has no reviewed questions | Hide the test button for this skill |
| 422 | `AUTH_TERMS_NOT_ACCEPTED` | `accept_terms` is not `true` | Ask for consent |
| 422 | `AUTH_WEAK_PASSWORD` | The password does not meet the rules | Show the password rules |
| 422 | `CV_ENCRYPTED` | The file is password-protected | Ask for a file without a password |
| 422 | `CV_UNREADABLE` | The file is empty or corrupted | Ask for another file |
| 422 | `PROFILE_LIMIT_REACHED` | The list is full. `details.limit` is set | Say what the limit is |
| 422 | `SKILL_NOT_FOUND` | A `skill_id` is not in the taxonomy. `details.skill_ids` lists them | Ask to pick from the search |
| 422 | `TARGET_INVALID_CAREER` | The career is not one of the 3 supported | Show the 3 careers |
| 422 | `TARGET_INVALID_LEVEL` | The level is not `internship` or `junior` | Show the 2 levels |
| 422 | `TARGET_MARKET_NOT_SUPPORTED` | The market is not `egypt`, `remote` or `both` | Show the 3 options |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits | Show the message next to each field in `details.fields` |
| 423 | `AUTH_ACCOUNT_LOCKED` | Too many failed logins. `details.retry_after_seconds` is set | Show when to try again |
| 429 | `CHAT_DAILY_LIMIT` | The daily message limit is reached (about 30) | Say when it resets |
| 429 | `CV_UPLOAD_LIMIT` | The daily upload limit is reached | Offer manual entry |
| 429 | `RATE_LIMITED` | Too many requests. The `Retry-After` header says how long to wait | Wait, then retry |
| 500 | `CV_STORAGE_FAILED` | The file could not be stored | Offer to try again |
| 500 | `INTERNAL_ERROR` | Unexpected server error | Show a general error with `request_id` |
| 502 | `AI_SERVICE_BAD_RESPONSE` | The AI Service answer does not match its contract. Nothing was saved | Show a general error |
| 503 | `AI_SERVICE_UNAVAILABLE` | The AI Service or the LLM is down after its retries | Offer to try again later |
| 503 | `CHAT_UNAVAILABLE` | The monthly LLM budget is used up | Say the chatbot is not available right now |
| 503 | `MARKET_DATA_UNAVAILABLE` | There is no market data for this career yet | Show an empty state |
| 504 | `AI_SERVICE_TIMEOUT` | The AI Service did not answer in time | Offer to try again |
<!-- error-table:end -->

These codes appear in `error.code` **inside a 200 response** of `GET /me/cv/{upload_id}/status`, because the request for the status worked. `AI_SERVICE_UNAVAILABLE` can appear there too.

| Code | When | `can_retry` |
|---|---|---|
| `CV_NOT_PARSEABLE` | Less than 200 characters of text, for example a scanned PDF | `false`: another file is needed |
| `CV_TOO_MANY_PAGES` | More than 5 pages | `false`: another file is needed |
| `CV_TIMEOUT` | Processing passed 30 seconds | `true` |
| `AI_SERVICE_UNAVAILABLE` | The AI Service or the LLM is down after its single retry | `true` |

## Validation rules

Types, lengths and allowed values are in the field tables of [04-api-reference.md](04-api-reference.md). The rules below cannot be written there.

### Every request

- Text is trimmed before it is checked. Text that is empty after trimming counts as missing.
- A field that is not in the contract is rejected with rule `unknown_field`.
- Ids in the path must be valid UUIDs. A malformed id returns 404, the same as an unknown one.
- `limit` is from 1 to 100. A `cursor` that the backend did not issue is a `VALIDATION_ERROR`.

### By request

| Request | Rule | Error |
|---|---|---|
| `POST /auth/register` | `email` is compared in lower case and must be unique | `AUTH_EMAIL_TAKEN` |
| | `password` has 8 to 64 characters, one letter and one number | `AUTH_WEAK_PASSWORD` |
| | `accept_terms` is `true` | `AUTH_TERMS_NOT_ACCEPTED` |
| `DELETE /me` | `confirm` is `true` | `VALIDATION_ERROR` |
| `PATCH /me/profile` | At least one field | `VALIDATION_ERROR` |
| | `graduation_year` is from current year - 10 to current year + 6 | `VALIDATION_ERROR` |
| | `full_name`, `academic_status` and `preferred_language` cannot be set to `null` | `VALIDATION_ERROR` |
| Education, experience | `end_date` is on or after `start_date` | `VALIDATION_ERROR` |
| | Experience with `is_current: true` has no `end_date`. Education may have an expected one | `VALIDATION_ERROR` |
| | Without `is_current: true`, `end_date` is required | `VALIDATION_ERROR` |
| Experience, projects | Every `skill_id` is in the taxonomy. Repeated ids are saved once | `SKILL_NOT_FOUND` |
| Lists | Education 10, experience 20, projects 20, skills 100, interests 10 | `PROFILE_LIMIT_REACHED` |
| `POST /me/skills` | The skill is not in the list yet | `SKILL_DUPLICATE` |
| `PATCH /me/skills/{skill_id}` | The level is still estimated | `SKILL_LEVEL_MEASURED` |
| `PATCH /me/target` | At least one field | `VALIDATION_ERROR` |
| | A value outside the allowed list has its own code, not `VALIDATION_ERROR` | `TARGET_INVALID_CAREER`, `TARGET_INVALID_LEVEL`, `TARGET_MARKET_NOT_SUPPORTED` |
| | `career_id` needs a level and a market, already saved or in the same request | `TARGET_STEP_ORDER` |
| `POST /me/cv` | Extension, content type and file signature agree: `%PDF` for PDF, ZIP with Word content for DOCX | `CV_INVALID_TYPE` |
| | Size is checked while reading. Reading stops after 5 MB | `CV_TOO_LARGE` |
| `POST /me/cv/{upload_id}/confirm` | No skill appears twice | `VALIDATION_ERROR` |
| | The limits above apply to the lists after merging | `PROFILE_LIMIT_REACHED` |
| `POST /assessments` | `skill_id` is sent if, and only if, `type` is `skill` | `VALIDATION_ERROR` |
| Assessment and quiz answers | Exactly one entry for each question, and each option belongs to its question | `VALIDATION_ERROR` |
| `POST /me/roadmap` | `hours_per_day` in steps of 0.5 | `VALIDATION_ERROR` |
| Dashboard date ranges | `from` is on or before `to`, one year at most | `VALIDATION_ERROR` |

If any part of a request fails, nothing is saved.

## Failures of the AI Service

- The backend sets a time limit on every AI call. The proposed values are in [06-contract-review.md](06-contract-review.md#2-ai-service-what-the-backend-sends-and-expects).
- **The AI Service retries the LLM. The backend does not retry the AI Service**, so retries do not multiply.
- The backend checks every AI answer against the contract before it saves anything: required fields, known `skill_id` and `career_id`, numbers in range. A wrong answer is `AI_SERVICE_BAD_RESPONSE`.
- Internal messages of the AI Service never reach the app.
- A failed call changes nothing: the previous gap report or roadmap stays as it was.

## Safe to repeat

A mobile network can lose a response after the work is done, so the app may send a request again.

| Request | When it is sent again |
|---|---|
| `PUT`, `PATCH`, `POST /auth/logout`, `POST /tasks/{task_id}/complete`, `POST /me/onboarding/skip-quiz` | Same result |
| `DELETE` of one entry | 404. The app treats it as done |
| `POST /chat/sessions/{session_id}/messages` | The same `client_message_id` returns the saved reply |
| `POST /assessments/{assessment_id}/answers` | 409. The app reads the saved result |
| `POST /me/cv/{upload_id}/confirm` | 409. The app opens the profile |
| `POST /me/roadmap` | 409, unless `replace` is `true` |
| `POST /auth/refresh` | **Not safe.** The old token counts as reused and every session ends. The app opens Login |

## Logging without private data

Each request writes one line of JSON:

```json
{ "time": "2026-12-23T10:15:00Z", "level": "warn", "service": "backend", "request_id": "req_01JFABC", "user_id": "7c1f3a52-0b1e-4c57-9a55-2f6f0c1d8e10", "method": "POST", "route": "/me/cv", "status": 415, "error_code": "CV_INVALID_TYPE", "duration_ms": 38 }
```

- `route` is the pattern, `/tasks/{task_id}/complete`, without real ids or the query string.
- `request_id` is also sent to the AI Service, so one id follows a request through both services.
- 4xx is logged as `warn`, 5xx as `error` with the stack trace. The stack trace is never in the response.

**Never in the logs:** passwords, tokens, the `Authorization` header, request and response bodies, email, phone, CV text or file names, chat messages, download links, and the values of invalid fields. For a `VALIDATION_ERROR`, only the field names and rules are logged.
