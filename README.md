# TechPath AI

A graduation project that tells a student exactly what stands between them and a **Junior** or **Internship** role in a target market, based on real job-market data.

```
Gap = Market requirements (Career × Level × Market) − Student skills
```

The student picks a level and market, uploads a CV, sees the 3 careers ranked against the market and chooses one, takes a short assessment, sees their market gap and trends, gets a roadmap and weekly study plan sized to their own hours, learns, tracks progress, and can ask a bilingual (Arabic / English) chatbot along the way.

**MVP:** 3 careers (Backend Developer, Data Analyst, ML Engineer), Egypt + Remote markets, 7 people, 12 weeks.

## Start here

| Document | What it is |
|---|---|
| [`docs/TechPath_AI_MVP_v2.pdf`](docs/TechPath_AI_MVP_v2.pdf) | The MVP scope document: what is in, what is out, team split, timeline, requirements |
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | System architecture: components, data model, flows, formulas, APIs, deployment, ownership |
| [`contracts/`](contracts/) | Cross-team agreements (API specs, schemas, taxonomy). Written **before** implementation |
| [`docs/ai-decisions.md`](docs/ai-decisions.md) | Data & AI decision log, cited in the architecture as AI-n |

## Teams

| Team | Members | Owns |
|---|---|---|
| Data & AI | 3 | Data pipeline, skill taxonomy, AI Service (FastAPI + LangGraph), level classifier, RAG chatbot |
| Backend | 2 | Core API, auth, database, study plan scheduler, progress, AI integration, web dashboard |
| Flutter | 2 | Mobile app |

## How we work

- One branch per feature: `feature/<area>-<short-name>`, e.g. `feature/backend-auth`.
- Every change goes through a Pull Request reviewed by another member. `main` is protected.
- A change to anything in `contracts/` needs approval from both teams it touches.
- Secrets go in environment variables. Never commit `.env`; commit `.env.example` instead.
- Decisions are recorded in [ARCHITECTURE.md § 17](ARCHITECTURE.md#17-decision-log-and-open-questions); AI decisions in [`docs/ai-decisions.md`](docs/ai-decisions.md).
- Real student data (CVs, labelled real jobs) never goes in this public repo: it lives in the team Drive and is downloaded into `/data/`, which git ignores.
- Two-week sprints, one shared board, a weekly team meeting.

## Repository layout

```
docs/        scope document and architecture decision records
contracts/   API specs, JSON schemas, skill taxonomy
apps/        mobile (Flutter) and dashboard
services/    backend, ai-service, data-pipeline
packages/    ai-core: skill extraction and level classifier, shared by ai-service and data-pipeline
ml/          level classifier training, evaluation scripts and labels
infra/       docker-compose and environment templates
```

Each team creates its own folder when it starts. See [ARCHITECTURE.md § 11](ARCHITECTURE.md#11-repository-layout).
