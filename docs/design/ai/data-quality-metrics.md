# Data Quality Metrics: Test Plan

> **Sources:** `ARCHITECTURE.md` v2, the AI decisions log (`AI-n` = decision n), `ai-modules.md`, `eval-test-plan.md` (AI-138).
> **Rule:** a target that a decision fixed is written as fixed, with its decision number. Where no decision gives a number, the metric is monitored and the target stays open (§5).

## 1. Pipeline and market-data metrics
| Metric | Calculation | Target | When | Source |
|---|---|---|---|---|
| Required-field completeness | jobs with all required Unified Job Schema fields ÷ jobs checked | 100% of jobs that enter cleaning onward | Every run | ARCH §4.5 |
| Duplicate rate | jobs with `duplicate_of` set ÷ cleaned jobs, per source | Monitored. Duplicates never count in demand | Every dedup run | AI-21 |
| Dedup layers working | Each of the 3 layers reports its own hit count: (source + external_id), hash (company + title + description after cleaning), near-dup (same company + similarity ≥ 0.9 + within 30 days) | Monitored per layer | Every dedup run | AI-21 |
| Demand-count integrity | Automated assertion: no duplicate, no `career_id = other`, no `job_skills.confidence < 0.6` in demand | 100% | Every aggregation, automated test | AI-22 |
| `other` career share | jobs with `career_id = other` ÷ jobs after dedup | Monitored; a spike means the title rules need work | Every run | AI-40 |
| **Entry jobs per career** | Internship + Junior jobs per career (both markets) | **≥ 200 per career.** Below 100 the student sees "limited data" | Weekly | AI-91 |
| Jobs per market cell | eligible jobs per (career × level × market) | ~30. Below that: merge Internship + Junior, then merge markets, and set `basis.widened = true` | Every aggregation and gap request | AI-41, AI-113 |
| Level "uncertain" share | jobs the classifier marks uncertain ÷ jobs classified | Monitored | Every run | AI-92 |
| Evidence rejection rate | skills dropped because the evidence quote is not in the text (after normalisation + fuzzy ≥ 0.9) ÷ skills extracted | Review the prompt if **> 5%** | Every enrichment batch | AI-19 |
| Unmatched-term rate | unmatched terms ÷ all extracted terms | **< 15%**, read together with precision | Every batch | AI-7 |
| Unmatched-term review | terms reviewed | First review: top 100 (~80% of occurrences). Then top 20 weekly (~37%) | Weekly | AI-23, AI-88 |
| Data freshness | now − last successful ingestion, per source | ≤ 7 days | Daily, alert above 7 | ARCH §4.5 |
| Jobs per source per day | new `jobs_raw` rows per source per day | Baseline per source; alert on zero or a sharp drop | Daily | ARCH §4.5 |
| Trend availability | cells with a valid same-source 4-week vs previous 4-week trend ÷ candidate cells | Monitored; `trend_available = false` when a window lacks jobs | Every trend run | ARCH §7 |
| Raw-data integrity | raw payload hash before vs after later stages | 100% unchanged | Integration test | ARCH §4.5 |
| Source-run success | successful runs ÷ scheduled runs, per source | Monitored; one source failing never stops the others | Daily | ARCH §4.5 |
| Extraction backlog | pending rows in `jobs_raw` and age of the oldest | Monitored; must be visible while extraction is paused at 80% budget | Every run | AI-56 |
| Kaggle import validity | accepted rows ÷ rows read; unmapped columns listed | Required columns map; Kaggle stays a separate historical source | One-off import | ARCH §4.5 |

## 2. Extraction and model metrics (data side)
Full list for all 13 modules: `eval-test-plan.md`. The data-related ones:

| Metric | Target | Test set | Source |
|---|---|---|---|
| Job skill extraction (M-02) | Micro-F1 ≥ 0.75, Precision ≥ 0.80, Recall ≥ 0.65; **F1 per career ≥ 0.65**; **requirement type accuracy ≥ 0.80**; F1 per language when ≥ 10 Arabic jobs | ~100 jobs (~33 per career), Arabic + English, 2 labellers on the first 20 | AI-4, AI-5, AI-6, AI-20 |
| CV skill extraction (M-01) | Same as M-02 on skills. **3 fields only** (degree, field of study, total months of experience): accuracy ≥ 0.85 | ~40 real CVs with consent (min 25) + ~60 synthetic for dev; ≥ 10 Arabic and ≥ 10 two-column | AI-8, AI-9, AI-136 |
| Level classifier (M-04) | Macro-F1 ≥ 0.70; **entry = Intern + Junior vs the rest**: Precision ≥ 0.85, **Recall ≥ 0.70**; beats the rules baseline by **≥ 0.10** Macro-F1 | ≥ 50 per class, labelled by hand, group split by company | AI-12, AI-13, AI-34, AI-91 |
| Career filter | Accuracy on the career column of the job gold set | Same 100 jobs | AI-40 |
| Taxonomy mapper (M-12) | Unmatched < 15% with precision | Jobs and CVs | AI-7 |
| PII leakage (M-13) | 0 leaks | Real CVs | ai-modules |
| AI-call logging | 100% of calls logged with endpoint, module, model, tokens, cost, latency, error (+ `rejected_count`, `extraction_mode` for CVs) | Every call | AI-111, AI-122 |
| `model_version` in responses | 100% | Contract tests | ARCH §8.2 |

## 3. Dashboard breakdowns
Source (Kaggle labelled historical), pipeline stage, career, market, level, week, `extractor_version`, and error category (source failure, schema failure, unmatched term, low confidence, LLM failure, budget pause).

## 4. Cadence
- **Every daily run:** source counts, run status, required fields, duplicates per layer, backlog, unmatched terms, `other` share, cell counts, freshness.
- **Weekly:** entry jobs per career, unmatched-term review.
- **Every AI call:** the log fields above.
- **Every milestone and every model or prompt change:** `ml/eval` on the fixed test sets, results in `eval_results` (AI-58, AI-112).
- **At 80% / 100% budget:** extraction pause, backlog, chatbot status (AI-56, AI-102).

## 5. Still open (no decision yet)
1. Required fields of the Unified Job Schema.
2. Threshold for an "unexpected zero" or sharp drop per source.
3. Minimum jobs in each 4-week window for a trend.
4. Alert threshold for the duplicate rate.
5. The `career_confidence` value below which a job becomes `other` (AI-40 says "low" without a number).
