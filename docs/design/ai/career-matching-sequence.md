# Career Matching: Sequence Diagram

> **Sources:** AI decisions log (`AI-n`), the approved AI contract (`ai-api-contracts.md` §3, AI-115), and the Career & Gap graph (`career-gap-graph-v2.md`, AI-123..127).
> **Based on** Ahmed's draft in PR #10, updated to decisions up to AI-139.

```mermaid
sequenceDiagram
    actor Student
    participant App as Flutter
    participant BE as Backend
    participant AI as AI Service (Career & Gap graph)
    participant DB as AI tables (market cells, user_embeddings)
    participant Emb as Embeddings API

    Student->>App: Open career match (after confirming the profile)
    App->>BE: GET /careers/match
    BE->>BE: Load the confirmed profile (Backend data)
    BE->>AI: POST /v1/career/match<br/>skills + experience + projects + education,<br/>source (cv/manual), level, market

    AI->>DB: Load market cells for the 3 careers (one query):<br/>top 10 skills, demand_pct, career vector
    Note over AI,DB: Cell under 30 jobs: merge Internship + Junior,<br/>then Egypt + Remote (widened)
    alt No market data
        AI-->>BE: 503 MARKET_DATA_UNAVAILABLE (before any Embedding call)
    end

    AI->>AI: Build profile text + hash
    AI->>DB: Look up user_embeddings by hash
    alt Cache hit
        DB-->>AI: Stored embedding
    else Cache miss
        AI->>Emb: Embed profile text (1 retry for 429/5xx only)
        alt Success
            Emb-->>AI: Embedding
            AI->>DB: Save in user_embeddings
        else Failed, older embedding exists
            AI->>DB: Use the last stored embedding, do not overwrite
            Note over AI: provisional = true
        else Failed, no embedding at all (first match)
            AI-->>BE: 503 EMBEDDING_UNAVAILABLE
        end
    end

    loop For each of the 3 careers (code only, no API calls)
        AI->>AI: SkillOverlap = Σ demand of the student's top-10 skills ÷ Σ demand of the top 10
        AI->>AI: Similarity = cosine(profile, career vector),<br/>scaled to 0..1 by the ruler for this source (p5..p95, clamped)
        AI->>AI: Score = 0.6 × SkillOverlap + 0.4 × Similarity
    end
    AI->>AI: Rank, label (Strong ≥ 0.65, Good ≥ 0.50, Weak < 0.50),<br/>close_to_next if top two are < 10 points apart,<br/>provisional if source = manual
    AI-->>BE: CareerMatch (no LLM text), model_version
    BE->>BE: Check against the contract, save
    BE-->>App: Ranked careers
    App-->>Student: Cards + one template sentence per career
```

## Matching rules
| Rule | Value | Source |
|---|---|---|
| Input | The **confirmed structured profile** sent by the Backend. The AI Service never reads Backend tables | AI-46, AI-97 |
| Careers | `backend_developer`, `data_analyst`, `ml_engineer` | AI-104 |
| Top 10 | The 10 most demanded skills per career (not 10 careers) | AI-52 |
| SkillOverlap | Demand-weighted: Σ demand of the student's top-10 skills ÷ Σ demand of the top 10. Levels are not used | AI-52 |
| Similarity | Cosine, then scaled 0..1 with fixed p5/p95 values; two rulers (CV text, manual list) | AI-82, AI-83, AI-84 |
| Final score | `0.6 × SkillOverlap + 0.4 × Similarity` | AI-52, AI-93 |
| Labels | Strong ≥ 0.65, Good 0.50 to < 0.65, Weak < 0.50 (preliminary, in config) | AI-93 |
| Close careers | Top two < 10 points apart → `close_to_next = true` | AI-86, AI-115 |
| Manual list | `source = manual` → `provisional = true`, suggest uploading a CV | AI-85, AI-115 |
| Profile embedding | Computed once, cached by hash; recomputed only when the profile changes | AI-39, AI-97 |
| Embedding API down | Last stored embedding + `provisional = true`; none → `EMBEDDING_UNAVAILABLE` 503. Never score by overlap alone | AI-114, AI-124 |
| Small cells | < 30 jobs: merge Internship + Junior, then Egypt + Remote; tell the student the basis | AI-41, AI-72 |
| Explanation | **No LLM.** Flutter writes one template sentence from the fields | AI-110 |
| Timeout | 10 s (preliminary) | AI-114 |

## Response fields (`CareerMatch`)
Per career: rank, score, label, `matched_skills` (from the top 10), `missing_skills` sorted by `demand_pct` high to low, `close_to_next`. For the whole response: `provisional`, `model_version` (AI-61, AI-110, AI-115).

## The draft's questions, now answered
| Question in the draft | Answer |
|---|---|
| Endpoint and payload | `ai-api-contracts.md` §3 (AI-115) |
| SkillOverlap definition | Demand-weighted, 0..1 (AI-52) |
| Similarity and score normalization | p5/p95 ruler per source, clamped to 0..1 (AI-82, AI-83) |
| Strong / Good / Weak thresholds | 0.65 / 0.50 (AI-93) |
| Embeddings or demand data unavailable | `EMBEDDING_UNAVAILABLE` / `MARKET_DATA_UNAVAILABLE` (AI-124, AI-127) |

## What changed from the draft
1. The AI Service no longer reads the student's skills from the database: the Backend sends the confirmed profile (AI-46, AI-97).
2. The profile embedding is computed once, before the loop, and cached by hash, not once per career (AI-97).
3. The LLM explanation step is removed (AI-110).
4. Added: similarity scaling, labels, `close_to_next`, `provisional`, the 3 failure cases, and the small-cell merge as a step before scoring.
