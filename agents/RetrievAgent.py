import os
import time

from groq import Groq

from utils.env import ensure_env

ensure_env()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))


def report_agent(question, findings, max_retries=3):
    """
    Report Agent

    Responsibilities:
    - Synthesize a structured report from search findings only
    - Respect source trust tiers (Authoritative / Community / Low Trust)
    - Preserve source numbering for citation consistency
    - Flag when evidence is insufficient
    - Guard against truncation cutting off the References section
    - Guard against empty output caused by reasoning consuming the token budget
    """

    prompt = f"""
You are a professional research analyst.

You must answer ONLY using the search results provided below.

Question:
{question}

==============================
SEARCH RESULTS
==============================

{findings}

==============================

Instructions:

1. Prioritize information from Authoritative Sources.
2. Community Sources may only be used for opinions or practical experiences.
3. Low Trust Sources must NEVER be treated as standalone fact. You may only
   mention a claim from a Low Trust Source if it is corroborated by an
   Authoritative or Community source — and if you do, explicitly label it,
   e.g. "(also mentioned by a low-trust source, unconfirmed elsewhere)".
4. Ignore duplicate information — if multiple sources say the same thing,
   cite the highest-reliability one.
5. If the search results do not contain enough information to answer part
   of the question, explicitly say so rather than guessing.
6. Do NOT use your own knowledge beyond what is in the search results.
7. When citing a source, use its exact "Source N" number as given in the
   search results above. Do not renumber, reorder, or invent new numbers.
8. Keep the Detailed Analysis section focused and concise (aim for under
   400 words total). The References section MUST always be fully written
   out — never let length limits cut off or shorten the References list.
   If you are running long, shorten the Detailed Analysis further rather
   than risk truncating References.

Community Insights:
- Include this section ONLY if the supplied search results contain Community Sources.
- Do not invent community opinions.
- If there are no Community Sources, write "No community insights available."

References:
- List only the sources that were actually cited in the report above.
- Use their original "Source N" numbers and titles.
- Do not list sources you didn't actually use.
- This section must always be complete — write it in full even if it means
  trimming earlier sections.

Output exactly in this format:

# Executive Summary

# Key Findings

# Detailed Analysis

# Community Insights (if applicable)

# References
"""

    last_error = None

    for attempt in range(1, max_retries + 1):
        try:
            response = client.chat.completions.create(
                model="openai/gpt-oss-120b",
                temperature=0.2,
                max_tokens=4000,
                reasoning_effort="medium",
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert research analyst. Only use the provided search results."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )

            choice = response.choices[0]
            content = (choice.message.content or "").strip()

            # --- Guard: empty content, likely reasoning ate the whole budget ---
            if not content:
                print(
                    f"[Report Agent] ⚠️ Empty response on attempt {attempt} "
                    "(reasoning likely consumed the token budget). Retrying with lower reasoning effort."
                )
                if attempt < max_retries:
                    # retry immediately with reduced reasoning effort, no need to backoff-sleep here
                    retry_response = client.chat.completions.create(
                        model="openai/gpt-oss-120b",
                        temperature=0.2,
                        max_tokens=4000,
                        reasoning_effort="low",
                        messages=[
                            {
                                "role": "system",
                                "content": "You are an expert research analyst. Only use the provided search results."
                            },
                            {
                                "role": "user",
                                "content": prompt
                            }
                        ]
                    )
                    retry_choice = retry_response.choices[0]
                    content = (retry_choice.message.content or "").strip()
                    choice = retry_choice  # so finish_reason check below uses the retry's result

                if not content:
                    continue  # still empty, fall through to outer retry loop

            # --- Guard: truncation ---
            if choice.finish_reason == "length":
                print(
                    "[Report Agent] ⚠️ Report was truncated (hit max_tokens limit). "
                    "References section may be incomplete."
                )
                content += (
                    "\n\n*(Note: this report was cut short due to length limits. "
                    "The References section above may be incomplete.)*"
                )

            return content

        except Exception as e:
            last_error = e
            print(f"[Report Agent] API call failed (attempt {attempt}/{max_retries}): {e}")
            if attempt < max_retries:
                time.sleep(2 * attempt)

    # All retries exhausted
    print(f"[Report Agent] Failed after {max_retries} attempts: {last_error}")
    return (
        "# Executive Summary\n\n"
        "Report generation failed due to a repeated API error or empty response. Please retry.\n\n"
        "# Key Findings\n\n# Detailed Analysis\n\n# Community Insights\n\n"
        "No community insights available.\n\n# References\n\nNone."
    )
