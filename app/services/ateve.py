
import os
import logging
import requests

logger = logging.getLogger(__name__)

BASE_URL = "https://api.ateve.ai"


def search(query, domains=None):
    key = os.getenv("ATEVE_API_KEY")

    if not key:
        raise ValueError("ATEVE_API_KEY is missing")

    payload = {
        "query": query,
        "max_results": 5,
        "content": {
            "highlights": True,
            "text": {
                "format": "text",
                "max_characters": 5000
            }
        }
    }

    if domains:
        payload["include_domains"] = domains

    response = requests.post(
        f"{BASE_URL}/v1/search",
        headers={
            "Authorization": f"Bearer {key.strip()}",
            "Content-Type": "application/json"
        },
        json=payload,
        timeout=60
    )

    logger.info("Ateve status: %s", response.status_code)

    if not response.ok:
        raise RuntimeError(
            f"Ateve HTTP {response.status_code}: "
            f"{response.text[:1000]}"
        )

    data = response.json()

    results = data.get("results")

    if not isinstance(results, list):
        raise ValueError("Invalid Ateve response")

    return results


def evidence(results, compact=True):
    blocks = []

    for i, r in enumerate(results, 1):
        excerpt = "\n".join(r.get("highlights") or [])

        if compact:
            body = excerpt or r.get("snippet", "")
        else:
            body = (
                r.get("text")
                or r.get("snippet")
                or excerpt
            )

        blocks.append(
            f'[{i}] {r.get("title", "Untitled")}\n'
            f'URL: {r.get("url", "")}\n'
            f'Published: {r.get("published_at", "Unknown")}\n'
            f'{body}'
        )

    return "\n\n".join(blocks)
