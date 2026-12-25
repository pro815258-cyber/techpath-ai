# Career Matching — Sequence Diagram

> Design note: This sequence uses the MVP scope and matching formula captured in the AI design notes. Confirm endpoint names, database schema, and score normalization with Backend before merging.

```mermaid
sequenceDiagram
    actor Student
    participant UI as Frontend
    participant API as Backend API
    participant AI as AI Career Matching Service
    participant DB as PostgreSQL + pgvector
    participant Emb as Embedding Service
    participant LLM as LLM (optional explanation)

    Student->>UI: Request career recommendations
    UI->>API: Submit profile and request
    API->>AI: Start career matching
    AI->>DB: Load confirmed student skills
    DB-->>AI: Student skills
    AI->>DB: Load career skill-demand data
    DB-->>AI: Demand data for MVP careers
    Note over AI,DB: MVP careers: Backend Developer, Data Analyst, ML Engineer
    Note over AI,DB: Top 10 means the 10 most demanded skills per career

    loop For each MVP career
        AI->>AI: Calculate SkillOverlap score
        AI->>Emb: Request student profile embedding
        Emb-->>AI: Student embedding
        AI->>DB: Load career/job embeddings
        DB-->>AI: Career embeddings
        AI->>AI: Calculate cosine EmbeddingSimilarity
        AI->>AI: FinalScore = 0.6 * SkillOverlap + 0.4 * EmbeddingSimilarity
    end

    AI->>AI: Rank careers by FinalScore
    opt Explanation generation is available
        AI->>LLM: Generate short explanation from computed results
        LLM-->>AI: Explanation
    end
    Note over AI,LLM: If explanation generation fails, return computed ranking and scores without explanation
    AI-->>API: Ranked careers, scores, optional explanations
    API-->>UI: Career recommendations
    UI-->>Student: Display ranked career matches
```

## Matching rules captured for the MVP

- The MVP includes three careers: Backend Developer, Data Analyst, and ML Engineer.
- “Top 10” refers to the ten most demanded skills for each career, not ten careers.
- Final score: `0.6 * SkillOverlap + 0.4 * EmbeddingSimilarity`.
- Embedding similarity is cosine similarity.
- A career embedding is based on the average of its job embeddings.
- PostgreSQL with pgvector is the planned persistence/vector-search layer.
- If LLM explanation generation fails, the system still returns the computed scores and ranking.

## Demand-data fallback

- If a demand-data cell has fewer than approximately 30 jobs, merge Internship and Junior.
- If it still has fewer than approximately 30 jobs, merge Egypt and Remote.

## Items to confirm with Backend / AI lead

- Exact request/response endpoint and payload schema.
- Exact definition and normalization range of `SkillOverlap`.
- Exact normalization of `EmbeddingSimilarity` and final score.
- Thresholds for Strong / Good / Weak labels (not specified in the captured design notes).
- Behavior when embeddings or demand data are unavailable.
