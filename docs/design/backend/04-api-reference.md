<!-- Generated from openapi.yaml by tools/build_docs.py. Edit openapi.yaml, not this file. -->

# 4. API reference

How to call every endpoint, with its request, response and errors. The machine-readable version is [openapi.yaml](openapi.yaml).

## Conventions

- **Format:** JSON in UTF-8, `snake_case` names. Only the CV upload uses `multipart/form-data`.
- **Request headers:** `Content-Type: application/json` when there is a body. `Authorization: Bearer <access_token>` on every endpoint whose role is not Guest.
- **Response headers:** `X-Request-Id` on every response. `Retry-After` (seconds) on 429.
- **Dates:** ISO 8601 in UTC, for example `2026-12-23T10:15:00Z`. Month fields use `YYYY-MM`.
- **Null and missing:** a response always has every field. An empty value is `null`, never a missing field.
- **Unknown fields** in a request are a `VALIDATION_ERROR`.
- **Lists that can grow** use `?limit=&cursor=` and return `next_cursor`, which is `null` on the last page.
- **Skills** are always sent as `skill_id`, never as free text.

### Errors every endpoint can return

The tables under each endpoint do not repeat these.

| HTTP | Code | When |
|---|---|---|
| 401 | `AUTH_TOKEN_MISSING` | No access token was sent |
| 401 | `AUTH_TOKEN_EXPIRED` | The access token expired |
| 401 | `AUTH_TOKEN_INVALID` | The access token is not valid |
| 403 | `AUTH_ACCOUNT_DISABLED` | An Admin deactivated the account |
| 403 | `FORBIDDEN` | The role may not use this endpoint |
| 400 | `MALFORMED_REQUEST` | The body is not valid JSON or not valid multipart |
| 429 | `RATE_LIMITED` | Too many requests. The `Retry-After` header says how long to wait |
| 500 | `INTERNAL_ERROR` | Unexpected server error |

Guest endpoints never return the `AUTH_TOKEN_*` codes. The error body is described in [05-errors-and-validation.md](05-errors-and-validation.md).

## Contents

