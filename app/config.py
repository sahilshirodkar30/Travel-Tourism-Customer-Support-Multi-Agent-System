from pathlib import Path
from dotenv import load_dotenv
import os
from functools import lru_cache

from langchain_openai import ChatOpenAI
from langchain_groq import ChatGroq

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


@lru_cache(maxsize=1)
def get_llm():

    provider = os.getenv("LLM_PROVIDER", "groq").lower()

    if provider == "groq":
        return ChatGroq(
            model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
            api_key=os.getenv("GROQ_API_KEY"),
            temperature=0,
            timeout=60,
            max_retries=1
        )

    elif provider == "deepseek":
        return ChatOpenAI(
            model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
            api_key=os.getenv("DEEPSEEK_API_KEY"),
            base_url="https://api.deepseek.com",
            temperature=0,
            timeout=60,
            max_retries=1
        )

    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")