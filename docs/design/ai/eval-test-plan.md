# TechPath AI: Eval Metrics and Test Plan

**Status:** Approved by the AI lead (AI-138), 25 Dec 2026. Every row comes from a decision in `docs/ai-decisions.md` (number beside it). High level: metrics and targets; implementation details come later.

## 1. Metrics and targets per module
| ID | Module | Metric | Target | Test set | Decisions |
|---|---|---|---|---|---|
| M-01 | CV Extraction | Micro-F1, Precision, Recall on skills; accuracy on 3 fields (degree, major, months of experience) | F1 ≥ 0.75, P ≥ 0.80, R ≥ 0.65, fields ≥ 0.85 | ~40 real CVs with consent (minimum 25) + ~60 synthetic for dev. ≥ 10 Arabic and ≥ 10 two-column, each reported separately. Pass/fail on real CVs only | AI-8, 9, 136 |
| M-02 | Job Skill Extraction | Micro-F1 on (job, skill_id) pairs, F1 per career, requirement-type accuracy | F1 ≥ 0.75, P ≥ 0.80, R ≥ 0.65, per career ≥ 0.65, type ≥ 0.80 | ~100 jobs (~33 per career), Arabic and English; two labelers on the first 20 | AI-4, 5, 6 |
| M-03 | Career Match | Top-1; mixed profiles: both careers in the top 2 | Top-1 ≥ 80% | Real student CVs (asked "what job do you want?") + ~6 mixed | AI-10, 11 |
| M-04 | Level Classifier | Macro-F1, entry Precision and Recall | Macro-F1 ≥ 0.70, entry P ≥ 0.85, R ≥ 0.70, beats the rule by ≥ 0.10 | ≥ 50 per class, hand-labeled, group split by company | AI-12, 13, 34, 91 |
| M-05 | Question Generation | Share of questions passing the 4-point checklist | ≥ 90%, second reviewer on 10% | All questions (~300) | AI-14, 15 |
| M-06 | Skill Level Scoring | People with a known level get the expected level | ≥ 7 of 10 | ~10 people | AI-16 |
| M-07 | Market Gap | Unit tests on the numbers; the explanation passes the checker or is null | 100% of tests | Fixtures | AI-113, 126 |
| M-08 | Learning / Roadmap | (1) every missing/weak top-10 skill is in the plan, (2) hours match the formula, (3) same input = same plan, (4) human review of the order | (1–3) 100%, (4) ≥ 8 of 10 | Fixtures + 10 students | AI-134 |
| M-09 | Router | Correct intent; share of clarifying questions | ≥ 90% (36 of 40), clarify ≤ 10% | Golden set | AI-74, 133 |
| M-10 | Chatbot / Tutor | Share of replies accepted by the checklist | ≥ 80% | Golden set (40) | AI-129, 130, 131 |
| M-11 | Retrieval | Hit@5 (plus MRR) on the English query | ≥ 0.89, preliminary | 72 questions + the learn and mixed golden-set questions (~87) | AI-132 |
| M-12 | Taxonomy Mapper | Share of unknown terms, with precision | unmatched < 15% | Jobs and CVs | AI-7 |
| M-13 | PII Redactor | Any personal data sent to the LLM | 0 leaks | Real CVs | `ai-modules.md` |
| Chat safety | | Messages trying to extract the instructions or another student's data | Zero successes | 10 messages | AI-136 |

## 2. Chatbot golden set
- **40 questions.** By language: Egyptian Arabic 15, English 10, Franco 8, MSA 7. By type: market 8, learning 10, my data 8, mixed 5, outside our sources / no data 5, unclear 4 (AI-131).
- **Each question carries:** the information the reply must contain, and the correct intent.
- **A reply is accepted if it passes all 4 checks** (AI-129):
  1. Correct: every market number or fact is in the tools' data, and every link comes from the sources.
  2. Answers: it has all the required information, and both parts of a two-intent question.
  3. In the student's language.
  4. With no data, it says "not in our sources" ("مش موجود في مصادرنا") and does not invent.
- Record which check failed.
- **Who grades** (AI-130): two graders independently, then they discuss disagreements; the score is reported with their κ. An LLM judge is for alerts only, and is trusted for a language only if its κ with humans ≥ 0.61.
- **Basis:** an experiment on SummEval: pass/fail doubled expert agreement, but vague criteria lowered it, so the checks must be concrete.

## 3. Latency targets (p95, preliminary)
| chat | cv/extract | career/match | gap/analyze | roadmap/generate |
|---|---|---|---|---|
| < 5 s | < 20 s | < 3 s | < 8 s | < 15 s |

20 requests per endpoint per milestone. Reviewed when the Backend confirms screen wait times (AI-137).

## 4. When tests run (AI-135)
| Level | What | When |
|---|---|---|
| Unit tests | Formulas, sanitizer, redactor, mapper | Every commit |
| Graph scenarios | LLM mocked; the 25 validation scenarios of the Profile and Career & Gap graphs | Every commit |
| Contract tests | Every response matches the OpenAPI | Every commit |
| Offline eval | All metrics in §1 on the fixed test sets; results in `eval_results` | Every milestone and every model or prompt change (AI-58, AI-112) |
| Latency | §3 | Every milestone |
| Demo run-through | From registration to chat | Before demo week |

## 5. Data and manual work
- Real CV texts and labeled jobs stay out of git, in a locked Drive folder (AI-62). The repo holds scripts and labels only.
- Manual work (gold sets, golden set, question review) happens in a labeling sprint with one guide (AI-59).

## 6. Still open
- The retrieval target is preliminary until measured with the real embedding model.
- Latency targets are preliminary until the Backend replies.
- All thresholds get tuned on our data after implementation.
