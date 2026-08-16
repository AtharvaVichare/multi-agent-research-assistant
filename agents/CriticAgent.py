import json
import os
import time

from groq import Groq

from utils.env import ensure_env

ensure_env()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))


def critic_agent(report, findings, max_retries=3):
    """
    Critic Agent

    Responsibilities:
    - Verify report against evidence
    - Detect unsupported claims
    - Detect missing evidence
    - Detect source conflicts
    - Decide whether more research is needed
    """

    prompt = f"""
You are an expert fact-checking AI.

Your task is to verify the report ONLY using the supplied search results.
Decision Rules:

1. If unsupported_claims is NOT empty,
   requires_research MUST be true.

2. If missing_topics is NOT empty,
   requires_research MUST be true.

3. requires_research should be false ONLY if:
   - unsupported_claims is empty
   - AND missing_topics is empty.

4. If the report attributes a claim to a specific source or frames it as
   one theory among several (e.g. "Source 3 suggests...", "One theory is..."),
   verify only that the source actually makes that claim — do NOT treat
   the underlying theory itself as needing independent corroboration.
   Only flag it as unsupported if the cited source does not actually say this.

5. If historical/scientific consensus genuinely does not exist on a topic
   (multiple credible sources disagree), do not treat this as "missing evidence."
   Instead, confidence should reflect that disagreement exists, and
   requires_research should be false if the disagreement itself is well-documented.

6. If two or more supplied sources genuinely disagree on a specific fact
   (e.g. a date, age, or number), and the report states only one version
   without noting the disagreement, this is a "source_conflict" — NOT an
   unsupported claim. List these separately.

7. Keep every list concise. Use short phrases, not full sentences, for each
   claim or topic. This keeps your response compact and avoids truncation.

Return valid JSON only.
==========================
SEARCH RESULTS
==========================

{findings}

==========================
REPORT
==========================

{report}

==========================

Return ONLY valid JSON. Keep it compact - short entries, no long prose.

Schema:

{{
    "confidence": "High | Medium | Low",
    "requires_research": true,
    "supported_claims": [
        "...",
        "..."
    ],
    "unsupported_claims": [
        "...",
        "..."
    ],
    "missing_topics": [
        "...",
        "..."
    ],
    "source_conflicts": [
        {{
            "claim": "...",
            "conflicting_sources": ["Source 2 says X", "Source 5 says Y"]
        }}
    ]
}}
"""

    last_error = None

    for attempt in range(1, max_retries + 1):
        try:
            response = client.chat.completions.create(
                model="openai/gpt-oss-120b",
                temperature=0,
                max_tokens=3000,          # raised from 2000 - was likely truncating
                reasoning_effort="low",   # lowered from "medium" - Critic needs less reasoning depth than the Report Agent, and this leaves more budget for output
                messages=[
                    {
                        "role": "system",
                        "content": "You are a research verification expert. Return JSON only."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )

            choice = response.choices[0]
            content = (choice.message.content or "").strip()

            if choice.finish_reason == "length":
                print(
                    f"[Critic Agent] ⚠️ Response truncated on attempt {attempt} "
                    "(hit max_tokens). Will likely fail JSON parsing."
                )

            if not content:
                print(f"[Critic Agent] Empty response on attempt {attempt}, retrying.")
                if attempt < max_retries:
                    time.sleep(1.5 * attempt)
                    continue

            break  # got a non-empty response, exit retry loop

        except Exception as e:
            last_error = e
            print(f"[Critic Agent] API call failed (attempt {attempt}/{max_retries}): {e}")
            if attempt < max_retries:
                time.sleep(2 * attempt)
            else:
                return {
                    "confidence": "Low",
                    "requires_research": True,
                    "supported_claims": [],
                    "unsupported_claims": [],
                    "missing_topics": [],
                    "source_conflicts": [],
                    "system_error": f"Critic Agent API call failed after {max_retries} attempts: {last_error}"
                }

    # Remove accidental markdown fences
    if content.startswith("```"):
        content = content.replace("```json", "").replace("```", "").strip()

    try:
        result = json.loads(content)

    except Exception as e:
        print(f"[Critic Agent] JSON parse failed: {e}")
        print(f"[Critic Agent] Raw content (first 500 chars): {content[:500]}")
        # FIXED: tag as system_error, NOT as a real unsupported claim —
        # this stops refine_planner from treating the parse failure itself
        # as a research topic to search for.
        return {
            "confidence": "Low",
            "requires_research": True,
            "supported_claims": [],
            "unsupported_claims": [],
            "missing_topics": [],
            "source_conflicts": [],
            "system_error": f"Critic Agent failed to parse JSON response: {e}"
        }

    # --- Enforce decision rules in code, don't just trust the model ---
    unsupported = result.get("unsupported_claims", []) or []
    missing = result.get("missing_topics", []) or []

    if unsupported or missing:
        result["requires_research"] = True
    else:
        result.setdefault("requires_research", False)

    # Ensure all expected keys always exist
    result.setdefault("confidence", "Low")
    result.setdefault("supported_claims", [])
    result.setdefault("unsupported_claims", [])
    result.setdefault("missing_topics", [])
    result.setdefault("source_conflicts", [])

    return result