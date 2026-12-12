"""Unit tests for pipeline schemas, slugging, and Markdown serialization."""

from pathlib import Path
import sys

import pytest
import yaml

PIPELINE_DIR = Path(__file__).resolve().parent.parent
if str(PIPELINE_DIR) not in sys.path:
    sys.path.insert(0, str(PIPELINE_DIR))

from ingest import build_output_path, render_markdown, slugify  # noqa: E402
from schemas import (  # noqa: E402
    EntryAnalysis,
    EpistemicTrespassingBreakdown,
    LeaderSpeakBreakdown,
    LeverEffect,
    SpeakerDomain,
    TargetDomainReality,
    TriageResult,
)


def test_triage_result_bounds() -> None:
    result = TriageResult(
        has_signal=True,
        pattern_type="leader_speak",
        confidence_score=9,
        extracted_quote="We don't need any new laws.",
        rationale="Clear perlocutionary framing.",
    )
    assert result.confidence_score == 9


def test_entry_analysis_requires_matching_breakdown() -> None:
    with pytest.raises(ValueError, match="epistemic_trespassing breakdown is required"):
        EntryAnalysis(
            title="Missing Breakdown",
            speaker="Test Speaker",
            speaker_role="CEO, Example",
            date="2026-12-08",
            source_context="Keynote",
            pattern_type="epistemic_trespassing",
            sub_pattern="Credential Halo",
            confidence_score=8,
            tags=["ai"],
            editorial_commentary="Commentary.",
        )


def test_hybrid_entry_renders_valid_frontmatter(tmp_path: Path) -> None:
    entry = EntryAnalysis(
        title='The "Double Lever" Pronouncement',
        speaker="Jane Doe",
        speaker_role="CEO, Acme",
        date="2026-12-10",
        source_url="https://example.com/speech",
        source_context="Policy Summit",
        pattern_type="hybrid",
        sub_pattern="Credential Halo / Moat-Building",
        confidence_score=9,
        tags=["AI Policy", "cryptography"],
        epistemic_trespassing=EpistemicTrespassingBreakdown(
            claim="Current encryption is obsolete next quarter.",
            speaker_domain=SpeakerDomain(
                verified_competence="Enterprise SaaS",
                institutional_incentive="Selling proprietary security suites",
            ),
            target_domain_reality=TargetDomainReality(
                domain="Cryptanalysis",
                empirical_consensus="AES-256 remains unbroken.",
            ),
        ),
        leader_speak=LeaderSpeakBreakdown(
            text='"Regulators must mandate certified enterprise transitions immediately."',
            subtext="Raise compliance barriers against smaller vendors.",
            lever=LeverEffect(
                target="Federal procurement agencies",
                desired_shift="Mandate enterprise vendor certification.",
            ),
        ),
        editorial_commentary="Combines cross-domain alarm with procurement steering.",
    )

    md = render_markdown(entry)
    assert md.startswith("---\n")
    parts = md.split("---\n", 2)
    parsed = yaml.safe_load(parts[1])
    assert parsed["pattern_type"] == "hybrid"
    assert parsed["tags"] == ["ai-policy", "cryptography"]
    assert "epistemic_trespassing" in parsed
    assert "leader_speak" in parsed
    assert "Combines cross-domain alarm" in parts[2]

    out_path = build_output_path(entry, tmp_path)
    assert out_path.name == "2026-12-10-the-double-lever-pronouncement.md"
    assert slugify("Brad Smith") == "brad-smith"
