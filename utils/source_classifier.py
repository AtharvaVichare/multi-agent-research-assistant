from urllib.parse import urlparse


SOURCE_RULES = {
    ".gov": ("Government", 5),
    ".edu": ("Educational", 5),

    "nih.gov": ("Government", 5),
    "ncbi.nlm.nih.gov": ("Scientific Journal", 5),
    "arxiv.org": ("Research Paper", 5),
    "ieee.org": ("Scientific Journal", 5),
    "acm.org": ("Scientific Journal", 5),
    "nature.com": ("Scientific Journal", 5),
    "springer.com": ("Scientific Journal", 5),

    "aws.amazon.com": ("Official Documentation", 5),
    "learn.microsoft.com": ("Official Documentation", 5),
    "cloud.google.com": ("Official Documentation", 5),
    "docs.python.org": ("Official Documentation", 5),
    "openai.com": ("Official Documentation", 5),

    "wikipedia.org": ("Encyclopedia", 4),
    "britannica.com": ("Encyclopedia", 4),

    "reuters.com": ("News", 4),
    "bbc.com": ("News", 4),
    "nytimes.com": ("News", 4),

    "stackoverflow.com": ("Community", 2),
    "reddit.com": ("Community", 2),
    "medium.com": ("Blog", 2),
    "dev.to": ("Blog", 2),
    "substack.com": ("Blog", 2)
}

def get_domain(url):
    """
    Extracts the domain from a URL.
    """

    try:
        return urlparse(url).netloc.lower()

    except Exception:
        return "unknown"

def classify_source(url):
    """
    Returns:
        category
        reliability score
    """

    domain = get_domain(url)

    for key, value in SOURCE_RULES.items():

        if key in domain:
            return value

    if domain.endswith(".gov"):
        return ("Government", 5)

    if domain.endswith(".edu"):
        return ("Educational", 5)

    return ("General Web", 3)    