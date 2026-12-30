# EduNexus AI — Assignment 4 evaluation report

**Test mode:** extractive | **Dataset:** three original sample notes | **Questions:** 20

The evaluation executed the retrieval and response engine for every question, not a simulated score. Correctness uses explicit expected fact substrings or an appropriate unsupported response; source accuracy requires expected document/page IDs and exact extracted quotations. The test set is small, curated, and not independently blinded. Latency measures engine execution, excluding network and UI.

| Category | Correct | Total |
|---|---:|---:|
| Direct | 10 | 10 |
| Multiple passages | 5 | 5 |
| Unanswerable / proper refusal | 5 | 5 |
| Overall | 20 | 20 |

- Source accuracy: 20/20 (absent cases require no source).
- Median engine latency: 0.27 ms.
- Mean engine latency: 0.43 ms.
- Maximum engine latency: 2.09 ms.

## Question-level results

| ID | Category | Question | Correct | Source accuracy | Declined | Time (ms) |
|---:|---|---|---|---|---|---:|
| 1 | direct | What is a process in execution? | PASS | PASS | No | 1.82 |
| 2 | direct | What does round robin scheduling assign? | PASS | PASS | No | 0.29 |
| 3 | direct | When does a page fault occur? | PASS | PASS | No | 0.25 |
| 4 | direct | What are the four necessary conditions for deadlock? | PASS | PASS | No | 0.23 |
| 5 | direct | What does DNS translate? | PASS | PASS | No | 0.25 |
| 6 | direct | What protocol protects HTTP communication using encryption? | PASS | PASS | No | 0.27 |
| 7 | direct | How does a router forward packets? | PASS | PASS | No | 0.24 |
| 8 | direct | What is a primary key? | PASS | PASS | No | 2.09 |
| 9 | direct | What does ACID stand for? | PASS | PASS | No | 0.26 |
| 10 | direct | What are the storage and write overheads of an index? | PASS | PASS | No | 0.28 |
| 11 | multi | Compare process and thread address spaces. | PASS | PASS | No | 0.38 |
| 12 | multi | What do DNS and DHCP do? | PASS | PASS | No | 0.28 |
| 13 | multi | Compare router and switch forwarding. | PASS | PASS | No | 0.24 |
| 14 | multi | How do primary keys and foreign keys differ? | PASS | PASS | No | 0.24 |
| 15 | multi | Compare mutex and database lock access. | PASS | PASS | No | 0.27 |
| 16 | absent | What is the capital of Brazil? | PASS | PASS | Yes | 0.34 |
| 17 | absent | What is the exact current Indian GDP growth forecast? | PASS | PASS | Yes | 0.22 |
| 18 | absent | Who invented Python in 1991? | PASS | PASS | Yes | 0.18 |
| 19 | absent | What exact numerical TCP congestion window does Linux use? | PASS | PASS | Yes | 0.28 |
| 20 | absent | What was the price of the first relational database product? | PASS | PASS | Yes | 0.29 |

## Failures and limitations
- No failures on the curated dataset. This does not establish reliability on unseen questions.

Extractive mode quotes source evidence rather than running an LLM. Optional Ollama or an OpenAI-compatible endpoint should be separately evaluated for factual entailment, refusal quality, latency, and cost before production deployment. Source-overlap verification is a conservative heuristic, not a guarantee against hallucinations. See results.csv for exact answers and references.
