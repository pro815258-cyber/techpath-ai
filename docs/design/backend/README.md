# Backend design: APIs, sequence diagrams and integration

Design sprint, 21 to 25 December 2026. Owner: Abdelrhman Mokhtar (Backend 1).

**Status: draft for review.** Kirolos, Flutter and Data & AI have not approved it yet. There is no code here, only the design.

| # | Task in the sprint document | File |
|---|---|---|
| 1 | Architecture review: operations, data, consumers | [01-architecture-review.md](01-architecture-review.md) |
| 2 | Sequence diagrams | [02-sequence-diagrams.md](02-sequence-diagrams.md) |
| 3 | API endpoints list | [03-api-endpoints.md](03-api-endpoints.md) |
| 4, 5 | API documentation, with request and response examples | [04-api-reference.md](04-api-reference.md) |
| 6 | Error handling and validation | [05-errors-and-validation.md](05-errors-and-validation.md) |
| 7 | Contract review with AI and Flutter | [06-contract-review.md](06-contract-review.md) |
| all | Open questions (أسئلة مفتوحة) | [07-open-questions.md](07-open-questions.md) |

[openapi.yaml](openapi.yaml) is the source of files 03 and 04 and of the error table in 05.

## Where to start

- **Kirolos:** the table names in [03](03-api-endpoints.md), then [what the database needs](06-contract-review.md#4-what-the-database-design-needs).
- **Flutter:** the [diagrams](02-sequence-diagrams.md), then the endpoints of your screens in [04](04-api-reference.md).
- **Data & AI:** [what the backend sends and expects](06-contract-review.md#2-ai-service-what-the-backend-sends-and-expects).
- **Everyone:** the questions with your team's name in [07](07-open-questions.md).

## Try the API before it exists

This starts a mock server on `http://localhost:4010` that answers with the examples:

```
npx @stoplight/prism-cli mock docs/design/backend/openapi.yaml
```

## Change something

1. Edit `openapi.yaml`.
2. Run `python docs/design/backend/tools/build_docs.py`. It checks every example and rebuilds 03, 04 and the error table.
3. Commit all the changed files together.

When the reviewers agree, `openapi.yaml` moves to `contracts/openapi/backend.yaml` as contract BF-1.
