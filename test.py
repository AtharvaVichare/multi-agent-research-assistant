from utils.logger import Logger

logger = Logger()

logger.save_text(
    "report.md",
    "# Hello\nThis is a test report."
)

logger.save_json(
    "search.json",
    [
        {
            "title": "Example",
            "url": "https://example.com"
        }
    ]
)

logger.info()