# Retest — EduNexus AI (30 December 2026)

This retest began by comparing nine local source/test Git object hashes against the public GitHub main branch; all matched. The initial repeat of the original assignment passed 20/20 questions, 20/20 source checks, all 14 integration tests, and the Gradio runtime smoke test.

## Additional checks and corrections

The first additional 12-question set scored 9/12. Failures involved a paraphrased index tradeoff, an unsupported exact time quantum, and a comparison split across two sentences. Retrieval/query normalization, quantitative unit checks and comparison evidence were corrected. A second 12-question set initially scored 11/12; plural normalization improved the router/switch comparison. Both sets now serve as regression cases rather than independent benchmarks.

| Test | Final outcome |
|---|---:|
| Original assignment correctness | 20/20 |
| Original assignment source checks | 20/20 |
| Additional retrieval/refusal regression cases | 12/12 |
| Additional second group | 12/12 |
| Automated backend integration | 14/14 |
| Gradio runtime and callbacks | Pass |
| Ollama HTTP adapter contract (simulated provider) | Pass |
| OpenAI-compatible HTTP adapter contract (simulated provider) | Pass |

The adapter tests verify legitimate response parsing, token counts, configured USD cost calculation, hallucinated-number rejection and empty-response fallback over a local HTTP server. Model calls consumed during guardrail fallback are now included in cost monitoring. These tests **do not execute an actual LLM**.

Run:
```bash
python evaluation/run_evaluation.py
python tests/extended_evaluation.py
python -m unittest discover -s tests -v
python tests/provider_contract.py
python tests/gradio_smoke.py
```

Full results: [EXTENDED_RESULTS.json](EXTENDED_RESULTS.json), [REPORT.md](REPORT.md), [TESTS.txt](TESTS.txt), [GRADIO_TEST.txt](GRADIO_TEST.txt) and [PROVIDER_CONTRACT.txt](PROVIDER_CONTRACT.txt).

## Remaining limitations

The full visual browser test was blocked by missing Chrome binaries and denied browser-binary download. Static JavaScript syntax passed, and real FastAPI/Gradio runtime callbacks were executed. Docker and Ollama executables and a live provider/cloud configuration were unavailable. No live cloud deployment or trained-model accuracy test was performed. Results are on small, tuned study-note datasets, not evidence of general reliability.
