# Verified Research

A multi-agent research assistant that answers open-ended questions by searching the web, synthesising a structured report, and then **fact-checking that report against the sources it retrieved** — automatically re-searching when the verification step finds gaps.

Built with LangGraph, Groq, and Tavily.

---

## Why this exists

Most LLM research tools are a single call: search, stuff the results into a prompt, return prose. The output is fluent and often wrong in ways the user can't see.

This project separates **generation** from **verification**. A dedicated Critic agent reads the finished report alongside the raw search results and decides, claim by claim, whether the evidence actually supports what was written. Its verdict feeds back into the pipeline: unsupported claims and evidence gaps trigger a new round of targeted searches, not a full re-run.

The result is a report you can audit — every claim is labelled as traced to a source, unsupported, or contested between sources.

---

## Architecture

```
                    ┌─────────────┐
                    │   Planner   │  decomposes the question into
                    └──────┬──────┘  3–6 non-overlapping sub-queries
                           │
                    ┌──────▼──────┐
              ┌────▶│   Search    │  Tavily, one call per sub-query
              │     └──────┬──────┘  classifies + scores each source
              │            │
              │     ┌──────▼──────┐
              │     │  Processor  │  dedupes by URL and title+domain,
              │     └──────┬──────┘  truncates snippets, ranks by trust
              │            │
              │     ┌──────▼──────┐
              │     │   Report    │  synthesises a structured report
              │     └──────┬──────┘  using ONLY retrieved sources
              │            │
              │     ┌──────▼──────┐
              │     │   Critic    │  verifies each claim against evidence
              │     └──────┬──────┘  returns structured JSON verdict
              │            │
              │      ┌─────▼─────┐
              └──────┤  gaps?    ├──────▶ done
             refine  └───────────┘
          (targeted queries
           for missing evidence)
```

Orchestration is a LangGraph state machine. The loop-back edge is conditional: the Critic's verdict, not a fixed iteration count, decides whether another research pass happens. An iteration cap prevents runaway loops on questions that no amount of searching will resolve.

---

## The agents

| Agent | Job | Model |
|---|---|---|
| **Planner** | Break the question into independent sub-queries. On re-search, generate *targeted* queries from the Critic's reported gaps rather than repeating the original plan. | `gpt-oss-20b` |
| **Search** | Query Tavily per sub-query. Classify each result by domain into a category and a 1–5 reliability score. | — |
| **Processor** | Merge results across sub-queries. Deduplicate by URL, and by title within the same domain. Truncate snippets. Rank by reliability. | — |
| **Report** | Write a structured report (Executive Summary / Key Findings / Detailed Analysis / Community Insights / References) using only the supplied sources, with explicit rules for how to treat each trust tier. | `gpt-oss-120b` |
| **Critic** | Verify the report against the evidence. Return supported claims, unsupported claims, source conflicts, and evidence gaps as JSON. | `gpt-oss-120b` |

---

## Design decisions

**Source reliability tiering.** Search results are classified into Authoritative (4–5), Community (2–3), and Low Trust (0–1) tiers. Low-trust sources aren't filtered out — they're kept and clearly marked, and the Report agent is instructed to use them only when corroborated elsewhere, with an explicit label. Hiding weak sources makes the output look more confident than it is; marking them keeps the epistemic status visible.

**Source conflicts are not errors.** When two credible sources disagree on a date, a number, or a cause, that's a real feature of the evidence, not a mistake in the report. The Critic reports these separately from unsupported claims — because more searching won't resolve a genuine historical disagreement, and treating it as a gap would loop forever.

**Attributed claims are verified differently.** A report saying "Source 3 proposes X" only needs the source to actually say X — the underlying theory doesn't need independent corroboration. Without this distinction the Critic flags every properly-hedged claim as unsupported.

**Mixed-model routing.** Planning is structured query generation and runs on the smaller model at low reasoning effort. Verification and synthesis run on the larger model, because a wrong verdict from the Critic is more expensive than the tokens saved.

**Failure handling is explicit.** Reasoning models can consume their entire token budget before writing visible output, so every LLM call checks for empty content and truncation (`finish_reason == "length"`) and degrades reasoning effort on retry. Rate limits are distinguished by type — a per-minute limit is retryable, a daily quota is not, and retrying it just wastes time. Internal failures are tagged as `system_error` and routed separately, so the pipeline never mistakes its own error message for a research finding.

---

## Setup

```bash
git clone https://github.com/AtharvaVichare/multi-agent-research-assistant.git
cd multi-agent-research-assistant
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```
GROQ_API_KEY=your_groq_key
TAVILY_API_KEY=your_tavily_key
```

Optional, for run tracing:

```
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_langsmith_key
LANGCHAIN_PROJECT=research-assistant
```

Get keys from [console.groq.com](https://console.groq.com) and [tavily.com](https://tavily.com) — both have free tiers.

---

## Running it

Web interface:

```bash
streamlit run app.py
```

Command line:

```bash
python main.py
```

Both accept a question and a maximum number of refinement passes. Every run writes its full state — raw search results, processed sources, report, and verification JSON — to a timestamped folder under `logs/`.

---

## Project structure

```
agents/
  planner_agent.py      query planning + gap-driven refinement
  SearchAgent.py        Tavily search + source classification
  processor_agent.py    dedupe, truncate, rank
  RetrievAgent.py       report synthesis
  CriticAgent.py        claim verification
utils/
  source_classifier.py  domain → category + reliability score
  formatter.py          renders sources into the prompt format
  logger.py             per-run logging
graph.py                LangGraph state machine
app.py                  Streamlit interface
main.py                 CLI entry point
```

---

## Known limitations

- Sub-queries run sequentially, not in parallel — wall-clock time scales linearly with the number of queries per pass.
- No automated evaluation. The Critic's accuracy has been assessed by inspecting individual runs, not measured against a labelled set.
- Verification quality is model-dependent. Smaller models tested in this role produced confident false positives — inventing citation mismatches that didn't exist — which is worse than missing real ones.
- No persistence between sessions; each question starts from an empty state.

---

## Possible next steps

- Parallelise the search node
- A fixed regression set of questions with known failure modes, run after every change
- Deterministic citation checking — cross-referencing `Source N` mentions in the body against the References section is a string operation, not a job for an LLM
- Session memory via LangGraph checkpointing
