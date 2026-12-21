# Contracts

Every interface between two teams gets a written contract here **before** either team implements it.

Rules:

1. The team that owns the interface drafts the contract in a PR.
2. Both teams involved review and approve the PR.
3. After it is merged, any change needs a new PR approved by both teams again.
4. "Due" is the week the contract must be closed (merged).

Update the **Status** column as you go: `todo` → `draft` (PR open) → `agreed` (merged).

## Backend ↔ Flutter

| # | Contract | File | Drafts | Reviews | Due | Status |
|---|---|---|---|---|---|---|
| BF-1 | API contracts + mock server | `openapi/backend.yaml` | Backend | Flutter | W1 | todo |
| BF-2 | Auth and session flow | `auth-flow.md` | Backend | Flutter | W1 | todo |
| BF-3 | CV upload (PDF or DOCX) and processing status | `cv-upload.md` | Backend | Flutter, Data & AI | W2 | todo |
| BF-4 | Roadmap and study plan schema | `schemas/roadmap.schema.json` | Backend | Flutter, Data & AI | W2 | todo |
| BF-5 | Chatbot message and sources | `schemas/chat-message.schema.json` | Backend | Flutter, Data & AI | W3 | todo |
| BF-6 | Error codes and languages | `error-codes.md` | Backend | Flutter | W3 | todo |

## Backend ↔ Data & AI

| # | Contract | File | Drafts | Reviews | Due | Status |
|---|---|---|---|---|---|---|
| BD-1 | AI Service endpoints (input, output, timeout, retry per endpoint, `model_version` in every response) | `openapi/ai-service.yaml` | Data & AI | Backend | W1 | todo |
| BD-2 | ERD and table ownership, migrations: one file, two sections (user tables / market and AI tables) | `erd.md` | Backend (user tables), Data & AI (market and AI tables) | Each team reviews the other's section | W1 | todo |
| BD-3 | Skill taxonomy + aliases (`skill_id` everywhere) | `taxonomy/skills.yaml` | Data & AI | Backend | W2 | todo |
| BD-4 | Study plan scheduler input and output | `study-plan-scheduler.md` | Backend | Data & AI | W2 | todo |
| BD-5 | Allowlist of read-only views for the chatbot's SQL tool (the only Backend tables the AI reads) | `chatbot-data-access.md` | Data & AI | Backend | W3 | todo |
| ~~BD-6~~ | ~~Model serving and versioning~~: merged into BD-1, the classifier is a package, not an API | — | — | — | — | merged |
| BD-7 | Pipeline run and deployment (Docker Compose, env, secrets) | `../infra/docker-compose.yml` | Backend | Data & AI | W2 | todo |
| BD-8 | Unified AI call log format | `schemas/ai-call-log.schema.json` | Data & AI | Backend | W4 | todo |

## Data & AI ↔ Flutter (through the Backend)

| # | Contract | File | Drafts | Reviews | Due | Status |
|---|---|---|---|---|---|---|
| DF-1 | Assessment question shape | `schemas/question.schema.json` | Data & AI | Flutter, Backend | W2 | todo |
| DF-2 | Market gap result (chart-ready) | `schemas/market-gap.schema.json` | Data & AI | Flutter, Backend | W3 | todo |
| DF-3 | Chatbot reply (markdown, sources, no-data case) | `schemas/chat-message.schema.json` | Data & AI | Flutter, Backend | W3 | todo |
| DF-4 | Lesson and resource shape | `schemas/resource.schema.json` | Data & AI | Flutter, Backend | W2 | todo |
| DF-5 | Career match result (rank + Strong / Good / Weak + missing skills) | `schemas/career-match.schema.json` | Data & AI | Flutter, Backend | W3 | todo |

BF-5 and DF-3 share one file: the chatbot message shape has to suit both the AI Service output and the Flutter UI.

The "Drafts" column is a suggestion; change it if the teams agree otherwise. Background for each contract is in [ARCHITECTURE.md § 12.2](../ARCHITECTURE.md#122-contracts).
