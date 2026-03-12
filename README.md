# Multi-Agent Research Pipeline

A production-quality Python pipeline that chains three AI agents to research any topic:

1. **SearchAgent** — queries the Brave Search API for top 5 web results
2. **SummaryAgent** — calls Claude (`claude-opus-4-6`) to synthesize a 3-paragraph summary
3. **ReportAgent** — formats everything into a clean markdown report in `reports/`

---

## Architecture

```
python main.py "topic"
        │
        ▼
  ┌─────────────┐     [{title, url, snippet}, ...]     ┌──────────────┐
  │ SearchAgent │ ──────────────────────────────────▶  │ SummaryAgent │
  │ Brave API   │                                       │ Claude API   │
  └─────────────┘                                       └──────────────┘
                                                               │
                                                    summary (3 paragraphs)
                                                               │
                                                               ▼
                                                       ┌─────────────┐
                                                       │ ReportAgent │
                                                       │ reports/*.md│
                                                       └─────────────┘
```

Each agent is a self-contained class in its own file under `agents/`. All inter-agent communication uses plain Python data structures (lists and dicts), making each agent independently testable.

---

## Setup

### 1. Clone and enter the directory

```bash
git clone <repo-url>
cd multi-agent-pipeline
```

### 2. Create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API keys

```bash
cp .env.example .env
```

Edit `.env` and fill in your keys:

| Variable | Where to get it |
|---|---|
| `BRAVE_API_KEY` | [brave.com/search/api](https://brave.com/search/api/) — free tier available |
| `ANTHROPIC_API_KEY` | [console.anthropic.com](https://console.anthropic.com/) |

---

## Usage

```bash
python main.py "topic here"
```

### Options

```
positional arguments:
  topic               Research topic (wrap multi-word topics in quotes)

options:
  --num-results N     Number of search results to fetch (default: 5)
  --verbose           Enable debug-level logging
  -h, --help          Show this help message and exit
```

### Examples

```bash
# Basic usage
python main.py "quantum computing"

# Custom number of results
python main.py "climate change solutions" --num-results 8

# Debug mode
python main.py "large language models" --verbose
```

The report is saved to `reports/<topic-slug>.md`. For example:

```
reports/quantum-computing.md
reports/climate-change-solutions.md
reports/large-language-models.md
```

---

## Example Output

See [`reports/example-ai-trends.md`](reports/example-ai-trends.md) for a sample report on "AI trends 2024".

**Console output:**

```
============================================================
  Multi-Agent Research Pipeline
  Topic: AI trends 2024
============================================================

[1/3] Searching Brave for top results...
      Found 5 result(s):

      1. The State of AI in 2024: McKinsey Global Survey
         https://www.mckinsey.com/...
      2. Anthropic Claude 3.5 Sonnet: Setting a New Intelligence Benchmark
         https://www.anthropic.com/...
      ...

[2/3] Generating summary with Claude (streaming)...

--- Summary Preview ---
The artificial intelligence landscape in 2024 is defined by a rapid
shift from experimental models to production-grade deployments...
-----------------------

[3/3] Writing markdown report...

============================================================
  Report saved to: reports/ai-trends-2024.md
============================================================
```

---

## Error Handling

All three agents implement robust error handling:

| Scenario | Behaviour |
|---|---|
| Missing API key | Immediate `SystemExit` with a clear message |
| Brave 429 / 5xx | Exponential backoff with jitter, up to 4 retries |
| Brave 401 | Immediate failure — invalid key, no retry |
| Network timeout | Retry with backoff |
| Claude rate limit | SDK auto-retries (up to 4 attempts) |
| Claude 5xx errors | SDK auto-retries with backoff |
| File write failure | `ReportAgentError` with path details |

---

## Project Structure

```
multi-agent-pipeline/
├── agents/
│   ├── __init__.py          # Exports SearchAgent, SummaryAgent, ReportAgent
│   ├── search_agent.py      # Brave Search API integration
│   ├── summary_agent.py     # Claude API integration (streaming)
│   └── report_agent.py      # Markdown report writer
├── reports/
│   └── example-ai-trends.md # Sample output (hardcoded, no API call)
├── main.py                  # CLI entry point — wires agents together
├── requirements.txt
├── .env.example
└── README.md
```

---

## Dependencies

| Package | Purpose |
|---|---|
| `anthropic` | Official Claude API client with built-in retry logic |
| `requests` | HTTP client for Brave Search API |
| `python-dotenv` | Loads `.env` files into environment variables |

---

## Development Notes

- **Model:** `claude-opus-4-6` with adaptive thinking enabled for best reasoning quality.
- **Streaming:** SummaryAgent uses `client.messages.stream()` to avoid HTTP timeouts on long outputs.
- **Retry strategy:** The Anthropic SDK handles retries automatically. The SearchAgent implements its own exponential backoff + jitter for Brave API rate limits.
- **Slugification:** Report filenames are safe for all operating systems (lowercase, hyphens, max 80 chars).
