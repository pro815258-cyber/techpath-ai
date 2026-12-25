# Data & AI design (sprint 21-25 Dec 2026)

Design documents from the Data & AI team. Every rule cites its decision as **AI-n**, the same numbering `ARCHITECTURE.md` uses ([`docs/ai-decisions.md`](../../ai-decisions.md)).

All files here were reviewed and approved by the AI lead (AI-139, AI-140).

| File | What it covers | Draft by |
|---|---|---|
| [cv-processing-activity.md](cv-processing-activity.md) | CV processing activity diagram (Profile graph, M-01) | Ahmed |
| [career-matching-sequence.md](career-matching-sequence.md) | Career matching sequence diagram (M-03) | Ahmed |
| [error-cases-chatbot-agents.md](error-cases-chatbot-agents.md) | Error cases for the chatbot and the agents | Ahmed |
| [data-quality-metrics.md](data-quality-metrics.md) | Data quality metrics and targets for the jobs pipeline | Khadija |
| [error-cases-data-pipeline.md](error-cases-data-pipeline.md) | Error cases for the jobs pipeline | Khadija |
| [modules-io.md](modules-io.md) | Inputs and outputs of the 13 AI modules (M-01..M-13) and the pipeline stages | Khadija |
| [erd-review-data.md](erd-review-data.md) | Data & AI review of the backend ERD (`docs/design/backend/techpath-backend-erd.md`) | Khadija |
| [erd-data-ai-section.md](erd-data-ai-section.md) | Data & AI section of the unified ERD: our tables (for Kirolos to review, AI-60) | AI lead |

## Referenced but not in this PR yet
Some files cite the AI team's other design documents: `ai-api-contracts.md` (the AI Service contract with the backend, AI-115), `ai-modules.md`, `profile-graph-v2.md`, `career-gap-graph-v2.md` and `eval-test-plan.md`. They will be added in a later PR, together with the filled decision log in `docs/ai-decisions.md`.

## Open items for the backend
1. Status code for an internal AI Service failure in chat: proposed 503 (`error-cases-chatbot-agents.md` §6).
2. The ERD changes listed in `erd-review-data.md` and the review of `erd-data-ai-section.md`.
