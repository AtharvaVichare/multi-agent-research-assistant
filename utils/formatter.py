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

    for section, items in sections.items():

        if not items:
            continue

        text += f"## {section}\n\n"

        for i, r in enumerate(items, start=1):

            text += f"""
Source {i}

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

    return text