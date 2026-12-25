# TechPath AI: Models and Algorithms

**Status:** Approved by the AI lead (AI-128), 25 Dec 2026. No new decisions here: every row comes from a decision in `docs/ai-decisions.md` (number beside it). References: `ai-modules.md` and `langgraph-design.md`.

## 1. Shared choices
| Item | Choice | Why | Decision |
|---|---|---|---|
| LLM | OpenAI. The small model (GPT-6 Luna) for every module; move a module to the medium model (GPT-6.2 Sol) only if it misses its target on the dev set. One LLM client, model name in config | Pay only where needed; easy to change | AI-78 |
| Embeddings | `text-embedding-3-large`, full 3072 dims, the same model for match, mapper and retrieval | Clearly better in Arabic (ArabicMTEB Egyptian 78.5 vs 65.9 for 3-small) | AI-79 |
| Fallback plans | B: paid Gemini. C: free Gemini for jobs and synthetic data only + BGE-M3 locally, with no real CVs | Paying from Egypt is not guaranteed | AI-80 |
| Vector store | pgvector in the same PostgreSQL, no index in the MVP (~4,400 vectors). If an index is added later: `halfvec` (pgvector indexes stop at 2,000 dims) | One service fewer | AI-38, AI-79 |
| Retry | Once, 429/5xx only, inside the LLM client, never after a timeout | LangGraph's RetryPolicy fails the whole graph when it runs out, so it cannot route to a fallback | AI-50, AI-114, AI-122 |

## 2. Per module
| ID | Module | Model or algorithm | Why | Target | Decisions |
|---|---|---|---|---|---|
| M-01 | CV Extraction | One LLM call (structured output) returns skills with section and evidence; code then checks the evidence is in the text (normalize + fuzzy ≥ 0.9). If the LLM fails or finds no skills: a gazetteer finds taxonomy names in the text, all returned as suggested. Level from section (list = 1, project = 2, job = 3) | Extraction is separate from taxonomy matching (Clavié & Soulié 2023). LLMs alone make up skills; the code check drops anything without evidence | Micro-F1 ≥ 0.75, P ≥ 0.80, R ≥ 0.65, fields ≥ 0.85 | AI-19, 26, 116, 120, 122 |
| M-02 | Job Skill Extraction | The same LLM call as M-01, on the job, plus years of experience and `career_id` when the title is unclear. Career by title rules first | One call instead of 3; years of experience is the strongest level feature, for free | Same as M-01 | AI-33, 40 |
| M-03 | Career Match | Formula: `0.6 × skill_overlap + 0.4 × similarity`. Overlap weighted by demand; similarity = cosine between the profile embedding and the mean of the career's job embeddings, on a fixed 0..1 ruler. Strong ≥ 0.65, Good ≥ 0.50. **No LLM** | Explainable and stable for the same student. Overlap catches the important skills; the embedding catches what is outside the taxonomy | Top-1 ≥ 80% | AI-52, 82, 83, 93, 110 |
| M-04 | Job Level Classifier (from scratch) | Labels from a rule (years of experience + level words) on clear postings, with those words masked in the text. Candidate: Logistic Regression vs LightGBM; the final choice is made in the training phase. "Uncertain" when not confident | The rule labels 80% of tech postings; LR on rule labels got Macro-F1 0.66 vs 0.55 (small sample) | Macro-F1 ≥ 0.70, entry Precision ≥ 0.85, Recall ≥ 0.70 | AI-90, 91, 92 |
| M-05 | Question Generation | Offline LLM; every question passes a 4-point checklist by a human, second reviewer on 10%. 6 questions per (skill, level) | Questions are made once, so human review is possible and safer | ≥ 90% accepted | AI-14, 15, 105 |
| M-06 | Skill Level Scoring | Formula scoring: correct +1, wrong −1/3, "don't know" 0. Under 40% Beginner, under 75% Intermediate, else Advanced | Reduces guessing with 4 options; the screen states the rule | ≥ 7 of 10 get the expected level | AI-16, 105 |
| M-07 | Market Gap | Code: target level, distance, status, `priority = demand × distance` for the top 10. The LLM writes one or two sentences from the numbers only, then sanitizer, then checker. On failure: `explanation = null` | Numbers must be exact and stable; the LLM only explains | Unit tests on the numbers | AI-42, 113, 126, 127 |
| M-08 | Learning / Roadmap | Hours in code: resource duration × 1.5 per missing level, ~10 h if no resource. The LLM only orders and explains; on failure, order by priority. The scheduler is in the Backend | The plan does not change between runs; LLM time estimates do | See M-08 in `ai-modules.md` (AI-134) | AI-45, 54, 107, 114 |
| M-09 | Router | One LLM call with structured output: up to 2 intents, an English search query, `skill_id`, a clarifying question if fully unclear. (Labels deferred) | A one-decision router is cheaper and easier to measure than a looping agent | Intent ≥ 90%, clarify ≤ 10% (AI-133) | AI-51, 55, 73, 74, 95 |
| M-10 | Chatbot / Tutor | One LLM call answers from everything the tools returned, in the student's language, with sources. If the chunks do not answer: "not in our sources" + a general explanation. Allow-list sanitizer on the reply | Same number of LLM calls even with two intents; 5 s target | ≥ 80% on the golden set (40 questions) | AI-45, 51, 96, 103, 131 |
| M-11 | Knowledge Base & Retrieval | Split by headings up to 400 tokens, no overlap; semantic search, top 5. `skill_id` boosts its chunks without blocking others. Similarity floor 0.45 + LLM check | Test on 110 pages and 72 questions: semantic 76%, keyword 62%, hybrid 79% (difference not significant) | Hit@5 ≥ 0.89 (preliminary) | AI-94, 95, 96, 132 |
| M-12 | Taxonomy Mapper | 3 steps: exact alias (confidence 1.0), then fuzzy ≥ 0.9 for names of 5+ letters + the swapped-letters rule (0.7), then the embedding suggests the nearest 3 and does not decide | Each step is cheaper and more precise than the next; an unknown term never enters the numbers without approval | unmatched < 15% | AI-22, 70, 87, 89 |
| M-13 | PII Redactor | Regex (email, phone, links, national ID). In CVs also the name: every part exactly + phonetic matching in Arabic and English | Personal data never reaches the external LLM. Chat: regex only | 0 leaks on real CVs | AI-25, 71, 98 |

