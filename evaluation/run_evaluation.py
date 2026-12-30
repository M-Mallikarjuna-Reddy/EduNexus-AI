"""Run the 20-question evaluation on the actual engine and source files."""
import csv,json,os,statistics,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ.setdefault("LLM_PROVIDER","extractive")
from app.engine import answer
from app.ingestion import parse
p=[x for f in sorted((ROOT/"samples").glob("*.txt")) for x in parse(f.name,f.read_bytes())]
qs=json.loads((ROOT/"evaluation/questions.json").read_text())
rows=[]
for q in qs:
    r=answer(q["question"],p)
    refs=sorted(set(f"{e['document']}:{e['page']}" for e in r["sources"]))
    exact=all(any(x.doc==e["document"] and x.page==e["page"] and e["quote"] in x.text for x in p) for e in r["sources"])
    declined=r["status"]=="unsupported"
    correct=declined if q["type"]=="absent" else not declined and all(x.lower() in r["answer"].lower() for x in q["expected"])
    source_ok=not refs if q["type"]=="absent" else exact and set(q["sources"]).issubset(refs)
    rows.append({"id":q["id"],"type":q["type"],"question":q["question"],"expected":"; ".join(q["expected"]) or "Decline unsupported question","answer":r["answer"],"expected_sources":"; ".join(q["sources"]),"sources":"; ".join(refs),"correct":correct,"source_accuracy":source_ok,"declined":declined,"latency_ms":r["latency_ms"],"status":r["status"]})
with (ROOT/"evaluation/results.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
counts={t:sum(r["correct"] for r in rows if r["type"]==t) for t in ("direct","multi","absent")}
report=f"""# EduNexus AI — Assignment 4 evaluation report

**Test mode:** {os.getenv("LLM_PROVIDER","extractive")} | **Dataset:** three original sample notes | **Questions:** 20

The evaluation executed the retrieval and response engine for every question, not a simulated score. Correctness uses explicit expected fact substrings or an appropriate unsupported response; source accuracy requires expected document/page IDs and exact extracted quotations. The test set is small, curated, and not independently blinded. Latency measures engine execution, excluding network and UI.

| Category | Correct | Total |
|---|---:|---:|
| Direct | {counts['direct']} | 10 |
| Multiple passages | {counts['multi']} | 5 |
| Unanswerable / proper refusal | {counts['absent']} | 5 |
| Overall | {sum(counts.values())} | 20 |

- Source accuracy: {sum(r['source_accuracy'] for r in rows)}/20 (absent cases require no source).
- Median engine latency: {statistics.median(r['latency_ms'] for r in rows):.2f} ms.
- Mean engine latency: {statistics.mean(r['latency_ms'] for r in rows):.2f} ms.
- Maximum engine latency: {max(r['latency_ms'] for r in rows):.2f} ms.

## Question-level results

| ID | Category | Question | Correct | Source accuracy | Declined | Time (ms) |
|---:|---|---|---|---|---|---:|
"""
for r in rows:
    report+=f"| {r['id']} | {r['type']} | {r['question']} | {'PASS' if r['correct'] else 'FAIL'} | {'PASS' if r['source_accuracy'] else 'FAIL'} | {'Yes' if r['declined'] else 'No'} | {r['latency_ms']:.2f} |\n"
report+="\n## Failures and limitations\n"
fail=[r for r in rows if not r["correct"] or not r["source_accuracy"]]
if fail:
    for r in fail: report+=f"- Q{r['id']}: {r['status']}; expected {r['expected']}; observed answer: {r['answer'].replace(chr(10),' ')}\n"
else:report+="- No failures on the curated dataset. This does not establish reliability on unseen questions.\n"
report+="\nExtractive mode quotes source evidence rather than running an LLM. Optional Ollama or an OpenAI-compatible endpoint should be separately evaluated for factual entailment, refusal quality, latency, and cost before production deployment. Source-overlap verification is a conservative heuristic, not a guarantee against hallucinations. See results.csv for exact answers and references.\n"
(ROOT/"evaluation/REPORT.md").write_text(report,encoding="utf-8")
print(report)
