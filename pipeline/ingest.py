"""Two-pass Gemini ingestion CLI for the Institutional Rhetoric & Epistemic Observatory."""

from __future__ import annotations

import argparse
from datetime import date as DateType
import os
from pathlib import Path
import re
import sys
import unicodedata
from typing import Any, Optional

from google import genai
from google.genai import types
import trafilatura
import yaml

from prompts import (
    PASS1_MODEL,
    PASS1_SYSTEM_INSTRUCTION,
    PASS2_MODEL,
    PASS2_SYSTEM_INSTRUCTION,
)
from schemas import EntryAnalysis, TriageResult

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT_DIR = REPO_ROOT / "src" / "content" / "entries"
MAX_INPUT_CHARS = 60_000


def slugify(text: str, max_length: int = 72) -> str:
    """Convert text to a lowercase ASCII kebab-case slug."""
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    if len(slug) > max_length:
        slug = slug[:max_length].rstrip("-")
    return slug or "entry"


def extract_text_from_url(url: str) -> str:
    """Fetch a URL and extract clean article/transcript text using trafilatura."""
    downloaded = trafilatura.fetch_url(url)
    if not downloaded:
        raise RuntimeError(f"Failed to download content from URL: {url}")

    extracted = trafilatura.extract(
        downloaded,
        include_comments=False,
        include_tables=True,
        with_metadata=True,
    )
    if not extracted or not extracted.strip():
        raise RuntimeError(f"Could not extract readable text from URL: {url}")
    return extracted.strip()


def extract_text_from_file(file_path: Path) -> str:
    """Read a local text, Markdown, or HTML file and return clean text."""
    if not file_path.is_file():
        raise FileNotFoundError(f"Input file not found: {file_path}")

    raw = file_path.read_text(encoding="utf-8")
    if file_path.suffix.lower() in {".html", ".htm"}:
        extracted = trafilatura.extract(
            raw,
            include_comments=False,
            include_tables=True,
            with_metadata=True,
        )
        if extracted and extracted.strip():
            return extracted.strip()

    stripped = raw.strip()
    if not stripped:
        raise RuntimeError(f"Input file is empty: {file_path}")
    return stripped


def run_pass1_triage(
    client: genai.Client,
    source_text: str,
    source_label: str,
) -> TriageResult:
    """Run fast Pass 1 signal triage using gemini-2.5-flash and Structured Outputs."""
    truncated = source_text[:MAX_INPUT_CHARS]
    prompt = (
        f"Source: {source_label}\n\n"
        f"--- BEGIN SOURCE TEXT ---\n{truncated}\n--- END SOURCE TEXT ---"
    )
    response = client.models.generate_content(
        model=PASS1_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=PASS1_SYSTEM_INSTRUCTION,
            response_mime_type="application/json",
            response_schema=TriageResult,
            temperature=0.1,
        ),
    )
    if not response.text:
        raise RuntimeError("Pass 1 triage returned an empty response.")
    return TriageResult.model_validate_json(response.text)


def run_pass2_analysis(
    client: genai.Client,
    source_text: str,
    source_label: str,
    triage: TriageResult,
    source_url: Optional[str] = None,
) -> EntryAnalysis:
    """Run deep Pass 2 analysis with Google Search grounding and Structured Outputs."""
    truncated = source_text[:MAX_INPUT_CHARS]
    url_hint = f"Canonical URL: {source_url}\n" if source_url else ""
    prompt = (
        f"Source: {source_label}\n"
        f"{url_hint}"
        f"Pass 1 Triage Signal:\n"
        f"- pattern_type: {triage.pattern_type}\n"
        f"- confidence_score: {triage.confidence_score}\n"
        f"- extracted_quote: {triage.extracted_quote}\n"
        f"- rationale: {triage.rationale}\n\n"
        f"--- BEGIN SOURCE TEXT ---\n{truncated}\n--- END SOURCE TEXT ---"
    )
    response = client.models.generate_content(
        model=PASS2_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=PASS2_SYSTEM_INSTRUCTION,
            tools=[types.Tool(google_search=types.GoogleSearch())],
            response_mime_type="application/json",
            response_schema=EntryAnalysis,
            temperature=0.2,
        ),
    )
    if not response.text:
        raise RuntimeError("Pass 2 deep analysis returned an empty response.")
    analysis = EntryAnalysis.model_validate_json(response.text)
    if source_url and not analysis.source_url:
        analysis.source_url = source_url
    return analysis


