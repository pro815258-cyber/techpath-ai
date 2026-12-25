# CV Processing: Activity Diagram

> **Sources:** AI decisions log (`AI-n`), the approved AI contract (`ai-api-contracts.md` §2, AI-115), the Profile graph (`profile-graph-v2.md`, AI-116..122), and the Backend error table (`docs/design/backend/05-errors-and-validation.md`).
> **Based on** Ahmed's draft in PR #10, updated to decisions up to AI-139.

```mermaid
flowchart TD
    A([Student uploads CV]) --> B{Backend: PDF or DOCX, signature OK, size ≤ 5 MB?}
    B -- No --> X1[Backend error: CV_INVALID_TYPE / CV_TOO_LARGE / CV_ENCRYPTED / CV_UNREADABLE]
    B -- Yes --> C[Backend stores the file privately and starts the 30 s clock]
    C --> D["Backend calls POST /v1/cv/extract<br/>file + file_type + full_name (redaction only)"]
    D --> E[AI: parse file to text + page count]
    E --> F{More than 5 pages, or DOCX over 15,000 chars?}
    F -- Yes --> X2[CV_TOO_MANY_PAGES]
    F -- No --> G{Text ≥ 200 characters?}
    G -- No --> X3[CV_NOT_PARSEABLE]
    G -- Yes --> H["Redact PII: email, phone, links, national ID,<br/>every part of full_name + phonetic match"]
    H --> I["One LLM call ≤ 15 s: skills with section + evidence,<br/>education, experience, projects"]
    I --> J{LLM result}
    J -- "Timeout, or 429/5xx after 1 retry,<br/>or zero skills" --> K["Fallback without LLM: find taxonomy names<br/>and aliases in the text. All skills suggested,<br/>Beginner, no projects or experience"]
    J -- Skills returned --> L[Verify evidence: drop any skill whose evidence is not in the text; log rejected_count]
    L --> M["Map to skill_id: alias 1.0, fuzzy ≥ 0.9.<br/>Unknown terms → unmatched_skills with 3 suggestions"]
    M --> N["Estimate level from section, highest wins:<br/>work/internship > project > list; other sections = Beginner.<br/>estimated = true"]
    K --> N
    N --> O["Assemble draft: suggested if confidence < 0.85,<br/>null for missing dates, skill_ids per experience/project,<br/>extraction_mode, model_version"]
    O --> P[Backend saves the draft]
    P --> Q["Student reviews: accept, edit or delete skills,<br/>picks a suggestion for unmatched terms, fills missing dates"]
    Q --> R[Student confirms]
    R --> S([Confirmed profile saved])
    C -. 30 s passed .-> X4[CV_TIMEOUT: student adds skills manually with autocomplete]
```

## Main rules
| Rule | Value | Source |
|---|---|---|
| Formats and size | PDF or DOCX, ≤ 5 MB, checked by the Backend | AI-24, Backend 05 |
| Page / length limit | ≤ 5 pages; DOCX ≤ 15,000 characters | AI-24, AI-122 |
| Minimum text | 200 characters, else `CV_NOT_PARSEABLE` | AI-24 |
| Total time | 30 s from upload, owned by the Backend. Past it: `CV_TIMEOUT` | AI-50, AI-99 |
| LLM call | One call, ≤ 15 s | AI-50 |
| Retry | Once, for 429/5xx only, **never after a timeout**. It lives in the LLM client | AI-50, AI-114 |
| LLM fails | The CV does not fail: Gazetteer fallback, `extraction_mode = fallback` | AI-120, AI-121 |
| PII | Redacted before the LLM. `full_name` is never stored or logged | AI-25, AI-98 |
| Evidence | A skill without verbatim evidence in the text is rejected. Review if rejections pass 5% | AI-19, AI-116 |
| Mapping | Alias 1.0, fuzzy 0.9 (5+ letters) plus the swapped-letters rule. Embedding only suggests the nearest 3; the student picks | AI-70, AI-87, AI-89 |
| Embedding API down in mapping | Continue with alias + fuzzy; unmatched terms come back without suggestions | AI-119 |
| Level | From the section, highest wins; no rule = Beginner; always `estimated = true` until the assessment | AI-26, AI-117, AI-118 |
| Suggested | `confidence < 0.85` → `suggested = true`, needs the student's review | AI-22 |
| Unmatched terms | Do not enter the gap until approved; then they become aliases | AI-23, AI-87 |
| Dates | Missing dates are `null`; the student fills them before confirming | AI-99 |

