# Gemini Ingestion Pipeline

Two-pass analytical ingestion pipeline for the **Institutional Rhetoric & Epistemic Observatory**.

- **Pass 1 (`gemini-2.5-flash`):** Fast, structured triage scoring candidate statements (`1–10`) against the *Epistemic Trespassing* and *Leader-Speak* taxonomy. Discards items below `--min-confidence` (default `7`).
- **Pass 2 (`gemini-2.5-pro` + Google Search Grounding):** Verifies speaker credentials, institutional incentives, date/venue context, and target-domain consensus, then emits a validated Markdown file with YAML frontmatter under `src/content/entries/`.

## Setup

Install dependencies using [`uv`](https://docs.astral.sh/uv/):

```bash
cd pipeline
uv sync
```

Export your Gemini API key:

```bash
export GEMINI_API_KEY="your-api-key"
```

## Usage

Ingest an article, speech transcript, or testimony URL:

```bash
cd pipeline
uv run python ingest.py --url "https://example.com/speech-transcript"
```

Ingest a local file with a custom confidence threshold or dry-run preview:

```bash
cd pipeline
uv run python ingest.py --file ../pretotype_samples.md --min-confidence 8 --dry-run
```

### CLI Options

| Flag | Description | Default |
| :--- | :--- | :--- |
| `--url <URL>` | HTTP(S) URL to fetch and extract with `trafilatura` (mutually exclusive with `--file`) | — |
| `--file <PATH>` | Local `.txt`, `.md`, or `.html` file to analyze (mutually exclusive with `--url`) | — |
| `--min-confidence <INT>` | Minimum Pass 1 confidence score (`1–10`) required to invoke Pass 2 | `7` |
| `--dry-run` | Print generated Markdown to stdout instead of writing to `src/content/entries/` | `false` |
| `--output-dir <PATH>` | Custom directory for generated Markdown entries | `../src/content/entries` |

## Testing

```bash
cd pipeline
uv run pytest
```
