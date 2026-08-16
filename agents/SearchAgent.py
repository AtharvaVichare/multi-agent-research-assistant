import os
import time

from tavily import TavilyClient

from utils.env import ensure_env
from utils.source_classifier import classify_source, get_domain

ensure_env()

client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))


def search_agent(question, max_results=10, min_reliability=2, max_retries=2):
    """
    Search Agent

    Responsibilities:
    - Search the web using Tavily
    - Classify sources
    - Filter out low-trust sources
    - Rank by reliability
    - Return structured + formatted results
    """

    response = None
    last_error = None

    for attempt in range(1, max_retries + 1):
        try:
            response = client.search(
                query=question,
                max_results=max_results,
                search_depth="advanced",
                include_answer=False,
                include_raw_content=False
            )
            break
        except Exception as e:
            last_error = e
            print(f"[Search Agent] Tavily call failed (attempt {attempt}/{max_retries}): {e}")
            if attempt < max_retries:
                time.sleep(1.5 * attempt)

    if response is None:
        print(f"[Search Agent] All retries failed for query '{question}': {last_error}")
        return [], f"# Search Results\n\nNo results — search failed: {last_error}\n"

    structured_results = []

    for result in response.get("results", []):

        title = result.get("title", "No title")
        url = result.get("url", "")
        snippet = result.get("content", "")

        if not url:
            continue  # skip junk entries with no URL

        domain = get_domain(url)
        category, reliability = classify_source(url)

        try:
            reliability = float(reliability)
        except (TypeError, ValueError):
            reliability = 1  # treat unknown reliability as low-trust

        structured_results.append({
            "title": title,
            "url": url,
            "domain": domain,
            "category": category,
            "reliability": reliability,
            "snippet": snippet
        })

    # Drop sources below the trust threshold instead of just labeling them
    structured_results = [
        r for r in structured_results if r["reliability"] >= min_reliability
    ]

    structured_results.sort(key=lambda x: x["reliability"], reverse=True)

    formatted_results = format_results(structured_results)

    return structured_results, formatted_results


def dedupe_results(results_list):
    """
    Merge and deduplicate structured results from multiple search_agent calls
    (e.g. one per Planner sub-query), keeping the highest-reliability version
    of any duplicate URL.
    """
    seen = {}
    for results in results_list:
        for r in results:
            url = r["url"]
            if url not in seen or r["reliability"] > seen[url]["reliability"]:
                seen[url] = r

    merged = list(seen.values())
    merged.sort(key=lambda x: x["reliability"], reverse=True)
    return merged


def format_results(results):
    text = "# Search Results\n\n"

    sections = {
        "Authoritative Sources": [],
        "Community Sources": [],
        "Low Trust Sources": []
    }

    for r in results:
        if r["reliability"] >= 4:
            sections["Authoritative Sources"].append(r)
        elif r["reliability"] >= 2:
            sections["Community Sources"].append(r)
        else:
            sections["Low Trust Sources"].append(r)

    global_index = 1  # numbering is now consistent across the whole document

    for section, items in sections.items():
        if not items:
            continue

        text += f"## {section}\n\n"

        for r in items:
            text += f"""
Source {global_index}

Title:
{r['title']}

Website:
{r['domain']}

Category:
{r['category']}

Reliability:
{r['reliability']}/5

URL:
{r['url']}

Snippet:
{r['snippet']}

------------------------------------------------------------

"""
            global_index += 1

    return text