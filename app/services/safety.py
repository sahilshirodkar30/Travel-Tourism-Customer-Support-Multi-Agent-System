
import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from nemoguardrails import LLMRails, RailsConfig


# Project root directory
ROOT = Path(__file__).resolve().parents[2]

# Load environment variables before initializing NeMo
load_dotenv(ROOT / ".env")


@lru_cache(maxsize=1)
def rails():
    config = RailsConfig.from_path(
        str(ROOT / "guardrails")
    )

    return LLMRails(config)


async def allowed(messages):
    print("[DEBUG] Safety check started")

    result = await rails().check_async(messages=messages)

    print("[DEBUG] Safety result:", result.status)

    status = getattr(result.status, "value", result.status)

    return str(status).lower() == "passed"
