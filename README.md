# EduNexus AI

A document-grounded educational assistant developed for the Skill Nexis Generative AI & LLMs internship, Week 4. It helps students search study notes, inspect supporting references, summarize documents and practice recall.


## Quick start

Python 3.11 or 3.12 is recommended. The basic demo is free and runs without an API key or GPU.

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000**. Create an account, choose **Load sample notes**, then ask:
- What are the four necessary conditions for deadlock?
- What do DNS and DHCP do?
- What does ACID stand for?
- What is the capital of Brazil? (The assistant should decline because it is absent.)

Use **Knowledge base** for uploads, summaries and practice questions, and **Usage analytics** for queries, tokens, latency, outcomes and cache hits. Interactive API documentation: **http://127.0.0.1:8000/docs**.

### Gradio interface (PDF requirement)

With FastAPI running, open a second terminal in the same virtual environment:

```bash
python -m pip install -r requirements-gradio.txt
python gradio_app.py
```

Open **http://127.0.0.1:7860**. Gradio uses the authenticated API and supports chat, citations, document selection, uploads, sample notes, summary, practice and streamed responses. The separate FastAPI web dashboard includes richer analytics.

### Enable a real LLM

The default mode is explicitly **extractive**: it returns exact document passages, does not call a generative model, and has zero model charges. This is a deterministic offline demonstration mode. To enable generation, install Ollama and pull a model, e.g.:

```bash
ollama pull qwen2.5:3b
# Linux/macOS
export LLM_PROVIDER=ollama
export LLM_MODEL=qwen2.5:3b
export LLM_BASE_URL=http://127.0.0.1:11434
# Windows PowerShell:
# $env:LLM_PROVIDER="ollama"
# $env:LLM_MODEL="qwen2.5:3b"
# $env:LLM_BASE_URL="http://127.0.0.1:11434"
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Alternatively set `LLM_PROVIDER=openai-compatible`, `LLM_BASE_URL`, `LLM_MODEL` and `LLM_API_KEY` in your private environment. Configure `INPUT_USD_PER_MILLION` and `OUTPUT_USD_PER_MILLION` for cost estimates using your model's actual rates. Do not commit secrets. The sample evaluation and tests were run in extractive mode because no Ollama or paid model credentials were available.

### Image OCR

Text and text-based PDFs work without additional binaries. For PNG/JPG/WEBP upload, install Tesseract OCR with English language data and make `tesseract` available on PATH. Docker installs it automatically. A scanned PDF is not automatically OCRed; convert scans to images or use text-based PDFs.

## Architecture

```mermaid
flowchart LR
    A[FastAPI web UI or Gradio] --> B[Authenticated API]
    B --> C[Document ingestion]
    C --> D[(SQLite per-user passages)]
    B --> E[Weighted sparse retrieval]
    D --> E
    E --> F{Enough evidence?}
    F -- No --> G[Decline]
    F -- Yes --> H[Optional LLM or extractive answer]
    H --> I[Source-overlap guardrail and citations]
    I --> J[Verified SSE stream]
    B --> K[(Conversation, cache and usage)]
```

- Data ingestion: UTF-8 text, Markdown, text-based PDF via pypdf, images via OCR; bounded extraction.
- Retrieval: page-preserving overlapping chunks, weighted sparse token relevance and comparison-query coverage. This lightweight sparse retrieval baseline does not use a dense embedding model.
- Generation: optional Ollama or OpenAI-compatible endpoint with a source-only prompt, no model training required.
- Memory: recent dialogue per conversation; the selected document scope is reset when changed in the web interface. Retrieval uses the current user's source passages only.
- Verification: refuses absent evidence, filters common prompt-injection patterns, checks generated sentences and numeric facts against retrieved source wording and falls back to quotes. This is a heuristic, not a semantic proof.
- Streaming: SSE delivers chunks after verification, not unchecked live model token streaming.
- Authentication: salted PBKDF2 password hashes, random hashed expiring revocable bearer sessions, per-user documents and chat history.
- Monitoring: measured backend latency, estimated or provider token counts, configured cost estimates, response outcomes, cache hit tracking.
- Summary and practice: local source-based extractive summaries and five grounded recall prompts when enough material exists.

## Internship foundation and credits

The official [NEXIS SOLUTIONS LLMs repository](https://github.com/rakeshsoniiii/LLMs) informed this implementation:
- **Chapter 2 and 4:** tokenization and overlapping sequences in [gpt.py](https://github.com/rakeshsoniiii/LLMs/blob/main/ch04/01_main-chapter-code/gpt.py).
- **Chapter 7:** local model HTTP requests, deterministic model settings, and evaluation in [ollama_evaluate.py](https://github.com/rakeshsoniiii/LLMs/blob/main/ch07/01_main-chapter-code/ollama_evaluate.py).
- The upstream source is attributed to Sebastian Raschka in its headers and distributed under its Apache 2.0 license. This project is an independent implementation informed by these patterns, rather than a redistributed GPT training model. No upstream model weights or exclusive course PDFs are included.

## Assignment 4 — evaluation

```bash
python evaluation/run_evaluation.py
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
# With requirements-gradio.txt installed, run the interface smoke test:
python tests/gradio_smoke.py
```

See [evaluation report](evaluation/REPORT.md), [20 questions](evaluation/questions.json), [raw results](evaluation/results.csv), and [integration test output](evaluation/TESTS.txt). The 20-question set covers 10 direct, 5 multi-passage, and 5 absent questions. The final retrieval was refined using this test set; its score is not an independent generalization estimate.

## Deployment

### Docker (local)

```bash
docker build -t edunexus-ai .
docker run --rm -p 8000:8000 -v edunexus-data:/app/data edunexus-ai
```

### Railway (cloud-ready configuration)

1. Push this repository to GitHub and create a Railway project from it.
2. Select Dockerfile build; `railway.json` configures the health check.
3. Set `LLM_PROVIDER=extractive` for the free deterministic demonstration, or configure a model endpoint and credentials as private variables.
4. Attach persistent storage at `/app/data`; ensure the app user can write there, or configure an appropriate writable `DATABASE_PATH`.
5. Generate a Railway domain and open it over HTTPS. Hosting may incur costs, and actual provider availability must be verified.
6. Test registration, upload, retrieval, refusal, and analytics after deployment.

The platform is **deployment-ready prototype**, not a security-audited production service. Before genuine public production use, add externally enforced rate limits, distributed caching/DB, persistent backups, privacy/data retention controls, TLS, comprehensive semantic evaluation and security review. Do not upload confidential documents to a public demonstration. In-memory rate limiting is single-process only; model evaluation and actual cloud deployment require a configured service.

## Documentation

- [API reference and examples](docs/API.md)
- [Demo walkthrough script](docs/DEMO.md)
- [Evaluation report](evaluation/REPORT.md)


## Verification status

See [extended retest](evaluation/RETEST.md) for 24 additional retrieval/refusal checks and the two simulated HTTP-provider contract tests. Retrieval, numerical-request refusal, comparison coverage and fallback cost accounting were improved during retesting.

- Automated backend integration tests: 14 passed, including real OCR and PDF extraction, streaming and authorization.
- Curated evaluation: 20/20 fact/refusal and source checks after retrieval tuning.
- The Gradio 5.50 runtime launched successfully; its config, registration, sample loading, streamed cited answer, summary and five practice prompts passed the smoke test. See [Gradio test output](evaluation/GRADIO_TEST.txt).
- The local visual browser test, configured real LLM and live cloud service could not be run in the build environment. A runnable browser-test script is included; the demonstration uses actual API responses, not fabricated screenshots.
