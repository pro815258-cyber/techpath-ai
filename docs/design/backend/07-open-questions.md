# 7. Open questions (أسئلة مفتوحة)

Points that need a decision from more than one person. The design uses the proposal until the team decides. When a question is closed, write the decision in [06-contract-review.md](06-contract-review.md#6-decisions-made-in-the-review).

| Team | Questions to answer |
|---|---|
| Backend | [Q-01](#q-01), [Q-02](#q-02), [Q-03](#q-03), [Q-04](#q-04), [Q-05](#q-05), [Q-06](#q-06), [Q-07](#q-07), [Q-08](#q-08), [Q-09](#q-09), [Q-10](#q-10), [Q-11](#q-11), [Q-12](#q-12), [Q-14](#q-14), [Q-15](#q-15), [Q-16](#q-16), [Q-18](#q-18), [Q-19](#q-19), [Q-23](#q-23), [Q-24](#q-24), [Q-25](#q-25) |
| Data & AI | [Q-05](#q-05), [Q-06](#q-06), [Q-08](#q-08), [Q-10](#q-10), [Q-13](#q-13), [Q-14](#q-14), [Q-15](#q-15), [Q-16](#q-16), [Q-17](#q-17), [Q-18](#q-18), [Q-19](#q-19), [Q-20](#q-20), [Q-23](#q-23), [Q-24](#q-24) |
| Flutter | [Q-02](#q-02), [Q-05](#q-05), [Q-07](#q-07), [Q-09](#q-09), [Q-11](#q-11), [Q-20](#q-20), [Q-21](#q-21), [Q-22](#q-22), [Q-24](#q-24), [Q-25](#q-25) |

## Block the contracts

### Q-01

**Is the role called `student` or `user`?**

- Why it is open: The architecture ERD says `user`. The Backend 1 SRS says `student`.
- Proposal: `student`
- Who decides: Backend

### Q-02

**Which backend framework, and does the path start with a version such as `/api/v1`?**

- Why it is open: The architecture leaves the framework open. The paths here have no prefix.
- Proposal: Add `/api/v1` as the base URL
- Who decides: Backend, Flutter

### Q-03

**Which new tables and columns go in the ERD?**

- Why it is open: The APIs need tables that the ERD does not have. The list is in [06-contract-review.md](06-contract-review.md#4-what-the-database-design-needs).
- Proposal: Add them all
- Who decides: Backend

### Q-04

**Is the target level field called `level` or `target_level`?**

- Why it is open: The ERD says `level`. Both SRS documents say target level. In the gap report, `target_level` already means the level needed in one skill.
- Proposal: `level`
- Who decides: Backend

### Q-06

**Who calculates the gap and the career match?**

- Why it is open: The Backend 2 SRS gives both to the backend. Architecture v2 gives both to the AI Service.
- Proposal: The AI Service, as in v2. Update the Backend 2 SRS
- Who decides: Backend, Data & AI

### Q-15

**Does the backend send the CV file itself, or a path on a shared volume? Who stops the clock at 30 seconds?**

- Why it is open: The architecture says "with the file". The time starts at the upload.
- Proposal: Send the file. The backend owns the 30 seconds
- Who decides: Backend, Data & AI

### Q-16

**Does the CV extraction return projects? What happens when a date is missing?**

- Why it is open: The SRS expects projects. The architecture lists skills, education and experience. The profile requires `start_date`, and many CVs do not have one.
- Proposal: Return projects. Return `null` for a missing date, and the student fills it in before confirming
- Who decides: Data & AI, Backend

## Rules that need numbers

### Q-08

**How many questions are in an assessment, which score gives which level, and can a student retake it?**

- Why it is open: Not defined in any document.
- Proposal: None. The team has to decide
- Who decides: Backend, Data & AI

### Q-09

**How is the progress percentage calculated, when is a student behind, and does the plan change by itself?**

- Why it is open: The architecture says to spread the remaining tasks. It does not say when, or whether the student is asked.
- Proposal: Completed tasks / all tasks. The rest: the team has to decide
- Who decides: Backend, Flutter

### Q-10

**When quizzes raise a skill level, is the new level measured or estimated?**

- Why it is open: Only an assessment is said to measure a level.
- Proposal: None. The team has to decide
- Who decides: Backend, Data & AI

### Q-12

**What are the limits for study time?**

- Why it is open: The Backend 2 SRS says "the agreed limits", and none are agreed.
- Proposal: 0.5 to 12 hours a day, 1 to 7 days a week
- Who decides: Backend

### Q-13

**What makes a career Strong, Good or Weak? Does the app also show a score?**

- Why it is open: The thresholds are not defined (contract DF-5). The Backend 2 SRS asks for a score. Architecture v2 replaced it with the label.
- Proposal: Label only. Data & AI set the thresholds
- Who decides: Data & AI

### Q-17

**Are the time limits and retries for the AI calls right?**

- Why it is open: The architecture's default of 2 retries does not fit the chatbot's 5 seconds.
- Proposal: The table in [06-contract-review.md](06-contract-review.md#2-ai-service-what-the-backend-sends-and-expects)
- Who decides: Data & AI

### Q-25

**Are these limits right: access token 15 minutes, refresh token 7 days, lock after 5 failed logins, 5 CV uploads a day, draft kept 7 days, download link 5 minutes?**

- Why it is open: All are proposals from the Backend 1 SRS.
- Proposal: Accept them
- Who decides: Backend, Flutter

## Behaviour

### Q-05

**Can the student skip the onboarding quiz?**

- Why it is open: Question 9 in the Backend 1 SRS.
- Proposal: Yes. The levels stay estimated
- Who decides: Everyone

### Q-07

**When a student adds a skill by hand without a level, which level is saved?**

- Why it is open: The SRS says the level is optional. The gap needs one.
- Proposal: `beginner`
- Who decides: Backend, Flutter

### Q-11

**What happens to the roadmap when the target or the skills change?**

- Why it is open: It is marked outdated. Nobody decided what comes next.
- Proposal: Keep it, and offer to create a new one
- Who decides: Backend, Flutter

### Q-14

**How does the AI Service delete a student's embedding when the account is deleted?**

- Why it is open: The backend may not write to `user_embeddings`, which the AI Service owns.
- Proposal: `ON DELETE CASCADE` in the database
- Who decides: Backend, Data & AI

### Q-18

**Who names the modules and lessons, and who chooses the quiz questions of the roadmap?**

- Why it is open: The AI Service returns skills, resources and hours. The plan also needs lesson titles and quizzes.
- Proposal: One module per skill, one lesson per resource, and questions from the reviewed bank
- Who decides: Backend, Data & AI

### Q-19

**How many old messages does the backend send with a chat message?**

- Why it is open: The architecture says "recent history".
- Proposal: The last 10
- Who decides: Backend, Data & AI

### Q-24

**When the monthly LLM budget is used up, who knows it, and is it an error or a normal reply?**

- Why it is open: The AI Service writes the cost logs. The architecture says the chatbot answers "not available right now".
- Proposal: The AI Service returns an error, and the backend turns it into 503 `CHAT_UNAVAILABLE`
- Who decides: Backend, Data & AI, Flutter

## Screens and app

### Q-20

**Can chat replies contain Markdown?**

- Why it is open: Contract DF-3.
- Proposal: Bold, lists and links only
- Who decides: Flutter, Data & AI

### Q-21

**Can the app wait up to 30 seconds for a new roadmap?**

- Why it is open: The endpoint answers when the plan is ready. The alternative is a status endpoint like the CV's.
- Proposal: Wait first. Change it if tests show more than 10 seconds
- Who decides: Flutter

### Q-22

**Is `DELETE /me` with a body fine for the app? Who translates the error codes?**

- Why it is open: Some HTTP tools drop the body of a `DELETE`.
- Proposal: Keep it. Flutter translates
- Who decides: Flutter

### Q-23

**Where do the dashboard numbers for requests, latency and model quality come from?**

- Why it is open: AI calls are in `ai_call_logs`. Nothing stores the backend's own request metrics or the `ml/eval` results.
- Proposal: None. The team has to decide
- Who decides: Backend, Data & AI