- [Auth](#auth)
- [Profile](#profile)
- [Skills](#skills)
- [CV](#cv)
- [Careers](#careers)
- [Assessment](#assessment)
- [Gap and Market](#gap-and-market)
- [Roadmap](#roadmap)
- [Progress](#progress)
- [Chat](#chat)
- [Admin](#admin)
- [System](#system)
- [Shared objects](#shared-objects)

## Auth

### POST /auth/register

**Create a student account.** Creates the account and an empty profile, and signs the student in.

Role: **Guest** · Used by: Mobile · Works with: DB

- Email is trimmed and stored in lower case.
- The role is always `student`; the client cannot send one.
- The time of consent is stored.

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `full_name` | string | yes | 2-100 characters |
| `email` | email | yes | up to 254 characters |
| `password` | string | yes | 8 to 64 characters, at least one letter and one number. 8-64 characters |
| `accept_terms` | boolean | yes | Must be `true`: privacy policy and consent to process the CV |
| `preferred_language` | `en` \| `ar` | no | Default `en` |

Example

```json
{
  "full_name": "Sara Ahmed",
  "email": "sara@example.com",
  "password": "Passw0rdExample",
  "accept_terms": true,
  "preferred_language": "en"
}
```

**Response 201**: [`AuthSession`](#authsession)

Example

```json
{
  "access_token": "eyJhbGciOi...",
  "refresh_token": "rt_8f2c...",
  "token_type": "Bearer",
  "expires_in": 900,
  "user": {
    "id": "7c1f3a52-0b1e-4c57-9a55-2f6f0c1d8e10",
    "full_name": "Sara Ahmed",
    "email": "sara@example.com",
    "role": "student",
    "onboarding_status": "not_started"
  }
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 409 | `AUTH_EMAIL_TAKEN` | The email is already registered |
| 422 | `AUTH_WEAK_PASSWORD` | The password does not meet the rules |
| 422 | `AUTH_TERMS_NOT_ACCEPTED` | `accept_terms` is not `true` |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### POST /auth/login

**Sign in.** Returns tokens and the user summary. The app uses `role` and `onboarding_status` to choose the next screen.

Role: **Guest** · Used by: Mobile, Dashboard · Works with: DB

- 5 failed logins in 15 minutes lock the account for 15 minutes (proposed).

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `email` | email | yes |  |
| `password` | string | yes |  |

Example

```json
{
  "email": "sara@example.com",
  "password": "Passw0rdExample"
}
```

**Response 200**: [`AuthSession`](#authsession)

Example

```json
{
  "access_token": "eyJhbGciOi...",
  "refresh_token": "rt_8f2c...",
  "token_type": "Bearer",
  "expires_in": 900,
  "user": {
    "id": "7c1f3a52-0b1e-4c57-9a55-2f6f0c1d8e10",
    "full_name": "Sara Ahmed",
    "email": "sara@example.com",
    "role": "student",
    "onboarding_status": "in_progress"
  }
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 401 | `AUTH_INVALID_CREDENTIALS` | Wrong email or password. Same message for both |
| 403 | `AUTH_ACCOUNT_DISABLED` | An Admin deactivated the account |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |
| 423 | `AUTH_ACCOUNT_LOCKED` | Too many failed logins. `details.retry_after_seconds` is set |

### POST /auth/refresh

**Get new tokens.** Exchanges a refresh token for a new pair. Send no access token.

Role: **Guest** · Used by: Mobile, Dashboard · Works with: DB

- Each refresh token works once.
- The app must run one refresh at a time. Two at once look like token theft and end every session.

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `refresh_token` | string | yes |  |

Example

```json
{
  "refresh_token": "rt_8f2c..."
}
```

**Response 200**: [`TokenPair`](#tokenpair)

Example

```json
{
  "access_token": "eyJhbGciOi...",
  "token_type": "Bearer",
  "expires_in": 900,
  "refresh_token": "rt_1b7e..."
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 401 | `AUTH_REFRESH_EXPIRED` | The refresh token expired |
| 401 | `AUTH_REFRESH_INVALID` | The refresh token is unknown or revoked |
| 401 | `AUTH_REFRESH_REUSED` | The refresh token was already used. All sessions are revoked |
| 403 | `AUTH_ACCOUNT_DISABLED` | An Admin deactivated the account |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### POST /auth/logout

**Sign out.** Revokes the refresh token of this device, or of all devices.

Role: **Student, Admin** · Used by: Mobile, Dashboard · Works with: DB

- Signing out with a revoked token still returns 204.
- The access token stays valid until it expires (15 minutes at most).

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `refresh_token` | string | yes |  |
| `all_devices` | boolean | no | Default `false`. `true` revokes every session of the user |

Example

```json
{
  "refresh_token": "rt_8f2c...",
  "all_devices": false
}
```

**Response 204**: no body

**Errors**

| HTTP | Code | When |
|---|---|---|
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### DELETE /me

**Delete the account and all data.** Permanently deletes the account, profile, CV files, assessments, gap reports, roadmap, progress and chat.

Role: **Student, Admin** · Used by: Mobile · Works with: DB

- The AI Service must also delete the student's `user_embeddings` row (open question Q-14).

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `password` | string | yes | Current password |
| `confirm` | boolean | yes | Must be `true` |

Example

```json
{
  "password": "Passw0rdExample",
  "confirm": true
}
```

**Response 204**: no body

**Errors**

| HTTP | Code | When |
|---|---|---|
| 401 | `AUTH_INVALID_CREDENTIALS` | Wrong email or password. Same message for both |
| 409 | `ROLE_LAST_ADMIN` | The last Admin account cannot be deleted |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

## Profile

### GET /me/profile

**Get my full profile.** Everything about the student in one response.

Role: **Student** · Used by: Mobile · Works with: DB

**Response 200**: [`Profile`](#profile)

Example

```json
{
  "basic_info": {
    "full_name": "Sara Ahmed",
    "phone": null,
    "city": "Cairo",
    "country": "Egypt",
    "university": "Cairo University",
    "faculty": "Computers and AI",
    "major": "Information Systems",
    "academic_status": "fresh_graduate",
    "graduation_year": 2026,
    "preferred_language": "en",
    "headline": null,
    "linkedin_url": null,
    "github_url": "https://github.com/example",
    "portfolio_url": null
  },
  "education": [
    {
      "education_id": "11111111-aaaa-4bbb-8ccc-000000000001",
      "institution": "Cairo University",
      "degree": "bachelor",
      "field_of_study": "Information Systems",
      "start_date": "2022-09",
      "end_date": "2026-06",
      "is_current": false,
      "grade": "Very good"
    }
  ],
  "experience": [
    {
      "experience_id": "22222222-aaaa-4bbb-8ccc-000000000001",
      "title": "Data Analyst Intern",
      "organization": "Example Co",
      "type": "internship",
      "start_date": "2025-07",
      "end_date": "2025-09",
      "is_current": false,
      "description": "Built weekly sales reports in Excel.",
      "skill_ids": [
        "excel"
      ]
    }
  ],
  "projects": [
    {
      "project_id": "33333333-aaaa-4bbb-8ccc-000000000001",
      "title": "Sales dashboard",
      "description": "Dashboard over a public dataset.",
      "skill_ids": [
        "sql"
      ],
      "link": "https://github.com/example/sales",
      "date": "2026-03"
    }
  ],
  "skills": [
    {
      "skill_id": "sql",
      "name_en": "SQL",
      "name_ar": "إس كيو إل",
      "level": "intermediate",
      "source": "cv",
      "estimated": true,
      "confidence": 0.93,
      "evidence": "Project: Sales dashboard",
      "updated_at": "2026-12-23T10:15:00Z"
    },
    {
      "skill_id": "excel",
      "name_en": "Excel",
      "name_ar": "إكسل",
      "level": "advanced",
      "source": "cv",
      "estimated": true,
      "confidence": 0.96,
      "evidence": "Internship: Data Analyst Intern",
      "updated_at": "2026-12-23T10:15:00Z"
    }
  ],
  "interests": [
    {
      "interest_id": "data_visualization",
      "name_en": "Data visualization",
      "name_ar": "عرض البيانات"
    }
  ],
  "target": {
    "level": "junior",
    "market": "both",
    "career_id": null,
    "updated_at": "2026-12-23T10:15:00Z"
  },
  "onboarding_status": "in_progress",
  "completeness_percent": 50
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `PROFILE_NOT_FOUND` | The profile is missing. Should not happen; logged as a server error |

### PATCH /me/profile

**Edit basic information.** Partial update. Only the fields sent are changed.

Role: **Student** · Used by: Mobile · Works with: DB

- The email cannot be changed in the MVP.

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `full_name` | string | no | 2-100 characters |
| `phone` | string or null | no | International format, e.g. `+201001234567` |
| `city` | string or null | no | up to 100 characters |
| `country` | string or null | no | up to 100 characters |
| `university` | string or null | no | up to 150 characters |
| `faculty` | string or null | no | up to 150 characters |
| `major` | string or null | no | up to 150 characters |
| `academic_status` | `student` \| `fresh_graduate` \| `graduate` | no |  |
| `graduation_year` | integer or null | no | From current year - 10 to current year + 6 |
| `preferred_language` | `en` \| `ar` | no |  |
| `headline` | string or null | no | up to 160 characters |
| `linkedin_url` | URL or null | no |  |
| `github_url` | URL or null | no |  |
| `portfolio_url` | URL or null | no |  |

Example

```json
{
  "academic_status": "fresh_graduate",
  "graduation_year": 2026,
  "city": "Cairo"
}
```

**Response 200**: [`Profile`](#profile)

Example

```json
{
  "basic_info": {
    "full_name": "Sara Ahmed",
    "phone": null,
    "city": "Cairo",
    "country": "Egypt",
    "university": "Cairo University",
    "faculty": "Computers and AI",
    "major": "Information Systems",
    "academic_status": "fresh_graduate",
    "graduation_year": 2026,
    "preferred_language": "en",
    "headline": null,
    "linkedin_url": null,
    "github_url": "https://github.com/example",
    "portfolio_url": null
  },
  "education": [
    {
      "education_id": "11111111-aaaa-4bbb-8ccc-000000000001",
      "institution": "Cairo University",
      "degree": "bachelor",
      "field_of_study": "Information Systems",
      "start_date": "2022-09",
      "end_date": "2026-06",
      "is_current": false,
      "grade": "Very good"
    }
  ],
  "experience": [
    {
      "experience_id": "22222222-aaaa-4bbb-8ccc-000000000001",
      "title": "Data Analyst Intern",
      "organization": "Example Co",
      "type": "internship",
      "start_date": "2025-07",
      "end_date": "2025-09",
      "is_current": false,
      "description": "Built weekly sales reports in Excel.",
      "skill_ids": [
        "excel"
      ]
    }
  ],
  "projects": [
    {
      "project_id": "33333333-aaaa-4bbb-8ccc-000000000001",
      "title": "Sales dashboard",
      "description": "Dashboard over a public dataset.",
      "skill_ids": [
        "sql"
      ],
      "link": "https://github.com/example/sales",
      "date": "2026-03"
    }
  ],
  "skills": [
    {
      "skill_id": "sql",
      "name_en": "SQL",
      "name_ar": "إس كيو إل",
      "level": "intermediate",
      "source": "cv",
      "estimated": true,
      "confidence": 0.93,
      "evidence": "Project: Sales dashboard",
      "updated_at": "2026-12-23T10:15:00Z"
    },
    {
      "skill_id": "excel",
      "name_en": "Excel",
      "name_ar": "إكسل",
      "level": "advanced",
      "source": "cv",
      "estimated": true,
      "confidence": 0.96,
      "evidence": "Internship: Data Analyst Intern",
      "updated_at": "2026-12-23T10:15:00Z"
    }
  ],
  "interests": [
    {
      "interest_id": "data_visualization",
      "name_en": "Data visualization",
      "name_ar": "عرض البيانات"
    }
  ],
  "target": {
    "level": "junior",
    "market": "both",
    "career_id": null,
    "updated_at": "2026-12-23T10:15:00Z"
  },
  "onboarding_status": "in_progress",
  "completeness_percent": 50
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### GET /me/education

**List my education.** Newest first. Not paginated: the list is short.

Role: **Student** · Used by: Mobile · Works with: DB

**Response 200**: [`EducationList`](#educationlist)

Example

```json
{
  "items": [
    {
      "education_id": "11111111-aaaa-4bbb-8ccc-000000000001",
      "institution": "Cairo University",
      "degree": "bachelor",
      "field_of_study": "Information Systems",
      "start_date": "2022-09",
      "end_date": "2026-06",
      "is_current": false,
      "grade": "Very good"
    }
  ]
}
```

### POST /me/education

**Add an education entry.** Up to 10 entries.

Role: **Student** · Used by: Mobile · Works with: DB

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `institution` | string | yes | 1-150 characters |
| `degree` | `high_school` \| `diploma` \| `bachelor` \| `master` \| `phd` \| `other` | yes |  |
| `field_of_study` | string or null | no | up to 150 characters |
| `start_date` | string | yes | Month and year, `YYYY-MM` |
| `end_date` | string or null | no | `YYYY-MM`, on or after `start_date`. An expected date is allowed |
| `is_current` | boolean | no | Default `false` |
| `grade` | string or null | no | up to 50 characters |

Example

```json
{
  "institution": "Cairo University",
  "degree": "bachelor",
  "field_of_study": "Information Systems",
  "start_date": "2022-09",
  "end_date": "2026-06",
  "is_current": false,
  "grade": "Very good"
}
```

**Response 201**: [`Education`](#education)

Example

```json
{
  "education_id": "11111111-aaaa-4bbb-8ccc-000000000001",
  "institution": "Cairo University",
  "degree": "bachelor",
  "field_of_study": "Information Systems",
  "start_date": "2022-09",
  "end_date": "2026-06",
  "is_current": false,
  "grade": "Very good"
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 422 | `PROFILE_LIMIT_REACHED` | The list is full. `details.limit` is set |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### PUT /me/education/{education_id}

**Replace an education entry.** Send the full entry.

Role: **Student** · Used by: Mobile · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `education_id` | path | uuid | yes |  |

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `institution` | string | yes | 1-150 characters |
| `degree` | `high_school` \| `diploma` \| `bachelor` \| `master` \| `phd` \| `other` | yes |  |
| `field_of_study` | string or null | no | up to 150 characters |
| `start_date` | string | yes | Month and year, `YYYY-MM` |
| `end_date` | string or null | no | `YYYY-MM`, on or after `start_date`. An expected date is allowed |
| `is_current` | boolean | no | Default `false` |
| `grade` | string or null | no | up to 50 characters |

Example

```json
{
  "institution": "Cairo University",
  "degree": "bachelor",
  "field_of_study": "Information Systems",
  "start_date": "2022-09",
  "end_date": "2026-06",
  "is_current": false,
  "grade": "Very good"
}
```

**Response 200**: [`Education`](#education)

Example

```json
{
  "education_id": "11111111-aaaa-4bbb-8ccc-000000000001",
  "institution": "Cairo University",
  "degree": "bachelor",
  "field_of_study": "Information Systems",
  "start_date": "2022-09",
  "end_date": "2026-06",
  "is_current": false,
  "grade": "Very good"
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `NOT_FOUND` | The record does not exist or belongs to another user |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### DELETE /me/education/{education_id}

**Delete an education entry.** Removes one entry.

Role: **Student** · Used by: Mobile · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `education_id` | path | uuid | yes |  |

**Response 204**: no body

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `NOT_FOUND` | The record does not exist or belongs to another user |

### GET /me/experience

**List my experience.** Newest first. Not paginated: the list is short.

Role: **Student** · Used by: Mobile · Works with: DB

**Response 200**: [`ExperienceList`](#experiencelist)

Example

```json
{
  "items": [
    {
      "experience_id": "22222222-aaaa-4bbb-8ccc-000000000001",
      "title": "Data Analyst Intern",
      "organization": "Example Co",
      "type": "internship",
      "start_date": "2025-07",
      "end_date": "2025-09",
      "is_current": false,
      "description": "Built weekly sales reports in Excel.",
      "skill_ids": [
        "excel"
      ]
    }
  ]
}
```

### POST /me/experience

**Add an experience entry.** Up to 20 entries.

Role: **Student** · Used by: Mobile · Works with: DB

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `title` | string | yes | 1-150 characters |
| `organization` | string | yes | 1-150 characters |
| `type` | `internship` \| `full_time` \| `part_time` \| `freelance` \| `volunteer` \| `training` | yes |  |
| `start_date` | string | yes | Month and year, `YYYY-MM` |
| `end_date` | string or null | no | `YYYY-MM`, on or after `start_date` |
| `is_current` | boolean | no | Default `false` |
| `description` | string or null | no | up to 1000 characters |
| `skill_ids` | array of string | no |  |

Example

```json
{
  "title": "Data Analyst Intern",
  "organization": "Example Co",
  "type": "internship",
  "start_date": "2025-07",
  "end_date": "2025-09",
  "is_current": false,
  "description": "Built weekly sales reports in Excel.",
  "skill_ids": [
    "excel"
  ]
}
```

**Response 201**: [`Experience`](#experience)

Example

```json
{
  "experience_id": "22222222-aaaa-4bbb-8ccc-000000000001",
  "title": "Data Analyst Intern",
  "organization": "Example Co",
  "type": "internship",
  "start_date": "2025-07",
  "end_date": "2025-09",
  "is_current": false,
  "description": "Built weekly sales reports in Excel.",
  "skill_ids": [
    "excel"
  ]
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 422 | `PROFILE_LIMIT_REACHED` | The list is full. `details.limit` is set |
| 422 | `SKILL_NOT_FOUND` | A `skill_id` is not in the taxonomy. `details.skill_ids` lists them |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### PUT /me/experience/{experience_id}

**Replace an experience entry.** Send the full entry.

Role: **Student** · Used by: Mobile · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `experience_id` | path | uuid | yes |  |

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `title` | string | yes | 1-150 characters |
| `organization` | string | yes | 1-150 characters |
| `type` | `internship` \| `full_time` \| `part_time` \| `freelance` \| `volunteer` \| `training` | yes |  |
| `start_date` | string | yes | Month and year, `YYYY-MM` |
| `end_date` | string or null | no | `YYYY-MM`, on or after `start_date` |
| `is_current` | boolean | no | Default `false` |
| `description` | string or null | no | up to 1000 characters |
| `skill_ids` | array of string | no |  |

Example

```json
{
  "title": "Data Analyst Intern",
  "organization": "Example Co",
  "type": "internship",
  "start_date": "2025-07",
  "end_date": "2025-09",
  "is_current": false,
  "description": "Built weekly sales reports in Excel.",
  "skill_ids": [
    "excel"
  ]
}
```

**Response 200**: [`Experience`](#experience)

Example

```json
{
  "experience_id": "22222222-aaaa-4bbb-8ccc-000000000001",
  "title": "Data Analyst Intern",
  "organization": "Example Co",
  "type": "internship",
  "start_date": "2025-07",
  "end_date": "2025-09",
  "is_current": false,
  "description": "Built weekly sales reports in Excel.",
  "skill_ids": [
    "excel"
  ]
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `NOT_FOUND` | The record does not exist or belongs to another user |
| 422 | `SKILL_NOT_FOUND` | A `skill_id` is not in the taxonomy. `details.skill_ids` lists them |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### DELETE /me/experience/{experience_id}

**Delete an experience entry.** Removes one entry.

Role: **Student** · Used by: Mobile · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `experience_id` | path | uuid | yes |  |

**Response 204**: no body

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `NOT_FOUND` | The record does not exist or belongs to another user |

### GET /me/projects

**List my projects.** Newest first. Not paginated: the list is short.

Role: **Student** · Used by: Mobile · Works with: DB

**Response 200**: [`ProjectList`](#projectlist)

Example

```json
{
  "items": [
    {
      "project_id": "33333333-aaaa-4bbb-8ccc-000000000001",
      "title": "Sales dashboard",
      "description": "Dashboard over a public dataset.",
      "skill_ids": [
        "sql"
      ],
      "link": "https://github.com/example/sales",
      "date": "2026-03"
    }
  ]
}
```

### POST /me/projects

**Add a project.** Up to 20 entries.

Role: **Student** · Used by: Mobile · Works with: DB

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `title` | string | yes | 1-150 characters |
| `description` | string or null | no | up to 1000 characters |
| `skill_ids` | array of string | no |  |
| `link` | URL or null | no | GitHub or demo link |
| `date` | string or null | no | Month and year, `YYYY-MM` |

Example

```json
{
  "title": "Sales dashboard",
  "description": "Dashboard over a public dataset.",
  "skill_ids": [
    "sql"
  ],
  "link": "https://github.com/example/sales",
  "date": "2026-03"
}
```

**Response 201**: [`Project`](#project)

Example

```json
{
  "project_id": "33333333-aaaa-4bbb-8ccc-000000000001",
  "title": "Sales dashboard",
  "description": "Dashboard over a public dataset.",
  "skill_ids": [
    "sql"
  ],
  "link": "https://github.com/example/sales",
  "date": "2026-03"
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 422 | `PROFILE_LIMIT_REACHED` | The list is full. `details.limit` is set |
| 422 | `SKILL_NOT_FOUND` | A `skill_id` is not in the taxonomy. `details.skill_ids` lists them |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### PUT /me/projects/{project_id}

**Replace a project.** Send the full entry.

Role: **Student** · Used by: Mobile · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `project_id` | path | uuid | yes |  |

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `title` | string | yes | 1-150 characters |
| `description` | string or null | no | up to 1000 characters |
| `skill_ids` | array of string | no |  |
| `link` | URL or null | no | GitHub or demo link |
| `date` | string or null | no | Month and year, `YYYY-MM` |

Example

```json
{
  "title": "Sales dashboard",
  "description": "Dashboard over a public dataset.",
  "skill_ids": [
    "sql"
  ],
  "link": "https://github.com/example/sales",
  "date": "2026-03"
}
```

**Response 200**: [`Project`](#project)

Example

```json
{
  "project_id": "33333333-aaaa-4bbb-8ccc-000000000001",
  "title": "Sales dashboard",
  "description": "Dashboard over a public dataset.",
  "skill_ids": [
    "sql"
  ],
  "link": "https://github.com/example/sales",
  "date": "2026-03"
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `NOT_FOUND` | The record does not exist or belongs to another user |
| 422 | `SKILL_NOT_FOUND` | A `skill_id` is not in the taxonomy. `details.skill_ids` lists them |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### DELETE /me/projects/{project_id}

**Delete a project.** Removes one entry.

Role: **Student** · Used by: Mobile · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `project_id` | path | uuid | yes |  |

**Response 204**: no body

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `NOT_FOUND` | The record does not exist or belongs to another user |

### GET /interests

**List the interests to choose from.** The predefined list.

Role: **Student** · Used by: Mobile · Works with: DB

**Response 200**: [`InterestList`](#interestlist)

Example

```json
{
  "items": [
    {
      "interest_id": "data_visualization",
      "name_en": "Data visualization",
      "name_ar": "عرض البيانات"
    }
  ]
}
```

### GET /me/interests

**List my interests.** The interests the student chose.

Role: **Student** · Used by: Mobile · Works with: DB

**Response 200**: [`InterestList`](#interestlist)

Example

```json
{
  "items": [
    {
      "interest_id": "data_visualization",
      "name_en": "Data visualization",
      "name_ar": "عرض البيانات"
    }
  ]
}
```

### PUT /me/interests

**Replace my interests.** Up to 10.

Role: **Student** · Used by: Mobile · Works with: DB

- An unknown `interest_id` is a `VALIDATION_ERROR`.

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `interest_ids` | array of string | yes | up to 10 items |

Example

```json
{
  "interest_ids": [
    "data_visualization"
  ]
}
```

**Response 200**: [`InterestList`](#interestlist)

Example

```json
{
  "items": [
    {
      "interest_id": "data_visualization",
      "name_en": "Data visualization",
      "name_ar": "عرض البيانات"
    }
  ]
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 422 | `PROFILE_LIMIT_REACHED` | The list is full. `details.limit` is set |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### GET /me/target

**Get my career target.** All fields are `null` before step 1.

Role: **Student** · Used by: Mobile · Works with: DB

**Response 200**: [`Target`](#target)

Example

```json
{
  "level": "junior",
  "market": "both",
  "career_id": null,
  "updated_at": "2026-12-23T10:15:00Z"
}
```

### PATCH /me/target

**Set my career target.** Step 1 (onboarding): `level` and `market`. Step 2 (after the career match): `career_id`. Later changes may send any of them.

Role: **Student** · Used by: Mobile · Works with: DB

- If step 1 has no `market`, it is saved as `both`.
- Step 1 moves `onboarding_status` from `not_started` to `in_progress`.
- A change marks the gap report and the roadmap as outdated.

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `level` | `internship` \| `junior` | no |  |
| `market` | `egypt` \| `remote` \| `both` | no |  |
| `career_id` | `backend_developer` \| `data_analyst` \| `ml_engineer` | no |  |

Example: step 1

```json
{
  "level": "junior",
  "market": "both"
}
```

Example: step 2

```json
{
  "career_id": "data_analyst"
}
```

**Response 200**: [`Target`](#target)

Example: after step 1

```json
{
  "level": "junior",
  "market": "both",
  "career_id": null,
  "updated_at": "2026-12-23T10:15:00Z"
}
```

Example: after step 2

```json
{
  "level": "junior",
  "market": "both",
  "career_id": "data_analyst",
  "updated_at": "2026-12-23T10:15:00Z"
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 409 | `TARGET_STEP_ORDER` | The career was sent before the level and market were set |
| 422 | `TARGET_INVALID_CAREER` | The career is not one of the 3 supported |
| 422 | `TARGET_INVALID_LEVEL` | The level is not `internship` or `junior` |
| 422 | `TARGET_MARKET_NOT_SUPPORTED` | The market is not `egypt`, `remote` or `both` |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

## Skills

### GET /skills

**Search the skill taxonomy.** Autocomplete over English names, Arabic names and aliases. No match returns an empty list.

Role: **Student, Admin** · Used by: Mobile · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `q` | query | string | yes | 1-100 characters |
| `limit` | query | integer | no | 1 to 50, default 10 |

**Response 200**: [`TaxonomySkillList`](#taxonomyskilllist)

Example

```json
{
  "items": [
    {
      "skill_id": "sql",
      "name_en": "SQL",
      "name_ar": "إس كيو إل",
      "category": "databases"
    }
  ]
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### GET /me/skills

**List my skills.** Each level is marked measured (`estimated: false`) or estimated.

Role: **Student** · Used by: Mobile · Works with: DB

**Response 200**: [`UserSkillList`](#userskilllist)

Example

```json
{
  "items": [
    {
      "skill_id": "sql",
      "name_en": "SQL",
      "name_ar": "إس كيو إل",
      "level": "intermediate",
      "source": "cv",
      "estimated": true,
      "confidence": 0.93,
      "evidence": "Project: Sales dashboard",
      "updated_at": "2026-12-23T10:15:00Z"
    },
    {
      "skill_id": "excel",
      "name_en": "Excel",
      "name_ar": "إكسل",
      "level": "advanced",
      "source": "cv",
      "estimated": true,
      "confidence": 0.96,
      "evidence": "Internship: Data Analyst Intern",
      "updated_at": "2026-12-23T10:15:00Z"
    }
  ]
}
```

### POST /me/skills

**Add a skill.** Manual entry. Also the fallback when CV processing fails.

Role: **Student** · Used by: Mobile · Works with: DB

- Saved with `source: manual` and `estimated: true`.
- Up to 100 skills.
- Marks the gap report as outdated.

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `skill_id` | string | yes | Taxonomy id, e.g. `sql` |
| `level` | `beginner` \| `intermediate` \| `advanced` | no | Self-rated. Default `beginner` (open question Q-07) |

Example

```json
{
  "skill_id": "python",
  "level": "beginner"
}
```

**Response 201**: [`UserSkill`](#userskill)

Example

```json
{
  "skill_id": "python",
  "name_en": "Python",
  "name_ar": "بايثون",
  "level": "beginner",
  "source": "manual",
  "estimated": true,
  "confidence": null,
  "evidence": null,
  "updated_at": "2026-12-23T10:15:00Z"
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 409 | `SKILL_DUPLICATE` | The skill is already in the student's list |
| 422 | `SKILL_NOT_FOUND` | A `skill_id` is not in the taxonomy. `details.skill_ids` lists them |
| 422 | `PROFILE_LIMIT_REACHED` | The list is full. `details.limit` is set |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### PATCH /me/skills/{skill_id}

**Change the level of a skill.** Only for a level that is still estimated.

Role: **Student** · Used by: Mobile · Works with: DB

- Marks the gap report as outdated.

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `skill_id` | path | string | yes |  |

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `level` | `beginner` \| `intermediate` \| `advanced` | yes |  |

Example

```json
{
  "level": "intermediate"
}
```

**Response 200**: [`UserSkill`](#userskill)

Example

```json
{
  "skill_id": "python",
  "name_en": "Python",
  "name_ar": "بايثون",
  "level": "intermediate",
  "source": "manual",
  "estimated": true,
  "confidence": null,
  "evidence": null,
  "updated_at": "2026-12-23T10:15:00Z"
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `NOT_FOUND` | The record does not exist or belongs to another user |
| 409 | `SKILL_LEVEL_MEASURED` | The level was measured by an assessment, so it cannot be changed by hand |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### DELETE /me/skills/{skill_id}

**Remove a skill.** Removes the skill from the profile.

Role: **Student** · Used by: Mobile · Works with: DB

- Marks the gap report as outdated.

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `skill_id` | path | string | yes |  |

**Response 204**: no body

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `NOT_FOUND` | The record does not exist or belongs to another user |

## CV

### POST /me/cv

**Upload a CV.** Stores the file privately and starts the extraction. Poll the status endpoint for the result.

Role: **Student** · Used by: Mobile · Works with: DB + AI: `POST /v1/cv/extract` (in the background)

- The type is checked by extension, content type and file signature.
- Up to 5 uploads a day (proposed).
- A new upload replaces the previous file (proposed).

**Request body** (`multipart/form-data`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `file` | string | yes | PDF or DOCX, up to 5 MB and 5 pages |

**Response 202**: [`CvAccepted`](#cvaccepted)

Example

```json
{
  "upload_id": "a3d0c0b4-5c1b-4a52-8f0e-6b8f7f0a9d21",
  "status": "processing"
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 409 | `CV_ALREADY_PROCESSING` | Another CV of this student is still processing |
| 413 | `CV_TOO_LARGE` | The file is larger than 5 MB |
| 415 | `CV_INVALID_TYPE` | The file is not a PDF or DOCX |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |
| 422 | `CV_UNREADABLE` | The file is empty or corrupted |
| 422 | `CV_ENCRYPTED` | The file is password-protected |
| 429 | `CV_UPLOAD_LIMIT` | The daily upload limit is reached |
| 500 | `CV_STORAGE_FAILED` | The file could not be stored |

### GET /me/cv

**Get my CV details.** Details of the latest CV and a short-lived download link.

Role: **Student** · Used by: Mobile · Works with: DB

**Response 200**: [`CvInfo`](#cvinfo)

Example

```json
{
  "upload_id": "a3d0c0b4-5c1b-4a52-8f0e-6b8f7f0a9d21",
  "original_name": "Sara_CV.pdf",
  "file_type": "pdf",
  "file_size": 214530,
  "status": "confirmed",
  "uploaded_at": "2026-12-23T10:15:00Z",
  "download_url": "https://api.example.com/files/cv/dl_5f1c...",
  "download_expires_at": "2026-12-23T10:20:00Z"
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `CV_NOT_FOUND` | The upload does not exist or belongs to another student |

### DELETE /me/cv

**Delete my CV file.** Deletes the file. Data already confirmed in the profile stays.

Role: **Student** · Used by: Mobile · Works with: DB

**Response 204**: no body

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `CV_NOT_FOUND` | The upload does not exist or belongs to another student |

### GET /me/cv/{upload_id}/status

**Get the processing status.** Poll every 2 to 3 seconds. After 30 seconds the status is `failed` with `CV_TIMEOUT`. A failed extraction is still a 200: the request itself worked.

Role: **Student** · Used by: Mobile · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `upload_id` | path | uuid | yes |  |

**Response 200**: [`CvStatus`](#cvstatus)

Example: processing

```json
{
  "upload_id": "a3d0c0b4-5c1b-4a52-8f0e-6b8f7f0a9d21",
  "status": "processing",
  "draft": null,
  "error": null
}
```

Example: done

```json
{
  "upload_id": "a3d0c0b4-5c1b-4a52-8f0e-6b8f7f0a9d21",
  "status": "done",
  "draft": {
    "skills": [
      {
        "skill_id": "sql",
        "name_en": "SQL",
        "level": "intermediate",
        "estimated": true,
        "confidence": 0.93,
        "evidence": "Project: Sales dashboard",
        "suggested": false
      },
      {
        "skill_id": "tableau",
        "name_en": "Tableau",
        "level": "beginner",
        "estimated": true,
        "confidence": 0.71,
        "evidence": "Skills list",
        "suggested": true
      }
    ],
    "unmatched_skills": [
      "Team spirit"
    ],
    "education": [
      {
        "institution": "Cairo University",
        "degree": "bachelor",
        "field_of_study": "Information Systems",
        "start_date": "2022-09",
        "end_date": "2026-06",
        "is_current": false,
        "grade": "Very good"
      }
    ],
    "experience": [
      {
        "title": "Data Analyst Intern",
        "organization": "Example Co",
        "type": "internship",
        "start_date": "2025-07",
        "end_date": "2025-09",
        "is_current": false,
        "description": "Built weekly sales reports in Excel.",
        "skill_ids": [
          "excel"
        ]
      }
    ],
    "projects": [
      {
        "title": "Sales dashboard",
        "description": "Dashboard over a public dataset.",
        "skill_ids": [
          "sql"
        ],
        "link": "https://github.com/example/sales",
        "date": "2026-03"
      }
    ],
    "model_version": "profile-wf-1.0"
  },
  "error": null
}
```

Example: failed

```json
{
  "upload_id": "a3d0c0b4-5c1b-4a52-8f0e-6b8f7f0a9d21",
  "status": "failed",
  "draft": null,
  "error": {
    "code": "CV_TIMEOUT",
    "message": "CV processing took too long.",
    "can_retry": true
  }
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `CV_NOT_FOUND` | The upload does not exist or belongs to another student |

### POST /me/cv/{upload_id}/confirm

**Save the reviewed draft.** The student reviewed the draft. Saves the final lists to the profile in one transaction.

Role: **Student** · Used by: Mobile · Works with: DB

- Merges with what the student added by hand; it does not replace it.
- Draft skills keep their `confidence` and `evidence`, with `source: cv` and `estimated: true`.
- A skill that is not in the draft is saved as `source: manual`.
- A measured level is never overwritten.

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `upload_id` | path | uuid | yes |  |

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `skills` | array of object | yes | up to 100 items |
| `skills[].skill_id` | string | yes | Taxonomy id, e.g. `sql` |
| `skills[].level` | `beginner` \| `intermediate` \| `advanced` | no | Only when the student corrected the draft level |
| `education` | array of object `EducationInput` | yes | up to 10 items |
| `experience` | array of object `ExperienceInput` | yes | up to 20 items |
| `projects` | array of object `ProjectInput` | yes | up to 20 items |

Example

```json
{
  "skills": [
    {
      "skill_id": "sql"
    },
    {
      "skill_id": "excel",
      "level": "advanced"
    }
  ],
  "education": [
    {
      "institution": "Cairo University",
      "degree": "bachelor",
      "field_of_study": "Information Systems",
      "start_date": "2022-09",
      "end_date": "2026-06",
      "is_current": false,
      "grade": "Very good"
    }
  ],
  "experience": [
    {
      "title": "Data Analyst Intern",
      "organization": "Example Co",
      "type": "internship",
      "start_date": "2025-07",
      "end_date": "2025-09",
      "is_current": false,
      "description": "Built weekly sales reports in Excel.",
      "skill_ids": [
        "excel"
      ]
    }
  ],
  "projects": [
    {
      "title": "Sales dashboard",
      "description": "Dashboard over a public dataset.",
      "skill_ids": [
        "sql"
      ],
      "link": "https://github.com/example/sales",
      "date": "2026-03"
    }
  ]
}
```

**Response 200**: [`Profile`](#profile)

Example

```json
{
  "basic_info": {
    "full_name": "Sara Ahmed",
    "phone": null,
    "city": "Cairo",
    "country": "Egypt",
    "university": "Cairo University",
    "faculty": "Computers and AI",
    "major": "Information Systems",
    "academic_status": "fresh_graduate",
    "graduation_year": 2026,
    "preferred_language": "en",
    "headline": null,
    "linkedin_url": null,
    "github_url": "https://github.com/example",
    "portfolio_url": null
  },
  "education": [
    {
      "education_id": "11111111-aaaa-4bbb-8ccc-000000000001",
      "institution": "Cairo University",
      "degree": "bachelor",
      "field_of_study": "Information Systems",
      "start_date": "2022-09",
      "end_date": "2026-06",
      "is_current": false,
      "grade": "Very good"
    }
  ],
  "experience": [
    {
      "experience_id": "22222222-aaaa-4bbb-8ccc-000000000001",
      "title": "Data Analyst Intern",
      "organization": "Example Co",
      "type": "internship",
      "start_date": "2025-07",
      "end_date": "2025-09",
      "is_current": false,
      "description": "Built weekly sales reports in Excel.",
      "skill_ids": [
        "excel"
      ]
    }
  ],
  "projects": [
    {
      "project_id": "33333333-aaaa-4bbb-8ccc-000000000001",
      "title": "Sales dashboard",
      "description": "Dashboard over a public dataset.",
      "skill_ids": [
        "sql"
      ],
      "link": "https://github.com/example/sales",
      "date": "2026-03"
    }
  ],
  "skills": [
    {
      "skill_id": "sql",
      "name_en": "SQL",
      "name_ar": "إس كيو إل",
      "level": "intermediate",
      "source": "cv",
      "estimated": true,
      "confidence": 0.93,
      "evidence": "Project: Sales dashboard",
      "updated_at": "2026-12-23T10:15:00Z"
    },
    {
      "skill_id": "excel",
      "name_en": "Excel",
      "name_ar": "إكسل",
      "level": "advanced",
      "source": "cv",
      "estimated": true,
      "confidence": 0.96,
      "evidence": "Internship: Data Analyst Intern",
      "updated_at": "2026-12-23T10:15:00Z"
    }
  ],
  "interests": [
    {
      "interest_id": "data_visualization",
      "name_en": "Data visualization",
      "name_ar": "عرض البيانات"
    }
  ],
  "target": {
    "level": "junior",
    "market": "both",
    "career_id": null,
    "updated_at": "2026-12-23T10:15:00Z"
  },
  "onboarding_status": "in_progress",
  "completeness_percent": 50
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `CV_NOT_FOUND` | The upload does not exist or belongs to another student |
| 409 | `CV_DRAFT_NOT_READY` | Processing is not finished, or it failed |
| 409 | `CV_DRAFT_ALREADY_CONFIRMED` | The draft was already confirmed |
| 410 | `CV_DRAFT_EXPIRED` | The draft is older than 7 days |
| 422 | `SKILL_NOT_FOUND` | A `skill_id` is not in the taxonomy. `details.skill_ids` lists them |
| 422 | `PROFILE_LIMIT_REACHED` | The list is full. `details.limit` is set |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### GET /files/cv/{download_token}

**Download the CV file.** The link from `GET /me/cv`. It still needs the owner's access token.

Role: **Student** · Used by: Mobile · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `download_token` | path | string | yes |  |

**Response 200**: the file

**Errors**

| HTTP | Code | When |
|---|---|---|
| 403 | `CV_LINK_EXPIRED` | The download link expired |
| 404 | `CV_NOT_FOUND` | The upload does not exist or belongs to another student |

## Careers

### GET /careers

**List the 3 careers.** Static list for the MVP.

Role: **Student** · Used by: Mobile · Works with: DB

**Response 200**: [`CareerList`](#careerlist)

Example

```json
{
  "items": [
    {
      "career_id": "backend_developer",
      "name": "Backend Developer",
      "description": "Builds server-side APIs and services."
    },
    {
      "career_id": "data_analyst",
      "name": "Data Analyst",
      "description": "Turns data into reports and decisions."
    },
    {
      "career_id": "ml_engineer",
      "name": "ML Engineer",
      "description": "Builds and ships machine learning models."
    }
  ]
}
```

### GET /careers/match

**Rank the 3 careers for me.** Strong, Good or Weak for each career, with the missing skills. Needs step 1 of the target and at least one skill. Does not need a chosen career.

Role: **Student** · Used by: Mobile · Works with: DB + AI: `POST /v1/career/match`

**Response 200**: [`CareerMatch`](#careermatch)

Example

```json
{
  "items": [
    {
      "rank": 1,
      "career_id": "data_analyst",
      "name": "Data Analyst",
      "label": "strong",
      "suggested": true,
      "matched_skills": [
        {
          "skill_id": "sql",
          "name_en": "SQL"
        },
        {
          "skill_id": "excel",
          "name_en": "Excel"
        }
      ],
      "missing_skills": [
        {
          "skill_id": "power_bi",
          "name_en": "Power BI",
          "demand_pct": 58.0
        }
      ]
    },
    {
      "rank": 2,
      "career_id": "backend_developer",
      "name": "Backend Developer",
      "label": "good",
      "suggested": false,
      "matched_skills": [
        {
          "skill_id": "sql",
          "name_en": "SQL"
        }
      ],
      "missing_skills": [
        {
          "skill_id": "rest_api",
          "name_en": "REST APIs",
          "demand_pct": 61.0
        }
      ]
    },
    {
      "rank": 3,
      "career_id": "ml_engineer",
      "name": "ML Engineer",
      "label": "weak",
      "suggested": false,
      "matched_skills": [],
      "missing_skills": [
        {
          "skill_id": "python",
          "name_en": "Python",
          "demand_pct": 88.0
        }
      ]
    }
  ],
  "model_version": "career-gap-wf-1.0"
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 409 | `TARGET_NOT_SET` | The target is not complete. `details.missing` lists the fields |
| 409 | `PROFILE_NO_SKILLS` | The student has no saved skills yet |
| 502 | `AI_SERVICE_BAD_RESPONSE` | The AI Service answer does not match its contract. Nothing was saved |
| 503 | `MARKET_DATA_UNAVAILABLE` | There is no market data for this career yet |
| 503 | `AI_SERVICE_UNAVAILABLE` | The AI Service or the LLM is down after its retries |
| 504 | `AI_SERVICE_TIMEOUT` | The AI Service did not answer in time |

## Assessment

### POST /assessments

**Start an assessment.** `onboarding` covers the top 3 skills of the chosen career. `skill` tests one Top 10 skill. Only reviewed questions are served.

Role: **Student** · Used by: Mobile · Works with: DB

- The response never contains the correct answers.

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `type` | `onboarding` \| `skill` | yes | `onboarding`: top 3 skills of the chosen career. `skill`: one Top 10 skill |
| `skill_id` | string | no | Required when `type` is `skill`, not allowed otherwise |

Example: onboarding

```json
{
  "type": "onboarding"
}
```

Example: one skill

```json
{
  "type": "skill",
  "skill_id": "sql"
}
```

**Response 201**: [`Assessment`](#assessment)

Example

```json
{
  "assessment_id": "44444444-aaaa-4bbb-8ccc-000000000001",
  "type": "skill",
  "skill_ids": [
    "sql"
  ],
  "questions": [
    {
      "question_id": "55555555-aaaa-4bbb-8ccc-000000000001",
      "skill_id": "sql",
      "difficulty": "easy",
      "text": "Which clause filters rows before grouping?",
      "options": [
        {
          "option_id": "a",
          "text": "HAVING"
        },
        {
          "option_id": "b",
          "text": "WHERE"
        },
        {
          "option_id": "c",
          "text": "ORDER BY"
        }
      ]
    }
  ],
  "started_at": "2026-12-23T10:15:00Z"
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 409 | `TARGET_NOT_SET` | The target is not complete. `details.missing` lists the fields |
| 422 | `ASSESSMENT_SKILL_NOT_AVAILABLE` | The skill is not in the career's Top 10, or has no reviewed questions |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### POST /assessments/{assessment_id}/answers

**Submit all answers.** Sent once, with every question. Scores the attempt and saves the measured levels.

Role: **Student** · Used by: Mobile · Works with: DB

- Sets `source: assessment` and `estimated: false` on the tested skills.
- An onboarding assessment sets `onboarding_status` to `completed`.
- Marks the gap report as outdated.

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `assessment_id` | path | uuid | yes |  |

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `answers` | array of object | yes | One entry for every question |
| `answers[].question_id` | uuid | yes |  |
| `answers[].option_id` | string or null | yes | `null` for a skipped question |

Example

```json
{
  "answers": [
    {
      "question_id": "55555555-aaaa-4bbb-8ccc-000000000001",
      "option_id": "b"
    }
  ]
}
```

**Response 200**: [`AssessmentResult`](#assessmentresult)

Example

```json
{
  "assessment_id": "44444444-aaaa-4bbb-8ccc-000000000001",
  "type": "skill",
  "submitted_at": "2026-12-23T10:15:00Z",
  "skills": [
    {
      "skill_id": "sql",
      "score_percent": 100,
      "previous_level": "beginner",
      "measured_level": "intermediate"
    }
  ],
  "answers": [
    {
      "question_id": "55555555-aaaa-4bbb-8ccc-000000000001",
      "selected_option_id": "b",
      "correct_option_id": "b",
      "is_correct": true,
      "explanation": "WHERE runs before GROUP BY; HAVING filters groups."
    }
  ],
  "onboarding_status": "completed"
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `NOT_FOUND` | The record does not exist or belongs to another user |
| 409 | `ASSESSMENT_ALREADY_SUBMITTED` | The answers were already submitted |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### GET /assessments/{assessment_id}/result

**Get the result again.** Same body as the submit response.

Role: **Student** · Used by: Mobile · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `assessment_id` | path | uuid | yes |  |

**Response 200**: [`AssessmentResult`](#assessmentresult)

Example

```json
{
  "assessment_id": "44444444-aaaa-4bbb-8ccc-000000000001",
  "type": "skill",
  "submitted_at": "2026-12-23T10:15:00Z",
  "skills": [
    {
      "skill_id": "sql",
      "score_percent": 100,
      "previous_level": "beginner",
      "measured_level": "intermediate"
    }
  ],
  "answers": [
    {
      "question_id": "55555555-aaaa-4bbb-8ccc-000000000001",
      "selected_option_id": "b",
      "correct_option_id": "b",
      "is_correct": true,
      "explanation": "WHERE runs before GROUP BY; HAVING filters groups."
    }
  ],
  "onboarding_status": "completed"
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `NOT_FOUND` | The record does not exist or belongs to another user |
| 409 | `ASSESSMENT_NOT_SUBMITTED` | The answers were not submitted yet |

### POST /me/onboarding/skip-quiz

**Skip the onboarding quiz.** Finishes onboarding without the quiz. The levels stay estimated. Exists only if the team agrees that the quiz can be skipped (open question Q-05).

Role: **Student** · Used by: Mobile · Works with: DB

- Calling it again after onboarding is completed returns the same 200.

**Response 200**: [`OnboardingState`](#onboardingstate)

Example

```json
{
  "onboarding_status": "completed"
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 409 | `ONBOARDING_STEP_REQUIRED` | An earlier onboarding step is missing. `details.missing` lists them |

## Gap and Market

### POST /me/gap

**Create my gap report.** Compares the student's levels with the market for the full target, and saves the report. If only the explanation fails, the report is saved with `explanation: null`.

Role: **Student** · Used by: Mobile · Works with: DB + AI: `POST /v1/gap/analyze`

- No request body: the backend reads the student's data and sends it to the AI Service.

**Response 201**: [`GapReport`](#gapreport)

Example

```json
{
  "gap_report_id": "66666666-aaaa-4bbb-8ccc-000000000001",
  "career_id": "data_analyst",
  "level": "junior",
  "market": "both",
  "basis": {
    "levels": [
      "internship",
      "junior"
    ],
    "markets": [
      "egypt",
      "remote"
    ],
    "job_count": 184,
    "sources": [
      "wuzzuf",
      "remoteok"
    ],
    "period_start": "2026-12-01"
  },
  "items": [
    {
      "skill_id": "power_bi",
      "name_en": "Power BI",
      "demand_pct": 58.0,
      "current_level": null,
      "estimated": null,
      "target_level": "advanced",
      "distance": 3,
      "status": "missing",
      "priority": 1.74
    },
    {
      "skill_id": "sql",
      "name_en": "SQL",
      "demand_pct": 72.0,
      "current_level": "intermediate",
      "estimated": false,
      "target_level": "advanced",
      "distance": 1,
      "status": "weak",
      "priority": 0.72
    },
    {
      "skill_id": "excel",
      "name_en": "Excel",
      "demand_pct": 65.0,
      "current_level": "advanced",
      "estimated": true,
      "target_level": "advanced",
      "distance": 0,
      "status": "strong",
      "priority": 0
    }
  ],
  "also_requested": [
    {
      "skill_id": "git",
      "name_en": "Git",
      "demand_pct": 18.0
    }
  ],
  "explanation": "Power BI is your biggest gap: 58% of these jobs ask for it.",
  "outdated": false,
  "created_at": "2026-12-23T10:15:00Z",
  "model_version": "career-gap-wf-1.0"
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 409 | `TARGET_NOT_SET` | The target is not complete. `details.missing` lists the fields |
| 409 | `PROFILE_NO_SKILLS` | The student has no saved skills yet |
| 502 | `AI_SERVICE_BAD_RESPONSE` | The AI Service answer does not match its contract. Nothing was saved |
| 503 | `MARKET_DATA_UNAVAILABLE` | There is no market data for this career yet |
| 503 | `AI_SERVICE_UNAVAILABLE` | The AI Service or the LLM is down after its retries |
| 504 | `AI_SERVICE_TIMEOUT` | The AI Service did not answer in time |

### GET /me/gap

**Get my latest gap report.** Read from the database. No AI call.

Role: **Student** · Used by: Mobile · Works with: DB

**Response 200**: [`GapReport`](#gapreport)

Example

```json
{
  "gap_report_id": "66666666-aaaa-4bbb-8ccc-000000000001",
  "career_id": "data_analyst",
  "level": "junior",
  "market": "both",
  "basis": {
    "levels": [
      "internship",
      "junior"
    ],
    "markets": [
      "egypt",
      "remote"
    ],
    "job_count": 184,
    "sources": [
      "wuzzuf",
      "remoteok"
    ],
    "period_start": "2026-12-01"
  },
  "items": [
    {
      "skill_id": "power_bi",
      "name_en": "Power BI",
      "demand_pct": 58.0,
      "current_level": null,
      "estimated": null,
      "target_level": "advanced",
      "distance": 3,
      "status": "missing",
      "priority": 1.74
    },
    {
      "skill_id": "sql",
      "name_en": "SQL",
      "demand_pct": 72.0,
      "current_level": "intermediate",
      "estimated": false,
      "target_level": "advanced",
      "distance": 1,
      "status": "weak",
      "priority": 0.72
    },
    {
      "skill_id": "excel",
      "name_en": "Excel",
      "demand_pct": 65.0,
      "current_level": "advanced",
      "estimated": true,
      "target_level": "advanced",
      "distance": 0,
      "status": "strong",
      "priority": 0
    }
  ],
  "also_requested": [
    {
      "skill_id": "git",
      "name_en": "Git",
      "demand_pct": 18.0
    }
  ],
  "explanation": "Power BI is your biggest gap: 58% of these jobs ask for it.",
  "outdated": false,
  "created_at": "2026-12-23T10:15:00Z",
  "model_version": "career-gap-wf-1.0"
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `GAP_REPORT_NOT_FOUND` | The student has no gap report yet |

### GET /market/trends

**Get skill demand trends.** Compares the last 4 weeks with the 4 before, for the same source.

Role: **Student** · Used by: Mobile · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `career` | query | `backend_developer` \| `data_analyst` \| `ml_engineer` | yes |  |
| `level` | query | `internship` \| `junior` | yes |  |
| `market` | query | `egypt` \| `remote` \| `both` | yes |  |

**Response 200**: [`Trends`](#trends)

Example

```json
{
  "career_id": "data_analyst",
  "level": "junior",
  "market": "egypt",
  "items": [
    {
      "skill_id": "power_bi",
      "name_en": "Power BI",
      "source": "wuzzuf",
      "demand_pct": 58.0,
      "job_count": 64,
      "trend_available": true,
      "previous_demand_pct": 51.0,
      "direction": "rising",
      "period_start": "2026-12-01"
    },
    {
      "skill_id": "tableau",
      "name_en": "Tableau",
      "source": "wuzzuf",
      "demand_pct": 14.0,
      "job_count": 15,
      "trend_available": false,
      "previous_demand_pct": null,
      "direction": null,
      "period_start": "2026-12-01"
    }
  ]
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |
| 503 | `MARKET_DATA_UNAVAILABLE` | There is no market data for this career yet |

### GET /market/jobs

**Browse jobs (optional).** Optional feature. Build it only if time allows.

Role: **Student** · Used by: Mobile · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `career` | query | `backend_developer` \| `data_analyst` \| `ml_engineer` | yes |  |
| `level` | query | `internship` \| `junior` | yes |  |
| `market` | query | `egypt` \| `remote` \| `both` | yes |  |
| `limit` | query | integer | no | 1 to 100, default 20 |
| `cursor` | query | string | no | `next_cursor` of the previous page |

**Response 200**: [`JobPage`](#jobpage)

Example

```json
{
  "items": [
    {
      "job_id": "cccccccc-aaaa-4bbb-8ccc-000000000001",
      "title": "Junior Data Analyst",
      "company": "Example Co",
      "market": "egypt",
      "level": "junior",
      "source": "wuzzuf",
      "url": "https://example.com/jobs/1",
      "posted_at": "2026-12-18",
      "match_percent": 67,
      "missing_skill_ids": [
        "power_bi"
      ]
    }
  ],
  "next_cursor": null
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

## Roadmap

### POST /me/roadmap

**Create my roadmap.** The AI Service returns skills, resources and hours. The backend splits them into weeks and daily tasks in code, then saves the plan.

Role: **Student** · Used by: Mobile · Works with: DB + AI: `POST /v1/roadmap/generate`

- `total_weeks = ceil(total hours / (hours_per_day * days_per_week))`.
- The example shows only week 1 of 6.

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `hours_per_day` | number | yes | Proposed limits. 0.5 to 12 |
| `days_per_week` | integer | yes | 1 to 7 |
| `replace` | boolean | no | Default `false`. `true` replaces the active roadmap and its remaining plan |

Example

```json
{
  "hours_per_day": 2,
  "days_per_week": 5
}
```

**Response 201**: [`Roadmap`](#roadmap)

Example

```json
{
  "roadmap_id": "77777777-aaaa-4bbb-8ccc-000000000001",
  "career_id": "data_analyst",
  "level": "junior",
  "market": "both",
  "hours_per_day": 2,
  "days_per_week": 5,
  "total_weeks": 6,
  "explanation": "Start with Power BI, then deepen SQL.",
  "outdated": false,
  "created_at": "2026-12-23T10:15:00Z",
  "model_version": "learning-wf-1.0",
  "weeks": [
    {
      "week": 1,
      "modules": [
        {
          "module_id": "77777777-aaaa-4bbb-8ccc-000000000010",
          "skill_id": "power_bi",
          "title": "Power BI basics",
          "lessons": [
            {
              "lesson_id": "77777777-aaaa-4bbb-8ccc-000000000020",
              "title": "Load and shape data",
              "resource": {
                "type": "video",
                "title": "Getting started",
                "url": "https://example.com/power-bi",
                "duration_min": 45
              },
              "tasks": [
                {
                  "task_id": "88888888-aaaa-4bbb-8ccc-000000000001",
                  "day": 1,
                  "type": "lesson",
                  "minutes": 45,
                  "status": "todo",
                  "quiz_id": null
                },
                {
                  "task_id": "88888888-aaaa-4bbb-8ccc-000000000002",
                  "day": 1,
                  "type": "quiz",
                  "minutes": 15,
                  "status": "todo",
                  "quiz_id": "99999999-aaaa-4bbb-8ccc-000000000001"
                }
              ]
            }
          ]
        }
      ]
    }
  ]
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `GAP_REPORT_NOT_FOUND` | The student has no gap report yet |
| 409 | `GAP_REPORT_OUTDATED` | Skills or target changed after the report |
| 409 | `ROADMAP_ALREADY_EXISTS` | There is an active roadmap and `replace` is not `true` |
| 409 | `ROADMAP_NO_GAPS` | Every Top 10 skill is already strong |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |
| 502 | `AI_SERVICE_BAD_RESPONSE` | The AI Service answer does not match its contract. Nothing was saved |
| 503 | `AI_SERVICE_UNAVAILABLE` | The AI Service or the LLM is down after its retries |
| 504 | `AI_SERVICE_TIMEOUT` | The AI Service did not answer in time |

### GET /me/roadmap

**Get my active roadmap.** The full plan with the status of every task.

Role: **Student** · Used by: Mobile · Works with: DB

**Response 200**: [`Roadmap`](#roadmap)

Example

```json
{
  "roadmap_id": "77777777-aaaa-4bbb-8ccc-000000000001",
  "career_id": "data_analyst",
  "level": "junior",
  "market": "both",
  "hours_per_day": 2,
  "days_per_week": 5,
  "total_weeks": 6,
  "explanation": "Start with Power BI, then deepen SQL.",
  "outdated": false,
  "created_at": "2026-12-23T10:15:00Z",
  "model_version": "learning-wf-1.0",
  "weeks": [
    {
      "week": 1,
      "modules": [
        {
          "module_id": "77777777-aaaa-4bbb-8ccc-000000000010",
          "skill_id": "power_bi",
          "title": "Power BI basics",
          "lessons": [
            {
              "lesson_id": "77777777-aaaa-4bbb-8ccc-000000000020",
              "title": "Load and shape data",
              "resource": {
                "type": "video",
                "title": "Getting started",
                "url": "https://example.com/power-bi",
                "duration_min": 45
              },
              "tasks": [
                {
                  "task_id": "88888888-aaaa-4bbb-8ccc-000000000001",
                  "day": 1,
                  "type": "lesson",
                  "minutes": 45,
                  "status": "todo",
                  "quiz_id": null
                },
                {
                  "task_id": "88888888-aaaa-4bbb-8ccc-000000000002",
                  "day": 1,
                  "type": "quiz",
                  "minutes": 15,
                  "status": "todo",
                  "quiz_id": "99999999-aaaa-4bbb-8ccc-000000000001"
                }
              ]
            }
          ]
        }
      ]
    }
  ]
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `ROADMAP_NOT_FOUND` | The student has no roadmap yet |

### GET /me/plan/week/{week}

**Get one week of the plan.** The same week object as in the roadmap.

Role: **Student** · Used by: Mobile · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `week` | path | integer | yes |  |

**Response 200**: [`PlanWeek`](#planweek)

Example

```json
{
  "week": 1,
  "modules": [
    {
      "module_id": "77777777-aaaa-4bbb-8ccc-000000000010",
      "skill_id": "power_bi",
      "title": "Power BI basics",
      "lessons": [
        {
          "lesson_id": "77777777-aaaa-4bbb-8ccc-000000000020",
          "title": "Load and shape data",
          "resource": {
            "type": "video",
            "title": "Getting started",
            "url": "https://example.com/power-bi",
            "duration_min": 45
          },
          "tasks": [
            {
              "task_id": "88888888-aaaa-4bbb-8ccc-000000000001",
              "day": 1,
              "type": "lesson",
              "minutes": 45,
              "status": "todo",
              "quiz_id": null
            },
            {
              "task_id": "88888888-aaaa-4bbb-8ccc-000000000002",
              "day": 1,
              "type": "quiz",
              "minutes": 15,
              "status": "todo",
              "quiz_id": "99999999-aaaa-4bbb-8ccc-000000000001"
            }
          ]
        }
      ]
    }
  ]
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `ROADMAP_NOT_FOUND` | The student has no roadmap yet |
| 404 | `NOT_FOUND` | The record does not exist or belongs to another user |

### POST /tasks/{task_id}/complete

**Mark a task as done.** For `lesson`, `task` and `project` tasks. No request body.

Role: **Student** · Used by: Mobile · Works with: DB

- Safe to repeat: a task that is already done returns the same 200 and is counted once.

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `task_id` | path | uuid | yes |  |

**Response 200**: [`TaskCompleted`](#taskcompleted)

Example

```json
{
  "task_id": "88888888-aaaa-4bbb-8ccc-000000000001",
  "status": "done",
  "completed_at": "2026-12-23T10:15:00Z",
  "progress_percent": 2.5,
  "replanned": false
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `NOT_FOUND` | The record does not exist or belongs to another user |
| 409 | `TASK_REQUIRES_QUIZ` | A quiz task is completed by submitting its quiz |

### GET /quizzes/{quiz_id}

**Get the questions of a quiz.** Questions without the answers.

Role: **Student** · Used by: Mobile · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `quiz_id` | path | uuid | yes |  |

**Response 200**: [`Quiz`](#quiz)

Example

```json
{
  "quiz_id": "99999999-aaaa-4bbb-8ccc-000000000001",
  "lesson_id": "77777777-aaaa-4bbb-8ccc-000000000020",
  "skill_id": "power_bi",
  "questions": [
    {
      "question_id": "55555555-aaaa-4bbb-8ccc-000000000001",
      "skill_id": "power_bi",
      "difficulty": "easy",
      "text": "Where do you clean data in Power BI?",
      "options": [
        {
          "option_id": "a",
          "text": "Power Query"
        },
        {
          "option_id": "b",
          "text": "Report view"
        }
      ]
    }
  ]
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `NOT_FOUND` | The record does not exist or belongs to another user |

### POST /quizzes/{quiz_id}/submit

**Submit a quiz.** Saves a new attempt, completes the quiz task and applies the progress rules.

Role: **Student** · Used by: Mobile · Works with: DB

- Every attempt is kept.
- `skill_level` is set only when the level changed.

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `quiz_id` | path | uuid | yes |  |

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `answers` | array of object | yes | One entry for every question |
| `answers[].question_id` | uuid | yes |  |
| `answers[].option_id` | string or null | yes | `null` for a skipped question |

Example

```json
{
  "answers": [
    {
      "question_id": "55555555-aaaa-4bbb-8ccc-000000000001",
      "option_id": "b"
    }
  ]
}
```

**Response 200**: [`QuizResult`](#quizresult)

Example

```json
{
  "quiz_id": "99999999-aaaa-4bbb-8ccc-000000000001",
  "attempt_number": 1,
  "score_percent": 0,
  "answers": [
    {
      "question_id": "55555555-aaaa-4bbb-8ccc-000000000001",
      "selected_option_id": "b",
      "correct_option_id": "a",
      "is_correct": false,
      "explanation": "Power Query is where data is cleaned."
    }
  ],
  "review_suggested": true,
  "skill_level": null,
  "progress_percent": 5
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `NOT_FOUND` | The record does not exist or belongs to another user |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

## Progress

### GET /me/progress

**Get my progress.** Percentages, schedule status and review suggestions. Rules only, no LLM.

Role: **Student** · Used by: Mobile · Works with: DB

**Response 200**: [`Progress`](#progress)

Example

```json
{
  "roadmap_id": "77777777-aaaa-4bbb-8ccc-000000000001",
  "progress_percent": 5,
  "completed_tasks": 2,
  "total_tasks": 40,
  "current_week": 1,
  "total_weeks": 6,
  "behind_schedule": false,
  "overdue_tasks": 0,
  "skills": [
    {
      "skill_id": "sql",
      "level": "intermediate",
      "estimated": false,
      "target_level": "advanced"
    }
  ],
  "review_suggestions": [
    {
      "skill_id": "power_bi",
      "lesson_id": "77777777-aaaa-4bbb-8ccc-000000000020",
      "quiz_id": "99999999-aaaa-4bbb-8ccc-000000000001",
      "last_score_percent": 0
    }
  ]
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `ROADMAP_NOT_FOUND` | The student has no roadmap yet |

## Chat

### POST /chat/sessions

**Start a chat session.** No request body.

Role: **Student** · Used by: Mobile · Works with: DB

**Response 201**: [`ChatSession`](#chatsession)

Example

```json
{
  "session_id": "aaaaaaaa-aaaa-4bbb-8ccc-000000000001",
  "title": null,
  "created_at": "2026-12-23T10:15:00Z",
  "last_message_at": null
}
```

### GET /chat/sessions

**List my chat sessions.** Newest first.

Role: **Student** · Used by: Mobile · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `limit` | query | integer | no | 1 to 100, default 20 |
| `cursor` | query | string | no | `next_cursor` of the previous page |

**Response 200**: [`ChatSessionPage`](#chatsessionpage)

Example

```json
{
  "items": [
    {
      "session_id": "aaaaaaaa-aaaa-4bbb-8ccc-000000000001",
      "title": "Data analyst skills",
      "created_at": "2026-12-23T10:15:00Z",
      "last_message_at": "2026-12-23T10:15:00Z"
    }
  ],
  "next_cursor": null
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### GET /chat/sessions/{session_id}

**Get a session with its messages.** The first page has the latest messages. Use the cursor for older ones.

Role: **Student** · Used by: Mobile · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `session_id` | path | uuid | yes |  |
| `limit` | query | integer | no | 1 to 100, default 20 |
| `cursor` | query | string | no | `next_cursor` of the previous page |

**Response 200**: [`ChatSessionDetail`](#chatsessiondetail)

Example

```json
{
  "session_id": "aaaaaaaa-aaaa-4bbb-8ccc-000000000001",
  "title": "Data analyst skills",
  "created_at": "2026-12-23T10:15:00Z",
  "messages": [
    {
      "message_id": "bbbbbbbb-aaaa-4bbb-8ccc-000000000001",
      "role": "user",
      "content": "ايه أكتر مهارة مطلوبة للـ data analyst؟",
      "sources": [],
      "quick_replies": [],
      "no_data": false,
      "created_at": "2026-12-23T10:15:00Z"
    },
    {
      "message_id": "bbbbbbbb-aaaa-4bbb-8ccc-000000000002",
      "role": "assistant",
      "content": "أكتر مهارة مطلوبة هي SQL: موجودة في 72% من الوظايف.",
      "sources": [
        {
          "title": "Skill demand, Egypt + Remote",
          "url": null,
          "type": "market_data",
          "date": "2026-12-01"
        }
      ],
      "quick_replies": [
        "إزاي أتعلم SQL؟"
      ],
      "no_data": false,
      "created_at": "2026-12-23T10:15:04Z"
    }
  ],
  "next_cursor": null
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `NOT_FOUND` | The record does not exist or belongs to another user |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### POST /chat/sessions/{session_id}/messages

**Send a message.** Returns the full reply, without streaming.

Role: **Student** · Used by: Mobile · Works with: DB + AI: `POST /v1/chat`

- If the AI call fails, the message does not count toward the daily limit (proposed).

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `session_id` | path | uuid | yes |  |

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `text` | string | yes | Any language. 1-2000 characters |
| `client_message_id` | uuid | yes | Made by the app. Sending the same id again returns the saved reply |

Example

```json
{
  "text": "ايه أكتر مهارة مطلوبة للـ data analyst؟",
  "client_message_id": "dddddddd-aaaa-4bbb-8ccc-000000000001"
}
```

**Response 200**: [`ChatReply`](#chatreply)

Example

```json
{
  "user_message": {
    "message_id": "bbbbbbbb-aaaa-4bbb-8ccc-000000000001",
    "role": "user",
    "content": "ايه أكتر مهارة مطلوبة للـ data analyst؟",
    "sources": [],
    "quick_replies": [],
    "no_data": false,
    "created_at": "2026-12-23T10:15:00Z"
  },
  "reply": {
    "message_id": "bbbbbbbb-aaaa-4bbb-8ccc-000000000002",
    "role": "assistant",
    "content": "أكتر مهارة مطلوبة هي SQL: موجودة في 72% من الوظايف.",
    "sources": [
      {
        "title": "Skill demand, Egypt + Remote",
        "url": null,
        "type": "market_data",
        "date": "2026-12-01"
      }
    ],
    "quick_replies": [
      "إزاي أتعلم SQL؟"
    ],
    "no_data": false,
    "created_at": "2026-12-23T10:15:04Z"
  },
  "remaining_today": 29
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `NOT_FOUND` | The record does not exist or belongs to another user |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |
| 429 | `CHAT_DAILY_LIMIT` | The daily message limit is reached (about 30) |
| 502 | `AI_SERVICE_BAD_RESPONSE` | The AI Service answer does not match its contract. Nothing was saved |
| 503 | `CHAT_UNAVAILABLE` | The monthly LLM budget is used up |
| 503 | `AI_SERVICE_UNAVAILABLE` | The AI Service or the LLM is down after its retries |
| 504 | `AI_SERVICE_TIMEOUT` | The AI Service did not answer in time |

## Admin

### GET /admin/users

**List users.** Summaries only. Never CV files or chat history.

Role: **Admin** · Used by: Dashboard · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `account_status` | query | `active` \| `deactivated` | no |  |
| `onboarding_status` | query | `not_started` \| `in_progress` \| `completed` | no |  |
| `registered_from` | query | date | no |  |
| `registered_to` | query | date | no |  |
| `limit` | query | integer | no | 1 to 100, default 20 |
| `cursor` | query | string | no | `next_cursor` of the previous page |

**Response 200**: [`AdminUserPage`](#adminuserpage)

Example

```json
{
  "items": [
    {
      "id": "7c1f3a52-0b1e-4c57-9a55-2f6f0c1d8e10",
      "full_name": "Sara Ahmed",
      "email": "sara@example.com",
      "role": "student",
      "account_status": "active",
      "onboarding_status": "completed",
      "created_at": "2026-12-23T10:15:00Z",
      "last_login_at": "2026-12-23T10:15:00Z"
    }
  ],
  "next_cursor": null
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### PATCH /admin/users/{user_id}

**Deactivate or reactivate a user.** Deactivating also revokes all refresh tokens of the user.

Role: **Admin** · Used by: Dashboard · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `user_id` | path | uuid | yes |  |

**Request body** (`application/json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `account_status` | `active` \| `deactivated` | yes |  |

Example

```json
{
  "account_status": "deactivated"
}
```

**Response 200**: [`AdminUser`](#adminuser)

Example

```json
{
  "id": "7c1f3a52-0b1e-4c57-9a55-2f6f0c1d8e10",
  "full_name": "Sara Ahmed",
  "email": "sara@example.com",
  "role": "student",
  "account_status": "deactivated",
  "onboarding_status": "completed",
  "created_at": "2026-12-23T10:15:00Z",
  "last_login_at": "2026-12-23T10:15:00Z"
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 404 | `NOT_FOUND` | The record does not exist or belongs to another user |
| 409 | `ROLE_SELF_ACTION` | An Admin cannot deactivate their own account |
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### GET /admin/analytics/users

**User analytics.** Registrations, activity and onboarding.

Role: **Admin** · Used by: Dashboard · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `from` | query | date | no | Default: 30 days ago |
| `to` | query | date | no | Default: today |

**Response 200**: [`UserAnalytics`](#useranalytics)

Example

```json
{
  "total_users": 120,
  "new_users": 18,
  "active_users": 64,
  "onboarding": {
    "not_started": 10,
    "in_progress": 25,
    "completed": 85
  },
  "daily": [
    {
      "date": "2026-12-22",
      "new_users": 3,
      "active_users": 21
    }
  ]
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### GET /admin/analytics/learning

**Learning analytics.** Roadmap progress and quiz scores, never per student.

Role: **Admin** · Used by: Dashboard · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `from` | query | date | no | Default: 30 days ago |
| `to` | query | date | no | Default: today |

**Response 200**: [`LearningAnalytics`](#learninganalytics)

Example

```json
{
  "active_roadmaps": 70,
  "average_progress_percent": 31.5,
  "completed_tasks": 910,
  "average_quiz_score_percent": 72.4,
  "by_career": [
    {
      "career_id": "data_analyst",
      "students": 34,
      "average_progress_percent": 35.2
    }
  ]
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### GET /admin/analytics/skill-demand

**Skill demand.** Read from the aggregated table.

Role: **Admin** · Used by: Dashboard · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `career` | query | `backend_developer` \| `data_analyst` \| `ml_engineer` | yes |  |
| `level` | query | `internship` \| `junior` | yes |  |
| `market` | query | `egypt` \| `remote` \| `both` | yes |  |

**Response 200**: [`SkillDemand`](#skilldemand)

Example

```json
{
  "career_id": "data_analyst",
  "level": "junior",
  "market": "egypt",
  "period_start": "2026-12-01",
  "items": [
    {
      "skill_id": "sql",
      "name_en": "SQL",
      "source": "wuzzuf",
      "job_count": 79,
      "demand_pct": 72.0
    }
  ]
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |
| 503 | `MARKET_DATA_UNAVAILABLE` | There is no market data for this career yet |

### GET /admin/analytics/market-trends

**Market trends.** Same body as `GET /market/trends`.

Role: **Admin** · Used by: Dashboard · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `career` | query | `backend_developer` \| `data_analyst` \| `ml_engineer` | yes |  |
| `level` | query | `internship` \| `junior` | yes |  |
| `market` | query | `egypt` \| `remote` \| `both` | yes |  |

**Response 200**: [`Trends`](#trends)

Example

```json
{
  "career_id": "data_analyst",
  "level": "junior",
  "market": "egypt",
  "items": [
    {
      "skill_id": "power_bi",
      "name_en": "Power BI",
      "source": "wuzzuf",
      "demand_pct": 58.0,
      "job_count": 64,
      "trend_available": true,
      "previous_demand_pct": 51.0,
      "direction": "rising",
      "period_start": "2026-12-01"
    },
    {
      "skill_id": "tableau",
      "name_en": "Tableau",
      "source": "wuzzuf",
      "demand_pct": 14.0,
      "job_count": 15,
      "trend_available": false,
      "previous_demand_pct": null,
      "direction": null,
      "period_start": "2026-12-01"
    }
  ]
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |
| 503 | `MARKET_DATA_UNAVAILABLE` | There is no market data for this career yet |

### GET /admin/analytics/system

**System health and AI usage.** Request counts, errors, latency and AI cost.

Role: **Admin** · Used by: Dashboard · Works with: DB

**Parameters**

| Name | In | Type | Required | Notes |
|---|---|---|---|---|
| `from` | query | date | no | Default: 30 days ago |
| `to` | query | date | no | Default: today |

**Response 200**: [`SystemMetrics`](#systemmetrics)

Example

```json
{
  "services": [
    {
      "name": "backend",
      "request_count": 10450,
      "error_count": 12,
      "p95_latency_ms": 210
    }
  ],
  "ai_calls": [
    {
      "endpoint": "/v1/chat",
      "model": "example-model",
      "calls": 320,
      "errors": 4,
      "p95_latency_ms": 4200,
      "tokens": 512000,
      "cost_usd": 1.85
    }
  ]
}
```

**Errors**

| HTTP | Code | When |
|---|---|---|
| 422 | `VALIDATION_ERROR` | A field is missing, has the wrong type or format, or is outside its limits |

### GET /admin/analytics/model-metrics

**Model quality metrics.** Results of the `ml/eval` scripts per version.

Role: **Admin** · Used by: Dashboard · Works with: DB

**Response 200**: [`ModelMetrics`](#modelmetrics)

Example

```json
{
  "items": [
    {
      "metric": "skill_extraction_micro_f1",
      "value": 0.78,
      "target": 0.75,
      "model_version": "extractor-1.0",
      "measured_at": "2026-12-23T10:15:00Z"
    }
  ]
}
```

## System

### GET /health

**Health check.** For Docker and the reverse proxy. Shows no internal details.

Role: **Guest** · Used by: Ops · Works with: DB

**Response 200**: [`Health`](#health)

Example

```json
{
  "status": "ok",
  "database": "ok",
  "ai_service": "ok"
}
```

## Shared objects

### SkillLevel

One of: `beginner` \| `intermediate` \| `advanced`

### CareerId

One of: `backend_developer` \| `data_analyst` \| `ml_engineer`

### TargetLevel

One of: `internship` \| `junior`

### Market

One of: `egypt` \| `remote` \| `both`

### OnboardingStatus

One of: `not_started` \| `in_progress` \| `completed`

### UserSummary

| Field | Type | Required | Notes |
|---|---|---|---|
| `id` | uuid | yes |  |
| `full_name` | string | yes |  |
| `email` | email | yes |  |
| `role` | `student` \| `admin` | yes |  |
| `onboarding_status` | `not_started` \| `in_progress` \| `completed` | yes |  |

### AuthSession

| Field | Type | Required | Notes |
|---|---|---|---|
| `access_token` | string | yes | JWT, sent as `Authorization: Bearer` |
| `refresh_token` | string | yes | Opaque, single use |
| `token_type` | `Bearer` | yes |  |
| `expires_in` | integer | yes | Access token lifetime in seconds |
| `user` | object `UserSummary` | yes |  |

### TokenPair

| Field | Type | Required | Notes |
|---|---|---|---|
| `access_token` | string | yes |  |
| `refresh_token` | string | yes | New token. The one that was sent no longer works |
| `token_type` | `Bearer` | yes |  |
| `expires_in` | integer | yes | Seconds |

### BasicInfo

| Field | Type | Required | Notes |
|---|---|---|---|
| `full_name` | string | yes | 2-100 characters |
| `phone` | string or null | yes | International format. Never sent to the AI Service |
| `city` | string or null | yes | up to 100 characters |
| `country` | string or null | yes | up to 100 characters |
| `university` | string or null | yes | up to 150 characters |
| `faculty` | string or null | yes | up to 150 characters |
| `major` | string or null | yes | up to 150 characters |
| `academic_status` | `student` \| `fresh_graduate` \| `graduate` \| null | yes |  |
| `graduation_year` | integer or null | yes |  |
| `preferred_language` | `en` \| `ar` | yes |  |
| `headline` | string or null | yes | up to 160 characters |
| `linkedin_url` | URL or null | yes |  |
| `github_url` | URL or null | yes |  |
| `portfolio_url` | URL or null | yes |  |

### EducationInput

| Field | Type | Required | Notes |
|---|---|---|---|
| `institution` | string | yes | 1-150 characters |
| `degree` | `high_school` \| `diploma` \| `bachelor` \| `master` \| `phd` \| `other` | yes |  |
| `field_of_study` | string or null | no | up to 150 characters |
| `start_date` | string | yes | Month and year, `YYYY-MM` |
| `end_date` | string or null | no | `YYYY-MM`, on or after `start_date`. An expected date is allowed |
| `is_current` | boolean | no | Default `false` |
| `grade` | string or null | no | up to 50 characters |

### ExperienceInput

| Field | Type | Required | Notes |
|---|---|---|---|
| `title` | string | yes | 1-150 characters |
| `organization` | string | yes | 1-150 characters |
| `type` | `internship` \| `full_time` \| `part_time` \| `freelance` \| `volunteer` \| `training` | yes |  |
| `start_date` | string | yes | Month and year, `YYYY-MM` |
| `end_date` | string or null | no | `YYYY-MM`, on or after `start_date` |
| `is_current` | boolean | no | Default `false` |
| `description` | string or null | no | up to 1000 characters |
| `skill_ids` | array of string | no |  |

### ProjectInput

| Field | Type | Required | Notes |
|---|---|---|---|
| `title` | string | yes | 1-150 characters |
| `description` | string or null | no | up to 1000 characters |
| `skill_ids` | array of string | no |  |
| `link` | URL or null | no | GitHub or demo link |
| `date` | string or null | no | Month and year, `YYYY-MM` |

### UserSkill

| Field | Type | Required | Notes |
|---|---|---|---|
| `skill_id` | string | yes | Taxonomy id, e.g. `sql` |
| `name_en` | string | yes |  |
| `name_ar` | string | yes |  |
| `level` | `beginner` \| `intermediate` \| `advanced` | yes |  |
| `source` | `cv` \| `manual` \| `assessment` | yes |  |
| `estimated` | boolean | yes | `true` until an assessment measures the skill |
| `confidence` | number or null | yes | CV skills only. 0 to 1 |
| `evidence` | string or null | yes | Where the CV shows the skill. CV skills only |
| `updated_at` | date-time | yes |  |

### UserSkillList

| Field | Type | Required | Notes |
|---|---|---|---|
| `items` | array of object `UserSkill` | yes |  |

### TaxonomySkill

| Field | Type | Required | Notes |
|---|---|---|---|
| `skill_id` | string | yes | Taxonomy id, e.g. `sql` |
| `name_en` | string | yes |  |
| `name_ar` | string | yes |  |
| `category` | string | yes |  |

### TaxonomySkillList

| Field | Type | Required | Notes |
|---|---|---|---|
| `items` | array of object `TaxonomySkill` | yes |  |

### Interest

| Field | Type | Required | Notes |
|---|---|---|---|
| `interest_id` | string | yes |  |
| `name_en` | string | yes |  |
| `name_ar` | string | yes |  |

### InterestList

| Field | Type | Required | Notes |
|---|---|---|---|
| `items` | array of object `Interest` | yes |  |

### Target

| Field | Type | Required | Notes |
|---|---|---|---|
| `level` | `internship` \| `junior` or null | yes |  |
| `market` | `egypt` \| `remote` \| `both` or null | yes |  |
| `career_id` | `backend_developer` \| `data_analyst` \| `ml_engineer` or null | yes |  |
| `updated_at` | date-time or null | yes |  |

### CvAccepted

| Field | Type | Required | Notes |
|---|---|---|---|
| `upload_id` | uuid | yes |  |
| `status` | `processing` | yes |  |

### CvDraft

What the AI Service extracted. Nothing here is in the profile yet.

| Field | Type | Required | Notes |
|---|---|---|---|
| `skills` | array of object | yes |  |
| `skills[].skill_id` | string | yes | Taxonomy id, e.g. `sql` |
| `skills[].name_en` | string | yes |  |
| `skills[].level` | `beginner` \| `intermediate` \| `advanced` | yes |  |
| `skills[].estimated` | boolean | yes | Always `true` here |
| `skills[].confidence` | number | yes | 0 to 1 |
| `skills[].evidence` | string | yes |  |
| `skills[].suggested` | boolean | yes | `true` when confidence is below 0.85. Not pre-selected in the app |
| `unmatched_skills` | array of string | yes | Found in the CV, not in the taxonomy. Shown for information, cannot be saved |
| `education` | array of object `EducationInput` | yes |  |
| `experience` | array of object `ExperienceInput` | yes |  |
| `projects` | array of object `ProjectInput` | yes |  |
| `model_version` | string | yes |  |

### CvStatus

`draft` is set only when `status` is `done`. `error` is set only when `status` is `failed`.

| Field | Type | Required | Notes |
|---|---|---|---|
| `upload_id` | uuid | yes |  |
| `status` | `processing` \| `done` \| `failed` \| `confirmed` | yes |  |
| `draft` | object `CvDraft` or null | yes |  |
| `error` | object or null | yes |  |
| `error.code` | `CV_NOT_PARSEABLE` \| `CV_TOO_MANY_PAGES` \| `CV_TIMEOUT` \| `AI_SERVICE_UNAVAILABLE` | yes |  |
| `error.message` | string | yes |  |
| `error.can_retry` | boolean | yes |  |

### CvInfo

| Field | Type | Required | Notes |
|---|---|---|---|
| `upload_id` | uuid | yes |  |
| `original_name` | string | yes |  |
| `file_type` | `pdf` \| `docx` | yes |  |
| `file_size` | integer | yes | Bytes |
| `status` | `processing` \| `done` \| `failed` \| `confirmed` | yes |  |
| `uploaded_at` | date-time | yes |  |
| `download_url` | URL | yes | Private link, valid for 5 minutes (proposed) |
| `download_expires_at` | date-time | yes |  |

### CareerList

| Field | Type | Required | Notes |
|---|---|---|---|
| `items` | array of object | yes |  |
| `items[].career_id` | `backend_developer` \| `data_analyst` \| `ml_engineer` | yes |  |
| `items[].name` | string | yes |  |
| `items[].description` | string | yes |  |

### CareerMatch

Shape to be confirmed in contract DF-5.

| Field | Type | Required | Notes |
|---|---|---|---|
| `items` | array of object | yes | up to 3 items |
| `items[].rank` | integer | yes | 1 to 3 |
| `items[].career_id` | `backend_developer` \| `data_analyst` \| `ml_engineer` | yes |  |
| `items[].name` | string | yes |  |
| `items[].label` | `strong` \| `good` \| `weak` | yes |  |
| `items[].suggested` | boolean | yes | `true` for rank 1 only |
| `items[].matched_skills` | array of object | yes |  |
| `items[].matched_skills[].skill_id` | string | yes | Taxonomy id, e.g. `sql` |
| `items[].matched_skills[].name_en` | string | yes |  |
| `items[].missing_skills` | array of object | yes |  |
| `items[].missing_skills[].skill_id` | string | yes | Taxonomy id, e.g. `sql` |
| `items[].missing_skills[].name_en` | string | yes |  |
| `items[].missing_skills[].demand_pct` | number | yes | 0 to 100 |
| `model_version` | string | yes |  |

### Question

The correct answer is never in this object. Shape to be confirmed in contract DF-1.

| Field | Type | Required | Notes |
|---|---|---|---|
| `question_id` | uuid | yes |  |
| `skill_id` | string | yes | Taxonomy id, e.g. `sql` |
| `difficulty` | `easy` \| `medium` \| `hard` | yes |  |
| `text` | string | yes |  |
| `options` | array of object | yes |  |
| `options[].option_id` | string | yes |  |
| `options[].text` | string | yes |  |

### Assessment

| Field | Type | Required | Notes |
|---|---|---|---|
| `assessment_id` | uuid | yes | The id of the attempt |
| `type` | `onboarding` \| `skill` | yes |  |
| `skill_ids` | array of string | yes |  |
| `questions` | array of object `Question` | yes |  |
| `started_at` | date-time | yes |  |

### AnswerReview

| Field | Type | Required | Notes |
|---|---|---|---|
| `question_id` | uuid | yes |  |
| `selected_option_id` | string or null | yes |  |
| `correct_option_id` | string | yes |  |
| `is_correct` | boolean | yes |  |
| `explanation` | string | yes |  |

### AssessmentResult

| Field | Type | Required | Notes |
|---|---|---|---|
| `assessment_id` | uuid | yes |  |
| `type` | `onboarding` \| `skill` | yes |  |
| `submitted_at` | date-time | yes |  |
| `skills` | array of object | yes |  |
| `skills[].skill_id` | string | yes | Taxonomy id, e.g. `sql` |
| `skills[].score_percent` | number | yes | 0 to 100 |
| `skills[].previous_level` | `beginner` \| `intermediate` \| `advanced` or null | yes |  |
| `skills[].measured_level` | `beginner` \| `intermediate` \| `advanced` | yes |  |
| `answers` | array of object `AnswerReview` | yes |  |
| `onboarding_status` | `not_started` \| `in_progress` \| `completed` | yes |  |

### OnboardingState

| Field | Type | Required | Notes |
|---|---|---|---|
| `onboarding_status` | `not_started` \| `in_progress` \| `completed` | yes |  |

### GapReport

Shape to be confirmed in contract DF-2.

| Field | Type | Required | Notes |
|---|---|---|---|
| `gap_report_id` | uuid | yes |  |
| `career_id` | `backend_developer` \| `data_analyst` \| `ml_engineer` | yes |  |
| `level` | `internship` \| `junior` | yes |  |
| `market` | `egypt` \| `remote` \| `both` | yes |  |
| `basis` | object | yes | The cell the numbers come from. Wider than the target when there were fewer than about 30 jobs |
| `basis.levels` | array of `internship` \| `junior` | yes |  |
| `basis.markets` | array of `egypt` \| `remote` | yes |  |
| `basis.job_count` | integer | yes |  |
| `basis.sources` | array of string | yes |  |
| `basis.period_start` | date | yes |  |
| `items` | array of object | yes | Top 10 skills, highest priority first. up to 10 items |
| `items[].skill_id` | string | yes | Taxonomy id, e.g. `sql` |
| `items[].name_en` | string | yes |  |
| `items[].demand_pct` | number | yes | Share of jobs that ask for the skill. 0 to 100 |
| `items[].current_level` | `beginner` \| `intermediate` \| `advanced` or null | yes |  |
| `items[].estimated` | boolean or null | yes | `null` when the skill is missing |
| `items[].target_level` | `beginner` \| `intermediate` \| `advanced` | yes |  |
| `items[].distance` | integer | yes | 0 to 3 |
| `items[].status` | `missing` \| `weak` \| `strong` | yes |  |
| `items[].priority` | number | yes | `demand_pct / 100 * distance` |
| `also_requested` | array of object | yes | Other skills above 15% demand. No priority |
| `also_requested[].skill_id` | string | yes | Taxonomy id, e.g. `sql` |
| `also_requested[].name_en` | string | yes |  |
| `also_requested[].demand_pct` | number | yes | 0 to 100 |
| `explanation` | string or null | yes | `null` when the LLM call failed. The numbers are still valid |
| `outdated` | boolean | yes | `true` when skills or target changed after the report was created |
| `created_at` | date-time | yes |  |
| `model_version` | string | yes |  |

### Trends

| Field | Type | Required | Notes |
|---|---|---|---|
| `career_id` | `backend_developer` \| `data_analyst` \| `ml_engineer` | yes |  |
| `level` | `internship` \| `junior` | yes |  |
| `market` | `egypt` \| `remote` \| `both` | yes |  |
| `items` | array of object | yes |  |
| `items[].skill_id` | string | yes | Taxonomy id, e.g. `sql` |
| `items[].name_en` | string | yes |  |
| `items[].source` | string | yes | Trends compare the same source only |
| `items[].demand_pct` | number | yes | 0 to 100 |
| `items[].job_count` | integer | yes |  |
| `items[].trend_available` | boolean | yes |  |
| `items[].previous_demand_pct` | number or null | yes | 4 weeks before. `null` when `trend_available` is `false`. 0 to 100 |
| `items[].direction` | `rising` \| `falling` \| `stable` \| null | yes |  |
| `items[].period_start` | date | yes |  |

### JobPage

| Field | Type | Required | Notes |
|---|---|---|---|
| `items` | array of object | yes |  |
| `items[].job_id` | uuid | yes |  |
| `items[].title` | string | yes |  |
| `items[].company` | string or null | yes |  |
| `items[].market` | `egypt` \| `remote` | yes |  |
| `items[].level` | `internship` \| `junior` | yes |  |
| `items[].source` | string | yes |  |
| `items[].url` | URL | yes |  |
| `items[].posted_at` | date or null | yes |  |
| `items[].match_percent` | number | yes | Share of the job's skills the student has. 0 to 100 |
| `items[].missing_skill_ids` | array of string | yes |  |
| `next_cursor` | string or null | yes |  |

### Resource

| Field | Type | Required | Notes |
|---|---|---|---|
| `type` | `video` \| `article` \| `course` \| `documentation` \| `exercise` | yes |  |
| `title` | string | yes |  |
| `url` | URL | yes |  |
| `duration_min` | integer | yes |  |

### Task

| Field | Type | Required | Notes |
|---|---|---|---|
| `task_id` | uuid | yes |  |
| `day` | integer | yes | Study day inside the week. 1 to 7 |
| `type` | `lesson` \| `quiz` \| `task` \| `project` | yes |  |
| `minutes` | integer | yes |  |
| `status` | `todo` \| `done` | yes |  |
| `quiz_id` | uuid or null | yes | Set only when `type` is `quiz` |

### Lesson

| Field | Type | Required | Notes |
|---|---|---|---|
| `lesson_id` | uuid | yes |  |
| `title` | string | yes |  |
| `resource` | object `Resource` or null | yes |  |
| `tasks` | array of object `Task` | yes |  |

### Module

| Field | Type | Required | Notes |
|---|---|---|---|
| `module_id` | uuid | yes |  |
| `skill_id` | string | yes | Taxonomy id, e.g. `sql` |
| `title` | string | yes |  |
| `lessons` | array of object `Lesson` | yes |  |

### PlanWeek

| Field | Type | Required | Notes |
|---|---|---|---|
| `week` | integer | yes |  |
| `modules` | array of object `Module` | yes |  |

### Roadmap

Shape to be confirmed in contract BF-4.

| Field | Type | Required | Notes |
|---|---|---|---|
| `roadmap_id` | uuid | yes |  |
| `career_id` | `backend_developer` \| `data_analyst` \| `ml_engineer` | yes |  |
| `level` | `internship` \| `junior` | yes |  |
| `market` | `egypt` \| `remote` \| `both` | yes |  |
| `hours_per_day` | number | yes |  |
| `days_per_week` | integer | yes |  |
| `total_weeks` | integer | yes |  |
| `explanation` | string or null | yes |  |
| `outdated` | boolean | yes | `true` when the target or the gap changed after it was created |
| `created_at` | date-time | yes |  |
| `model_version` | string | yes |  |
| `weeks` | array of object `PlanWeek` | yes |  |

### TaskCompleted

| Field | Type | Required | Notes |
|---|---|---|---|
| `task_id` | uuid | yes |  |
| `status` | `done` | yes |  |
| `completed_at` | date-time | yes |  |
| `progress_percent` | number | yes | 0 to 100 |
| `replanned` | boolean | yes | `true` when the remaining plan was redistributed. Reload the roadmap |

### Quiz

| Field | Type | Required | Notes |
|---|---|---|---|
| `quiz_id` | uuid | yes |  |
| `lesson_id` | uuid | yes |  |
| `skill_id` | string | yes | Taxonomy id, e.g. `sql` |
| `questions` | array of object `Question` | yes |  |

### QuizResult

| Field | Type | Required | Notes |
|---|---|---|---|
| `quiz_id` | uuid | yes |  |
| `attempt_number` | integer | yes |  |
| `score_percent` | number | yes | 0 to 100 |
| `answers` | array of object `AnswerReview` | yes |  |
| `review_suggested` | boolean | yes | `true` when the score is under 60% (proposed) |
| `skill_level` | object or null | yes |  |
| `skill_level.skill_id` | string | yes | Taxonomy id, e.g. `sql` |
| `skill_level.previous_level` | `beginner` \| `intermediate` \| `advanced` | yes |  |
| `skill_level.new_level` | `beginner` \| `intermediate` \| `advanced` | yes |  |
| `progress_percent` | number | yes | 0 to 100 |

### Progress

| Field | Type | Required | Notes |
|---|---|---|---|
| `roadmap_id` | uuid | yes |  |
| `progress_percent` | number | yes | Completed tasks / all tasks (proposed). 0 to 100 |
| `completed_tasks` | integer | yes |  |
| `total_tasks` | integer | yes |  |
| `current_week` | integer | yes |  |
| `total_weeks` | integer | yes |  |
| `behind_schedule` | boolean | yes |  |
| `overdue_tasks` | integer | yes |  |
| `skills` | array of object | yes |  |
| `skills[].skill_id` | string | yes | Taxonomy id, e.g. `sql` |
| `skills[].level` | `beginner` \| `intermediate` \| `advanced` | yes |  |
| `skills[].estimated` | boolean | yes |  |
| `skills[].target_level` | `beginner` \| `intermediate` \| `advanced` | yes |  |
| `review_suggestions` | array of object | yes |  |
| `review_suggestions[].skill_id` | string | yes | Taxonomy id, e.g. `sql` |
| `review_suggestions[].lesson_id` | uuid | yes |  |
| `review_suggestions[].quiz_id` | uuid | yes |  |
| `review_suggestions[].last_score_percent` | number | yes | 0 to 100 |

### ChatMessage

Shape to be confirmed in contracts BF-5 and DF-3.

| Field | Type | Required | Notes |
|---|---|---|---|
| `message_id` | uuid | yes |  |
| `role` | `user` \| `assistant` | yes |  |
| `content` | string | yes | Assistant text may contain simple Markdown (open question Q-20) |
| `sources` | array of object | yes |  |
| `sources[].title` | string | yes |  |
| `sources[].url` | URL or null | yes |  |
| `sources[].type` | `knowledge_base` \| `market_data` \| `profile` | yes |  |
| `sources[].date` | date or null | yes |  |
| `quick_replies` | array of string | yes |  |
| `no_data` | boolean | yes | `true` when the chatbot has no data to answer from |
| `created_at` | date-time | yes |  |

### ChatSession

| Field | Type | Required | Notes |
|---|---|---|---|
| `session_id` | uuid | yes |  |
| `title` | string or null | yes |  |
| `created_at` | date-time | yes |  |
| `last_message_at` | date-time or null | yes |  |

### ChatSessionPage

| Field | Type | Required | Notes |
|---|---|---|---|
| `items` | array of object `ChatSession` | yes |  |
| `next_cursor` | string or null | yes |  |

### ChatSessionDetail

| Field | Type | Required | Notes |
|---|---|---|---|
| `session_id` | uuid | yes |  |
| `title` | string or null | yes |  |
| `created_at` | date-time | yes |  |
| `messages` | array of object `ChatMessage` | yes | Newest page first, oldest message first inside the page |
| `next_cursor` | string or null | yes |  |

### ChatReply

| Field | Type | Required | Notes |
|---|---|---|---|
| `user_message` | object `ChatMessage` | yes |  |
| `reply` | object `ChatMessage` | yes |  |
| `remaining_today` | integer | yes | Messages left today |

### AdminUser

| Field | Type | Required | Notes |
|---|---|---|---|
| `id` | uuid | yes |  |
| `full_name` | string | yes |  |
| `email` | email | yes |  |
| `role` | `student` \| `admin` | yes |  |
| `account_status` | `active` \| `deactivated` | yes |  |
| `onboarding_status` | `not_started` \| `in_progress` \| `completed` | yes |  |
| `created_at` | date-time | yes |  |
| `last_login_at` | date-time or null | yes |  |

### AdminUserPage

| Field | Type | Required | Notes |
|---|---|---|---|
| `items` | array of object `AdminUser` | yes |  |
| `next_cursor` | string or null | yes |  |

### UserAnalytics

| Field | Type | Required | Notes |
|---|---|---|---|
| `total_users` | integer | yes |  |
| `new_users` | integer | yes |  |
| `active_users` | integer | yes | Signed in during the period |
| `onboarding` | object | yes |  |
| `onboarding.not_started` | integer | yes |  |
| `onboarding.in_progress` | integer | yes |  |
| `onboarding.completed` | integer | yes |  |
| `daily` | array of object | yes |  |
| `daily[].date` | date | yes |  |
| `daily[].new_users` | integer | yes |  |
| `daily[].active_users` | integer | yes |  |

### LearningAnalytics

| Field | Type | Required | Notes |
|---|---|---|---|
| `active_roadmaps` | integer | yes |  |
| `average_progress_percent` | number | yes |  |
| `completed_tasks` | integer | yes |  |
| `average_quiz_score_percent` | number or null | yes |  |
| `by_career` | array of object | yes |  |
| `by_career[].career_id` | `backend_developer` \| `data_analyst` \| `ml_engineer` | yes |  |
| `by_career[].students` | integer | yes |  |
| `by_career[].average_progress_percent` | number | yes |  |

### SkillDemand

| Field | Type | Required | Notes |
|---|---|---|---|
| `career_id` | `backend_developer` \| `data_analyst` \| `ml_engineer` | yes |  |
| `level` | `internship` \| `junior` | yes |  |
| `market` | `egypt` \| `remote` \| `both` | yes |  |
| `period_start` | date | yes |  |
| `items` | array of object | yes |  |
| `items[].skill_id` | string | yes | Taxonomy id, e.g. `sql` |
| `items[].name_en` | string | yes |  |
| `items[].source` | string | yes |  |
| `items[].job_count` | integer | yes |  |
| `items[].demand_pct` | number | yes | 0 to 100 |

### SystemMetrics

| Field | Type | Required | Notes |
|---|---|---|---|
| `services` | array of object | yes |  |
| `services[].name` | `backend` \| `ai-service` | yes |  |
| `services[].request_count` | integer | yes |  |
| `services[].error_count` | integer | yes |  |
| `services[].p95_latency_ms` | integer | yes |  |
| `ai_calls` | array of object | yes |  |
| `ai_calls[].endpoint` | string | yes |  |
| `ai_calls[].model` | string | yes |  |
| `ai_calls[].calls` | integer | yes |  |
| `ai_calls[].errors` | integer | yes |  |
| `ai_calls[].p95_latency_ms` | integer | yes |  |
| `ai_calls[].tokens` | integer | yes |  |
| `ai_calls[].cost_usd` | number | yes |  |

### ModelMetrics

| Field | Type | Required | Notes |
|---|---|---|---|
| `items` | array of object | yes |  |
| `items[].metric` | string | yes |  |
| `items[].value` | number | yes |  |
| `items[].target` | number | yes |  |
| `items[].model_version` | string | yes |  |
| `items[].measured_at` | date-time | yes |  |

### Health

| Field | Type | Required | Notes |
|---|---|---|---|
| `status` | `ok` \| `degraded` | yes |  |
| `database` | `ok` \| `down` | yes |  |
| `ai_service` | `ok` \| `down` | yes |  |

### Education

| Field | Type | Required | Notes |
|---|---|---|---|
| `education_id` | uuid | yes |  |
| `institution` | string | yes | 1-150 characters |
| `degree` | `high_school` \| `diploma` \| `bachelor` \| `master` \| `phd` \| `other` | yes |  |
| `field_of_study` | string or null | yes | up to 150 characters |
| `start_date` | string | yes | Month and year, `YYYY-MM` |
| `end_date` | string or null | yes | `YYYY-MM`, on or after `start_date`. An expected date is allowed |
| `is_current` | boolean | yes | Default `false` |
| `grade` | string or null | yes | up to 50 characters |

### Experience

| Field | Type | Required | Notes |
|---|---|---|---|
| `experience_id` | uuid | yes |  |
| `title` | string | yes | 1-150 characters |
| `organization` | string | yes | 1-150 characters |
| `type` | `internship` \| `full_time` \| `part_time` \| `freelance` \| `volunteer` \| `training` | yes |  |
| `start_date` | string | yes | Month and year, `YYYY-MM` |
| `end_date` | string or null | yes | `YYYY-MM`, on or after `start_date` |
| `is_current` | boolean | yes | Default `false` |
| `description` | string or null | yes | up to 1000 characters |
| `skill_ids` | array of string | yes |  |

### Project

| Field | Type | Required | Notes |
|---|---|---|---|
| `project_id` | uuid | yes |  |
| `title` | string | yes | 1-150 characters |
| `description` | string or null | yes | up to 1000 characters |
| `skill_ids` | array of string | yes |  |
| `link` | URL or null | yes | GitHub or demo link |
| `date` | string or null | yes | Month and year, `YYYY-MM` |

### EducationList

| Field | Type | Required | Notes |
|---|---|---|---|
| `items` | array of object `Education` | yes |  |

### ExperienceList

| Field | Type | Required | Notes |
|---|---|---|---|
| `items` | array of object `Experience` | yes |  |

### ProjectList

| Field | Type | Required | Notes |
|---|---|---|---|
| `items` | array of object `Project` | yes |  |

### Profile

| Field | Type | Required | Notes |
|---|---|---|---|
| `basic_info` | object `BasicInfo` | yes |  |
| `education` | array of object `Education` | yes |  |
| `experience` | array of object `Experience` | yes |  |
| `projects` | array of object `Project` | yes |  |
| `skills` | array of object `UserSkill` | yes |  |
| `interests` | array of object `Interest` | yes |  |
| `target` | object `Target` | yes |  |
| `onboarding_status` | `not_started` \| `in_progress` \| `completed` | yes |  |
| `completeness_percent` | integer | yes | 0 to 100 |
