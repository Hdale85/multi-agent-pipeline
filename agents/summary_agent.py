"""SummaryAgent: synthesizes search results into a concise summary via Claude."""

import os
import logging
from typing import Optional

import anthropic

logger = logging.getLogger(__name__)

MODEL = "claude-opus-4-6"

SYSTEM_PROMPT = (
    "You are an expert research analyst. "
    "You synthesize information from multiple web sources into clear, accurate summaries. "
    "Write for a technically literate audience. "
    "Be concise, factual, and well-structured."
)


class SummaryAgentError(Exception):
    """Raised when the SummaryAgent encounters an unrecoverable error."""


class SummaryAgent:
    """
    Calls the Claude API to produce a 3-paragraph summary of search results.

    Uses streaming to avoid request timeouts on long outputs.
    The Anthropic SDK automatically retries on rate limits (429) and server
    errors (5xx) with exponential backoff.
    """

    def __init__(self, api_key: Optional[str] = None):
        api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise SummaryAgentError(
                "ANTHROPIC_API_KEY is not set. Provide it via the environment or "
                "pass it as the api_key argument."
            )
        # max_retries=4 tells the SDK to retry transient errors automatically
        self.client = anthropic.Anthropic(api_key=api_key, max_retries=4)

    def summarize(self, topic: str, results: list[dict]) -> str:
        """
        Produce a 3-paragraph summary of the search results for the given topic.

        Args:
            topic: The research topic string.
            results: List of {title, url, snippet} dicts from SearchAgent.

        Returns:
            A markdown-formatted 3-paragraph summary string.

        Raises:
            SummaryAgentError: on API authentication failure or other errors.
        """
        if not results:
            raise SummaryAgentError("Cannot summarize: no search results provided.")

        user_message = _build_user_message(topic, results)
        logger.info("SummaryAgent: requesting summary from %s for topic=%r", MODEL, topic)

        try:
            # Use streaming to prevent HTTP timeouts on longer outputs
            with self.client.messages.stream(
                model=MODEL,
                max_tokens=1024,
                thinking={"type": "adaptive"},
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_message}],
            ) as stream:
                summary = stream.get_final_message()

            # Extract text blocks (adaptive thinking may also emit thinking blocks)
            text = "\n\n".join(
                block.text
                for block in summary.content
                if block.type == "text"
            ).strip()

            logger.info(
                "SummaryAgent: summary complete (%d tokens output)",
                summary.usage.output_tokens,
            )
            return text

        except anthropic.AuthenticationError as exc:
            raise SummaryAgentError(
                "Claude API authentication failed. Check your ANTHROPIC_API_KEY."
            ) from exc
        except anthropic.BadRequestError as exc:
            raise SummaryAgentError(f"Claude API bad request: {exc.message}") from exc
        except anthropic.APIConnectionError as exc:
            raise SummaryAgentError(
                "Could not connect to the Claude API. Check your network."
            ) from exc
        except anthropic.APIStatusError as exc:
            raise SummaryAgentError(
                f"Claude API error ({exc.status_code}): {exc.message}"
            ) from exc


def _build_user_message(topic: str, results: list[dict]) -> str:
    """Format search results into a structured prompt for Claude."""
    lines = [
        f"Please write a concise 3-paragraph summary about the following topic:",
        f"**Topic:** {topic}",
        "",
        "Here are the top search results to draw from:",
        "",
    ]

    for i, result in enumerate(results, 1):
        lines.append(f"### Source {i}: {result['title']}")
        lines.append(f"URL: {result['url']}")
        lines.append(f"Excerpt: {result['snippet']}")
        lines.append("")

    lines += [
        "Write exactly 3 paragraphs:",
        "1. An overview of the topic and its current state",
        "2. Key trends, developments, or findings",
        "3. Implications, challenges, or future outlook",
        "",
        "Be specific and cite details from the sources above where relevant.",
    ]

    return "\n".join(lines)
