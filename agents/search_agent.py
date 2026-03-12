"""SearchAgent: fetches top search results from Brave Search API."""

import os
import time
import random
import logging
from typing import Optional

import requests

logger = logging.getLogger(__name__)

# Brave Search API endpoint
BRAVE_API_URL = "https://api.search.brave.com/res/v1/web/search"

# Retry configuration
MAX_RETRIES = 4
BASE_DELAY = 1.0  # seconds
MAX_DELAY = 30.0  # seconds


class SearchAgentError(Exception):
    """Raised when the SearchAgent encounters an unrecoverable error."""


class SearchAgent:
    """
    Fetches the top N web search results for a given topic using the Brave Search API.

    Returns a list of dicts with keys: title, url, snippet.
    """

    def __init__(self, api_key: Optional[str] = None, num_results: int = 5):
        self.api_key = api_key or os.environ.get("BRAVE_API_KEY")
        if not self.api_key:
            raise SearchAgentError(
                "BRAVE_API_KEY is not set. Provide it via the environment or "
                "pass it as the api_key argument."
            )
        self.num_results = num_results

    def search(self, topic: str) -> list[dict]:
        """
        Search for the given topic and return a list of result dicts.

        Each result contains:
          - title (str): page title
          - url (str): page URL
          - snippet (str): short description / meta excerpt

        Retries on transient errors (429, 5xx) with exponential backoff + jitter.

        Raises:
            SearchAgentError: on authentication failure or after exhausting retries.
        """
        logger.info("SearchAgent: querying Brave for topic=%r", topic)

        headers = {
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "X-Subscription-Token": self.api_key,
        }
        params = {
            "q": topic,
            "count": self.num_results,
            "safesearch": "moderate",
        }

        last_exc: Optional[Exception] = None

        for attempt in range(MAX_RETRIES):
            try:
                response = requests.get(
                    BRAVE_API_URL,
                    headers=headers,
                    params=params,
                    timeout=15,
                )

                if response.status_code == 200:
                    return self._parse_results(response.json())

                if response.status_code == 401:
                    raise SearchAgentError(
                        "Brave Search API authentication failed. "
                        "Check your BRAVE_API_KEY."
                    )

                if response.status_code == 429 or response.status_code >= 500:
                    # Transient — retry with backoff
                    delay = _backoff_delay(attempt)
                    logger.warning(
                        "SearchAgent: HTTP %s on attempt %d/%d, retrying in %.1fs",
                        response.status_code,
                        attempt + 1,
                        MAX_RETRIES,
                        delay,
                    )
                    time.sleep(delay)
                    last_exc = requests.HTTPError(response=response)
                    continue

                # Unexpected client-side error — don't retry
                response.raise_for_status()

            except requests.ConnectionError as exc:
                delay = _backoff_delay(attempt)
                logger.warning(
                    "SearchAgent: connection error on attempt %d/%d, retrying in %.1fs: %s",
                    attempt + 1,
                    MAX_RETRIES,
                    delay,
                    exc,
                )
                last_exc = exc
                time.sleep(delay)

            except requests.Timeout as exc:
                delay = _backoff_delay(attempt)
                logger.warning(
                    "SearchAgent: request timed out on attempt %d/%d, retrying in %.1fs",
                    attempt + 1,
                    MAX_RETRIES,
                    delay,
                )
                last_exc = exc
                time.sleep(delay)

        raise SearchAgentError(
            f"Brave Search API failed after {MAX_RETRIES} attempts."
        ) from last_exc

    def _parse_results(self, data: dict) -> list[dict]:
        """Extract and normalize result items from the Brave API response."""
        results = []
        web_results = data.get("web", {}).get("results", [])

        for item in web_results[: self.num_results]:
            results.append(
                {
                    "title": item.get("title", "").strip(),
                    "url": item.get("url", "").strip(),
                    "snippet": item.get("description", "").strip(),
                }
            )

        logger.info("SearchAgent: retrieved %d results", len(results))
        return results


def _backoff_delay(attempt: int) -> float:
    """Compute exponential backoff with full jitter."""
    delay = min(BASE_DELAY * (2**attempt), MAX_DELAY)
    return delay + random.uniform(0, delay * 0.1)
