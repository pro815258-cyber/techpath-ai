# TechPath AI: AI Modules

**Status:** Approved by the AI lead, 22 Dec 2026 (AI-64 to AI-77). Targets for M-08, M-09 and M-11 added from the eval plan (AI-132 to AI-134). Reference: `ARCHITECTURE.md` v2.

## 1. When is something a module?
All 3 answers must be "yes":
1. Does it have a clear input and output?
2. Can its inside change without changing the contract?
3. Does it have its own success metric?

## 2. The 13 modules

| ID | Module | Type | Endpoint or place | Track | Success metric |
|---|---|---|---|---|---|
| M-01 | CV Extraction | Workflow | `POST /v1/cv/extract` | Models | Micro-F1 ≥ 0.75, Precision ≥ 0.80, Recall ≥ 0.65, fields ≥ 0.85 |
| M-02 | Job Skill Extraction | Workflow | `packages/ai-core` (pipeline) | Models | Micro-F1 ≥ 0.75, Precision ≥ 0.80, Recall ≥ 0.65 |
| M-03 | Career Match | Workflow | `POST /v1/career/match` | Agents & RAG | Top-1 ≥ 80% |
| M-04 | Job Level Classifier | Trained model | `packages/ai-core` (pipeline) | Models | Macro-F1 ≥ 0.70, entry-level Precision ≥ 0.85 |
| M-05 | Question Generation | Workflow (offline + human review) | `POST /v1/assessment/questions/generate` | Models | ≥ 90% of questions accepted |
| M-06 | Skill Level Scoring | Service | Run by the Backend; the AI team owns the formula | Models | ≥ 7 of 10 people get the expected level |
| M-07 | Market Gap | Workflow | `POST /v1/gap/analyze` | Agents & RAG | Unit tests on the numbers |
| M-08 | Learning / Roadmap | Workflow | `POST /v1/roadmap/generate` | Agents & RAG | All missing/weak top-10 skills present (100%), hours match the formula, same input = same plan, order OK for ≥ 8 of 10 students (AI-134) |
| M-09 | Router | Workflow | Inside `POST /v1/chat` | Agents & RAG | Intent accuracy ≥ 90%, clarifying questions ≤ 10% (AI-133) |
| M-10 | Chatbot / Tutor | Agent | `POST /v1/chat` | Agents & RAG | ≥ 80% on the golden set (40 questions, AI-131) |
| M-11 | Knowledge Base & Retrieval | Service | Internal, used by M-10 | Agents & RAG | Hit@5 ≥ 0.89 (preliminary), plus MRR (AI-132) |
| M-12 | Taxonomy Mapper | Service | `packages/ai-core` | Models | unmatched < 15% |
| M-13 | PII Redactor | Service | Inside the AI Service | Models | 0 leaks on real CVs |

## 3. The 4 LangGraph graphs

| Graph | Modules |
|---|---|
| Profile | M-01, calling M-13 and M-12 |
| Career & Gap | M-03 and M-07; reading the top 10 and demand is one shared function |
| Learning | M-08 |
| Chatbot / Tutor | M-09 first, then M-10; both use M-11 and M-13 |

The other modules have no graph, even when their type is Workflow (M-02, M-05). See `langgraph-design.md`.

## 4. Dependencies

```mermaid
flowchart LR
  M13["M-13 PII Redactor"] --> M01["M-01 CV Extraction"]
  M12["M-12 Taxonomy Mapper"] --> M01
  M12 --> M02["M-02 Job Skill Extraction"]
  M02 --> D[("Demand + Top 10")]
  M04["M-04 Level Classifier"] --> D
  M01 --> P[("Student skills")]
  M06["M-06 Skill Level Scoring"] --> P
  D --> M05["M-05 Question Generation"]
  M05 --> M06
  D --> M03["M-03 Career Match"]
  P --> M03
  D --> M07["M-07 Market Gap"]
  P --> M07
  M07 --> M08["M-08 Learning / Roadmap"]
  M13 --> M09["M-09 Router"]
  M09 --> M10["M-10 Chatbot / Tutor"]
  M11["M-11 Knowledge Base"] --> M10
```

## 5. Rules for changing any model or prompt
1. The script in `ml/eval` computes every metric, with a before/after comparison.
2. Every skill that enters or leaves a top 10 is checked by eye (before the freeze only).
3. Student ranking: accept if Top-1 ≥ 80% and no more students got worse than got better.
4. The PR has a before/after table and is reviewed by someone other than its author. The AI lead gives final approval on team members' work (AI-77).

## 6. Not modules
- **Shared tools:** the LLM client, the Embeddings client, `GET /health` and `GET /v1/models`.
- **The data pipeline:** scraping, cleaning, dedup, career filter, demand, trends.
- **The Backend:** study plan scheduling and progress tracking.

## 7. Changes requested in ARCHITECTURE.md
- "AI-01" becomes "M-01" and "AI-02" becomes "M-02" (4 lines in §4.4 and §14).
- §4.4: the tracks are named Models and Agents & RAG instead of AI/ML 1 and AI/ML 2.
- §4.4: PII redaction also covers chatbot messages (phone, email, national ID).
- §4.4 and §6.4: the router asks a clarifying question when the message is unclear (≤ 10%).
