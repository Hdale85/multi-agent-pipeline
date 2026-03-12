#!/usr/bin/env python3
"""
Multi-Agent Research Pipeline
==============================
Runs three agents in sequence:
  1. SearchAgent  — fetches top 5 results from Brave Search
  2. SummaryAgent — synthesizes a 3-paragraph summary via Claude
  3. ReportAgent  — writes a markdown report to reports/{slug}.md

Usage:
    python main.py "topic here"
"""

import argparse
import logging
import sys

from dotenv import load_dotenv

from agents import SearchAgent, SummaryAgent, ReportAgent
from agents.search_agent import SearchAgentError
from agents.summary_agent import SummaryAgentError
from agents.report_agent import ReportAgentError

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("pipeline")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Multi-Agent Research Pipeline: search → summarize → report",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "topic",
        help="Research topic to investigate (wrap in quotes for multi-word topics)",
    )
    parser.add_argument(
        "--num-results",
        type=int,
        default=5,
        metavar="N",
        help="Number of search results to fetch (default: 5)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable debug-level logging",
    )
    return parser.parse_args()


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------

def run_pipeline(topic: str, num_results: int = 5) -> None:
    """
    Execute the full research pipeline for the given topic.

    Steps:
      1. SearchAgent searches Brave for the topic.
      2. SummaryAgent calls Claude to produce a 3-paragraph summary.
      3. ReportAgent writes the report to reports/{slug}.md.
    """
    print(f"\n{'='*60}")
    print(f"  Multi-Agent Research Pipeline")
    print(f"  Topic: {topic}")
    print(f"{'='*60}\n")

    # ------------------------------------------------------------------
    # Step 1: Search
    # ------------------------------------------------------------------
    print("[1/3] Searching Brave for top results...")
    try:
        search_agent = SearchAgent(num_results=num_results)
        results = search_agent.search(topic)
    except SearchAgentError as exc:
        logger.error("SearchAgent failed: %s", exc)
        sys.exit(1)

    print(f"      Found {len(results)} result(s):\n")
    for i, r in enumerate(results, 1):
        print(f"      {i}. {r['title']}")
        print(f"         {r['url']}")
    print()

    # ------------------------------------------------------------------
    # Step 2: Summarize
    # ------------------------------------------------------------------
    print("[2/3] Generating summary with Claude (streaming)...")
    try:
        summary_agent = SummaryAgent()
        summary = summary_agent.summarize(topic, results)
    except SummaryAgentError as exc:
        logger.error("SummaryAgent failed: %s", exc)
        sys.exit(1)

    print("\n--- Summary Preview ---")
    # Show the first ~400 characters as a preview
    preview = summary[:400].rstrip()
    if len(summary) > 400:
        preview += "..."
    print(preview)
    print("-----------------------\n")

    # ------------------------------------------------------------------
    # Step 3: Write report
    # ------------------------------------------------------------------
    print("[3/3] Writing markdown report...")
    try:
        report_agent = ReportAgent()
        report_path = report_agent.generate(topic, summary, results)
    except ReportAgentError as exc:
        logger.error("ReportAgent failed: %s", exc)
        sys.exit(1)

    print(f"\n{'='*60}")
    print(f"  Report saved to: {report_path}")
    print(f"{'='*60}\n")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    # Load .env file (silently ignored if it doesn't exist)
    load_dotenv()

    args = parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    if not args.topic.strip():
        print("Error: topic cannot be empty.", file=sys.stderr)
        sys.exit(1)

    run_pipeline(topic=args.topic.strip(), num_results=args.num_results)


if __name__ == "__main__":
    main()