## Where errors show up
The AI-step codes (`CV_NOT_PARSEABLE`, `CV_TOO_MANY_PAGES`, `CV_TIMEOUT`, `AI_SERVICE_UNAVAILABLE`) appear in `error.code` inside the 200 response of `GET /me/cv/{upload_id}/status` (Backend 05). The upload checks (`CV_INVALID_TYPE`, `CV_TOO_LARGE`, ...) are returned directly by `POST /me/cv`.

## The draft's questions, now answered
| Question in the draft | Answer |
|---|---|
| Error codes for type, size, pages | Backend 05: `CV_INVALID_TYPE` 415, `CV_TOO_LARGE` 413, `CV_TOO_MANY_PAGES`, `CV_NOT_PARSEABLE` |
| Skills with no `skill_id` | `unmatched_skills: [{term, suggestions: [3 skill_id]}]` (AI-87, AI-122) |
| Can the student reject or edit suggested skills? | Yes, every skill is reviewed before confirming (AI-22, AI-27) |
| Upload and processing contract | `ai-api-contracts.md` §2 (AI-115) |

## What changed from the draft
1. The "continue with available extraction result" branch is removed: if the LLM does not answer there is no result. It is replaced by the Gazetteer fallback (AI-120).
2. Retry is for 429/5xx only, never after a timeout (AI-50).
3. Added: evidence check, unmatched terms with 3 suggestions, level from section, `full_name` for redaction, projects and null dates, `extraction_mode`.
# CV Processing — Activity Diagram

> Design note: This flow reflects the AI design decisions captured for the TechPath AI MVP. Confirm exact API names and validation error codes with the Backend team before merging.

```mermaid
flowchart TD
    A([Student selects CV]) --> B[Backend receives PDF or DOCX]
    B --> C{File type and size valid?}
    C -- No --> X[Reject upload and return validation error]
    C -- Yes --> D[Store file privately]
    D --> E[AI service extracts text]
    E --> F{Page count <= 5?}
    F -- No --> Y[Reject CV: page limit exceeded]
    F -- Yes --> G{Extracted text >= 200 characters?}
    G -- No --> Z[Return insufficient text; request manual entry]
    G -- Yes --> H[Redact personally identifiable information]
    H --> I[Send redacted text to LLM]
    I --> J{LLM response received within 15 seconds?}
    J -- No --> K{Retry available for 429 or 5xx?}
    K -- Yes --> I
    K -- No --> L{Total processing time <= 30 seconds?}
    L -- No --> M[Return CV_TIMEOUT and offer manual entry]
    L -- Yes --> N[Continue with available extraction result]
    J -- Yes --> O[Parse extracted skills and experience]
    N --> O
    O --> P[Map extracted skills to skill_id]
    P --> Q[Evaluate confidence for each skill]
    Q --> R{Confidence >= 0.85?}
    R -- Yes --> S[Mark skill as extracted]
    R -- No --> T[Mark skill as suggested for student review]
    S --> U[Build draft digital profile]
    T --> U
    U --> V[Student reviews and confirms profile]
    V --> W[Save confirmed profile]
    W --> END([Completed])
```

## Main rules

- Supported CV formats: PDF and DOCX.
- Maximum file size: 5 MB.
- Maximum document length: 5 pages.
- Minimum extracted text: 200 characters.
- Redact PII before sending text to the LLM.
- LLM timeout: 15 seconds; retry once for fast 429/5xx failures.
- Overall processing limit: 30 seconds. If exceeded, return `CV_TIMEOUT` and allow manual entry.
- Map recognized skills to the platform's `skill_id`.
- Skills with confidence below 0.85 are suggestions and require student review.
- The student reviews and confirms the generated profile before it is saved as confirmed data.

## Items to confirm with Backend

- Exact error codes for unsupported file type, oversized file, and page-limit rejection.
- Representation of skills that cannot be mapped to an existing `skill_id`.
- Whether a student can reject or edit individual suggested skills.
- Exact upload and processing API contract.
