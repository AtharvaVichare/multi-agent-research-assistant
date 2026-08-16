"""Load `.env` before Groq/Tavily clients read API keys at import time."""

from dotenv import load_dotenv


def ensure_env() -> None:
    load_dotenv()


ensure_env()
