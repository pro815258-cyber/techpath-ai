# 1. Architecture review

What the backend has to expose, seen from the flow of requests between the app, the backend and the AI Service.

Sources: [ARCHITECTURE.md](../../../ARCHITECTURE.md) v2, the Backend 1 SRS v1.1 (Auth and Profile) and the Backend 2 SRS v1.0 (Career, Gap, Roadmap, Progress).

## Rules that shape the APIs

- The app and the dashboard call the backend only. They never call the AI Service or the database.
- The backend sends the student's data to the AI Service inside the request, then saves the result itself.
- Only the chatbot reads backend data directly, through the allowed views of contract BD-5.
- The backend keeps no session in memory.
- Every table has one writer. The backend writes the user tables and only reads the market tables.

## Who calls whom

```mermaid
flowchart LR
  M["Mobile app"] -->|"HTTPS + JWT"| B["Backend API"]
  D["Admin dashboard"] -->|"HTTPS + JWT, admin"| B
  B -->|"CV file"| A["AI Service"]
  B -->|"skills + target"| A
  B -->|"gap skills"| A
  B -->|"chat message"| A
  B <-->|"user tables"| DB[("PostgreSQL")]
  DB -->|"market tables, read only"| B
  A <-->|"market tables, chatbot views, own tables"| DB
  B <--> F[("CV storage")]
```

## Operations that need an endpoint

| Operation | Used by | Data in | Data out | AI Service |
|---|---|---|---|---|
| Register, login, refresh, logout | Mobile (login, refresh and logout also Dashboard) | Email, password, refresh token | Tokens, user summary | no |
| Delete account | Mobile | Password, confirmation | - | no |
| View and edit the profile | Mobile | Basic info, education, experience, projects, interests | Full profile | no |
| Search and manage skills | Mobile | Search text, `skill_id`, level | Skills with measured or estimated level | no |
| Upload a CV and follow its status | Mobile | PDF or DOCX | Draft profile, or an error code | **yes** |
| Confirm the CV draft | Mobile | Reviewed lists | Updated profile | no |
| Set the target, in two steps | Mobile | Level and market, then career | Target | no |
| Rank the 3 careers | Mobile | - (skills, level and market come from the database) | Rank, label, missing skills | **yes** |
| Take an assessment | Mobile | Answers | Score, measured levels | no |
| Create and read the gap report | Mobile | - (skills and target come from the database) | Skills with demand, status, priority | **yes**, to create |
| See market trends | Mobile, Dashboard | Career, level, market | Demand now and before | no |
| Create and read the roadmap | Mobile | Hours per day, days per week | Weeks, modules, lessons, tasks | **yes**, to create |
| Complete tasks and quizzes | Mobile | Task id, quiz answers | Progress, review suggestions | no |
| See progress | Mobile | - | Percentages, schedule status | no |
| Chat | Mobile | Message text | Reply, sources, quick replies | **yes** |
| Manage users | Dashboard | Filters, account status | User summaries | no |
| See analytics | Dashboard | Date range or target | Aggregated numbers | no |

Five operations call the AI Service. Everything else keeps working when the AI Service is down.

The first list became the 65 endpoints in [03-api-endpoints.md](03-api-endpoints.md).

## Points that need agreement

The review found places where the two SRS documents and the architecture do not say the same thing. The most important:

1. **Who calculates the gap and the career match.** The Backend 2 SRS (3 December) gives both to the backend. Architecture v2 (21 December) gives both to the AI Service. This design follows v2. → [Q-06](07-open-questions.md#q-06)
2. **The role name.** The architecture says `user`, the Backend 1 SRS says `student`. → [Q-01](07-open-questions.md#q-01)
3. **Tables that the APIs need and the ERD does not have**, for example refresh tokens and quiz attempts. → [Q-03](07-open-questions.md#q-03)
4. **Projects in the CV draft.** The Backend 1 SRS expects them, and the architecture does not list them in what the AI extracts. → [Q-16](07-open-questions.md#q-16)

The full list is in [07-open-questions.md](07-open-questions.md).
