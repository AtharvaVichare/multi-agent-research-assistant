import json
import os
import time

from groq import Groq

from utils.env import ensure_env

ensure_env()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))


def planner_agent(question, max_retries=3):
    """
    Planner Agent

    Responsibilities:
    - Break a complex research question into independent search queries
    - Keep queries non-overlapping and focused
    """

    prompt = f"""
You are an expert research planner.

Your job is to break the user's question into
independent search queries.

Rules:

- Return between 3 and 6 search queries.
- Each query should cover one aspect.
- Queries should not overlap.
- For simple factual questions, return only one query.

Return ONLY JSON.

Example:

{{
    "queries":[
        "What is Retrieval-Augmented Generation?",
        "Advantages of RAG",
        "Disadvantages of RAG",
        "RAG vs Fine-Tuning"
    ]
}}

Question:

{question}
"""

    return _call_planner(prompt, fallback_queries=[question], max_retries=max_retries)


def refine_planner(question, missing_topics, unsupported_claims, max_retries=3):
    """
    Refinement step for the feedback loop.

    Given the original question plus what the Critic flagged as
    missing or unsupported, generate a small set of targeted
    follow-up search queries to fill those specific gaps.
    """

    if not missing_topics and not unsupported_claims:
        return {"queries": []}

    prompt = f"""
You are an expert research planner performing a follow-up search.

The original question was:
{question}

A fact-checker reviewed a draft report and found the following gaps.

Missing topics (not covered by any source found so far):
{json.dumps(missing_topics, indent=2)}

Unsupported claims (stated in the report but not backed by evidence):
{json.dumps(unsupported_claims, indent=2)}

Your job is to generate 1 to 3 NEW, targeted search queries that would
help find evidence for these specific gaps. Do not repeat the original
broad research plan — focus only on filling these gaps.

Return ONLY JSON in this format:

{{
    "queries": [
        "...",
        "..."
    ]
}}
"""

    return _call_planner(prompt, fallback_queries=[], max_retries=max_retries)


def _call_planner(prompt, fallback_queries, max_retries):
    """Shared Groq call + parsing logic for planner_agent and refine_planner."""

    last_error = None

    for attempt in range(1, max_retries + 1):
        try:
            response = client.chat.completions.create(
                model="openai/gpt-oss-20b",
                temperature=0,
                max_tokens=500,
                reasoning_effort="low",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a research planner. Return JSON only."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )
            break

        except Exception as e:
            last_error = e
            print(f"[Planner Agent] API call failed (attempt {attempt}/{max_retries}): {e}")
            if attempt < max_retries:
                time.sleep(1.5 * attempt)
            else:
                print(f"[Planner Agent] All retries failed: {last_error}")
                return {"queries": fallback_queries}

    content = response.choices[0].message.content.strip()

    if content.startswith("```"):
        content = (
            content
            .replace("```json", "")
            .replace("```", "")
            .strip()
        )

    try:
        result = json.loads(content)
        queries = result.get("queries", [])

        # basic sanity checks — don't let a malformed response through silently
        if not isinstance(queries, list) or not all(isinstance(q, str) for q in queries):
            print(f"[Planner Agent] Malformed queries in response: {result}")
            return {"queries": fallback_queries}

        return {"queries": queries}

    except Exception as e:
        print(f"[Planner Agent] JSON parse failed: {e}")
        print(f"[Planner Agent] Raw content (first 500 chars): {content[:500]}")
        return {"queries": fallback_queries}