def build_frontmatter(analysis: EntryAnalysis) -> dict[str, Any]:
    """Build an ordered YAML frontmatter dict matching Astro's entry schema."""
    frontmatter: dict[str, Any] = {
        "title": analysis.title,
        "speaker": analysis.speaker,
        "speaker_role": analysis.speaker_role,
        "date": DateType.fromisoformat(analysis.date),
    }
    if analysis.source_url:
        frontmatter["source_url"] = analysis.source_url
    frontmatter["source_context"] = analysis.source_context
    frontmatter["pattern_type"] = analysis.pattern_type
    frontmatter["sub_pattern"] = analysis.sub_pattern
    frontmatter["confidence_score"] = analysis.confidence_score
    frontmatter["tags"] = analysis.tags

    if analysis.epistemic_trespassing is not None:
        frontmatter["epistemic_trespassing"] = (
            analysis.epistemic_trespassing.model_dump()
        )
    if analysis.leader_speak is not None:
        frontmatter["leader_speak"] = analysis.leader_speak.model_dump()

    return frontmatter


def render_markdown(analysis: EntryAnalysis) -> str:
    """Serialize an EntryAnalysis into YAML frontmatter + Markdown commentary."""
    frontmatter = build_frontmatter(analysis)
    yaml_text = yaml.safe_dump(
        frontmatter,
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
        width=100,
    )
    commentary = analysis.editorial_commentary.strip()
    return f"---\n{yaml_text}---\n\n{commentary}\n"


def build_output_path(analysis: EntryAnalysis, output_dir: Path) -> Path:
    """Compute `<YYYY-MM-DD>-<slug>.md` target path inside output_dir."""
    entry_slug = slugify(analysis.title)
    return output_dir / f"{analysis.date}-{entry_slug}.md"


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    """Parse CLI arguments for the ingestion script."""
    parser = argparse.ArgumentParser(
        prog="ingest.py",
        description=(
            "Ingest a URL or local document through the two-pass Gemini "
            "rhetoric analysis pipeline and emit an Astro Markdown entry."
        ),
    )
    source_group = parser.add_mutually_exclusive_group(required=True)
    source_group.add_argument(
        "--url",
        help="HTTP(S) URL of an article, speech transcript, or testimony.",
    )
    source_group.add_argument(
        "--file",
        type=Path,
        help="Path to a local text, Markdown, or HTML file.",
    )
    parser.add_argument(
        "--min-confidence",
        type=int,
        default=7,
        help="Minimum Pass 1 confidence score (1-10) required to run Pass 2 (default: 7).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print generated Markdown to stdout instead of writing to disk.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help=f"Directory for generated Markdown entries (default: {DEFAULT_OUTPUT_DIR}).",
    )
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    """CLI entry point."""
    args = parse_args(argv)

    if not 1 <= args.min_confidence <= 10:
        print(
            "Error: --min-confidence must be between 1 and 10.",
            file=sys.stderr,
        )
        return 2

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print(
            "Error: GEMINI_API_KEY environment variable is not set.",
            file=sys.stderr,
        )
        return 1

    if args.url:
        source_label = args.url
        source_text = extract_text_from_url(args.url)
    else:
        source_label = str(args.file)
        source_text = extract_text_from_file(args.file)

    client = genai.Client(api_key=api_key)

    print(f"[Pass 1] Triaging with {PASS1_MODEL}...")
    triage = run_pass1_triage(client, source_text, source_label)
    print(
        f"[Pass 1] has_signal={triage.has_signal} "
        f"pattern={triage.pattern_type} "
        f"confidence={triage.confidence_score}/10"
    )
    print(f"[Pass 1] Rationale: {triage.rationale}")

    if (
        not triage.has_signal
        or triage.pattern_type == "none"
        or triage.confidence_score < args.min_confidence
    ):
        print(
            f"[Exit] Below threshold (min_confidence={args.min_confidence}) "
            "or no editorial signal. Skipping Pass 2."
        )
        return 0

    print(f"[Pass 2] Running grounded deconstruction with {PASS2_MODEL}...")
    analysis = run_pass2_analysis(
        client=client,
        source_text=source_text,
        source_label=source_label,
        triage=triage,
        source_url=args.url,
    )
    markdown_content = render_markdown(analysis)
    output_path = build_output_path(analysis, args.output_dir)

    if args.dry_run:
        print(f"[Dry Run] Would write: {output_path}\n")
        print(markdown_content)
        return 0

    args.output_dir.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown_content, encoding="utf-8")
    print(f"[Done] Wrote entry to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
