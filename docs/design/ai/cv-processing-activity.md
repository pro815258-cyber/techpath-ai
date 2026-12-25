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