## 3. Embedding cost (estimate)
Price: **$0.13 per 1M tokens** for `text-embedding-3-large` (OpenAI model page). Same price for every size.

| Use | Amount (12-week assumption) | Tokens | Cost |
|---|---|---|---|
| Jobs | Up to 6,000 jobs × ~880 tokens (mean full tech job description in a LinkedIn sample; cleaned text is shorter) | ~5.3M | ~$0.69 |
| Re-embedding jobs once (model change, AI-80) | Same | ~5.3M | ~$0.69 |
| KB | ~1,500 chunks × 400 tokens, twice | ~1.2M | ~$0.16 |
| Profiles | 300 students × 5 times × 1,500 tokens (upper bound; the hash cache lowers it) | ~2.3M | ~$0.29 |
| Chat questions | 30,000 × 30 tokens | ~0.9M | ~$0.12 |
| Mapper terms | Short terms | < 0.1M | ~$0.01 |
| **Total** | | **~15M** | **≤ ~$2** |

Embeddings cost about $2 at most for the whole project; the real money is the LLM (project estimate $10–15, AI-80). So full 3072 dims is not a cost problem.

**Limits:** job and student counts are assumptions. Description length was measured on 500 tech jobs from a LinkedIn sample (chars ÷ 4, median 807, mean 883), not on Wuzzuf.

## 4. Still open
- **M-04:** final algorithm in the training phase (AI-92).
- **Router labels and the 6 chatbot graph questions:** deferred (see `langgraph-design.md`).
- **All thresholds** (0.9, 0.45, 0.65, 1.5, 10 hours) are preliminary and get tuned on our data after implementation.
