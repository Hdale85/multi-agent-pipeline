"""ReportAgent: formats summary and sources into a markdown report file."""

import os
import re
import logging
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)

REPORTS_DIR = Path(__file__).parent.parent / "reports"


class ReportAgentError(Exception):
    """Raised when the ReportAgent encounters an unrecoverable error."""


class ReportAgent:
    """
    Formats the summary and source list into a clean markdown report and
    writes it to reports/{topic_slug}.md.
    """

    def __init__(self, reports_dir: Path | str | None = None):
        self.reports_dir = Path(reports_dir) if reports_dir else REPORTS_DIR

    def generate(self, topic: str, summary: str, results: list[dict]) -> Path:
        """
        Write a markdown report to reports/{topic_slug}.md.

        Args:
            topic: The original research topic string.
            summary: The 3-paragraph summary from SummaryAgent.
            results: List of {title, url, snippet} dicts from SearchAgent.

        Returns:
            The Path to the written report file.

        Raises:
            ReportAgentError: if the file cannot be written.
        """
        slug = _slugify(topic)
        filename = f"{slug}.md"
        output_path = self.reports_dir / filename

        report = _build_report(topic, summary, results)

        try:
            self.reports_dir.mkdir(parents=True, exist_ok=True)
            output_path.write_text(report, encoding="utf-8")
        except OSError as exc:
            raise ReportAgentError(
                f"Failed to write report to {output_path}: {exc}"
            ) from exc

        logger.info("ReportAgent: report written to %s", output_path)
        return output_path


def _build_report(topic: str, summary: str, results: list[dict]) -> str:
    """Assemble the full markdown report string."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    lines = [
        f"# Research Report: {topic}",
        "",
        f"*Generated on {now} by the Multi-Agent Research Pipeline*",
        "",
        "---",
        "",
        "## Summary",
        "",
        summary,
        "",
        "---",
        "",
        "## Sources",
        "",
    ]

    for i, result in enumerate(results, 1):
        title = result.get("title") or "Untitled"
        url = result.get("url", "")
        snippet = result.get("snippet", "")

        lines.append(f"### {i}. {title}")
        if url:
            lines.append(f"**URL:** [{url}]({url})")
        if snippet:
            lines.append(f"**Excerpt:** {snippet}")
        lines.append("")

    lines += [
        "---",
        "",
        "*This report was automatically generated. Always verify information against primary sources.*",
        "",
    ]

    return "\n".join(lines)


def _slugify(text: str) -> str:
    """Convert a topic string to a safe filename slug."""
    # Lowercase, replace spaces/special chars with hyphens, collapse multiples
    slug = text.lower().strip()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s_]+", "-", slug)
    slug = re.sub(r"-+", "-", slug)
    slug = slug.strip("-")
    # Truncate to keep filenames reasonable
    return slug[:80]
