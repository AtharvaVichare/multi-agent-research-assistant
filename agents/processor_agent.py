from collections import OrderedDict


def processor_agent(search_results, max_sources=8, max_snippet_chars=600):
    """
    Processor Agent

    Cleans and prepares merged search results before they reach
    the Report Agent.

    Responsibilities:
    - Remove duplicate URLs
    - Remove duplicate titles (only within the same domain)
    - Remove empty/missing snippets
    - Truncate overly long snippets
    - Coerce reliability to a safe numeric value
    - Sort by reliability, then snippet richness
    - Keep the best N sources
    """

    seen_urls = set()
    seen_title_domain_pairs = set()

    cleaned = []

    for result in search_results:

        url = (result.get("url") or "").strip()
        title = (result.get("title") or "").strip().lower()
        snippet = (result.get("snippet") or "").strip()
        domain = (result.get("domain") or "").strip().lower()

        if not url or not snippet:
            continue

        if len(snippet) > max_snippet_chars:
            snippet = snippet[:max_snippet_chars].rsplit(" ", 1)[0] + "..."

        if url in seen_urls:
            continue

        # Only treat as a title-duplicate if it's the same domain too —
        # avoids wrongly dropping distinct sources that happen to share
        # a generic title.
        title_key = (title, domain)
        if title_key in seen_title_domain_pairs:
            continue

        # Coerce reliability safely
        try:
            reliability = float(result.get("reliability", 1))
        except (TypeError, ValueError):
            reliability = 1

        result = dict(result)  # avoid mutating the caller's original dict
        result["reliability"] = reliability
        result["snippet"] = snippet  # store the (possibly truncated) snippet

        seen_urls.add(url)
        seen_title_domain_pairs.add(title_key)

        cleaned.append(result)

    cleaned.sort(
        key=lambda x: (x["reliability"], len(x["snippet"])),
        reverse=True
    )

    return cleaned[:max_sources]