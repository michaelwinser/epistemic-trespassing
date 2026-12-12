"""Pydantic schemas for the two-pass Gemini ingestion pipeline."""

from __future__ import annotations

from datetime import date as DateType
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator


PatternTypeWithNone = Literal[
    "epistemic_trespassing",
    "leader_speak",
    "hybrid",
    "none",
]

PatternType = Literal[
    "epistemic_trespassing",
    "leader_speak",
    "hybrid",
]


class TriageResult(BaseModel):
    """Pass 1 triage output produced by gemini-2.5-flash."""

    has_signal: bool = Field(
        description=(
            "True if the source contains a substantive example of epistemic "
            "trespassing, leader-speak (perlocutionary rhetoric), or both."
        )
    )
    pattern_type: PatternTypeWithNone = Field(
        description=(
            "Primary rhetorical pattern detected, or 'none' if no signal."
        )
    )
    confidence_score: int = Field(
        ge=1,
        le=10,
        description=(
            "Editorial confidence score from 1 (noise/routine PR) to 10 "
            "(textbook, high-leverage institutional rhetoric)."
        ),
    )
    extracted_quote: str = Field(
        description="Verbatim quote(s) or statement anchoring the signal."
    )
    rationale: str = Field(
        description=(
            "Brief explanation of why the quote does or does not qualify under "
            "the Epistemic Trespassing / Leader-Speak taxonomy."
        )
    )


class SpeakerDomain(BaseModel):
    """Verified competence and institutional incentives of the speaker."""

    verified_competence: str = Field(
        description="The speaker's established domain of credentials and mastery."
    )
    institutional_incentive: str = Field(
        description=(
            "Material, commercial, political, or reputational incentives "
            "shaping the speaker's framing."
        )
    )


class TargetDomainReality(BaseModel):
    """Established consensus or standards inside the trespassed field."""

    domain: str = Field(
        description="Name of the target academic, technical, or policy domain."
    )
    empirical_consensus: str = Field(
        description=(
            "What empirical evidence, consensus, or methodological standards "
            "in the target domain actually establish."
        )
    )


class EpistemicTrespassingBreakdown(BaseModel):
    """Structured analysis for Epistemic Trespassing entries."""

    claim: str = Field(
        description="The literal assertion made by the speaker."
    )
    speaker_domain: SpeakerDomain
    target_domain_reality: TargetDomainReality


class LeverEffect(BaseModel):
    """Target audience and desired real-world shift of a speech act."""

    target: str = Field(
        description="Specific institutional target (regulators, markets, Congress, etc.)."
    )
    desired_shift: str = Field(
        description=(
            "The concrete norm, policy, market, or regulatory outcome the "
            "speaker is attempting to engineer."
        )
    )


class LeaderSpeakBreakdown(BaseModel):
    """Structured analysis for Leader-Speak (perlocutionary rhetoric) entries."""

    text: str = Field(
        description=(
            "The Locutionary Act: exact verbatim quote(s) and immediate context."
        )
    )
    subtext: str = Field(
        description=(
            "The Illocutionary Intent: what the speaker is signaling beneath "
            "the literal wording."
        )
    )
    lever: LeverEffect = Field(
        description="The Perlocutionary Effect: target and desired real-world shift."
    )


class EntryAnalysis(BaseModel):
    """Pass 2 deep analysis output mapped to Astro content frontmatter + body."""

    title: str = Field(
        description="Sharp, analytical editorial headline for the entry."
    )
    speaker: str = Field(
        description="Full name of the public figure (e.g., 'Brad Smith')."
    )
    speaker_role: str = Field(
        description="Institutional title and affiliation (e.g., 'Vice Chair & President, Microsoft')."
    )
    date: str = Field(
        description="Date of the statement in ISO YYYY-MM-DD format."
    )
    source_context: str = Field(
        description=(
            "Concise description of the venue, interview, hearing, or document "
            "where the statement appeared."
        )
    )
    source_url: Optional[str] = Field(
        default=None,
        description="Canonical URL of the primary source, if available.",
    )
    pattern_type: PatternType = Field(
        description="Taxonomy classification: epistemic_trespassing, leader_speak, or hybrid."
    )
    sub_pattern: str = Field(
        description=(
            "Specific rhetorical sub-pattern (e.g., 'Credential Halo', "
            "'First-Principles Hubris', 'Perlocutionary Moat-Building')."
        )
    )
    confidence_score: int = Field(
        ge=1,
        le=10,
        description="Editorial confidence score (1-10).",
    )
    tags: list[str] = Field(
        default_factory=list,
        description="3-6 concise lowercase kebab-case topic tags.",
    )
    epistemic_trespassing: Optional[EpistemicTrespassingBreakdown] = Field(
        default=None,
        description=(
            "Required when pattern_type is 'epistemic_trespassing' or 'hybrid'."
        ),
    )
    leader_speak: Optional[LeaderSpeakBreakdown] = Field(
        default=None,
        description=(
            "Required when pattern_type is 'leader_speak' or 'hybrid'."
        ),
    )
    editorial_commentary: str = Field(
        description=(
            "Concise Markdown editorial commentary synthesizing the broader "
            "pragmatic and institutional implications."
        )
    )

    @field_validator("date")
    @classmethod
    def validate_iso_date(cls, value: str) -> str:
        """Ensure date parses cleanly as ISO YYYY-MM-DD."""
        DateType.fromisoformat(value)
        return value

    @field_validator("tags")
    @classmethod
    def normalize_tags(cls, tags: list[str]) -> list[str]:
        """Normalize tags to clean lowercase kebab-case strings."""
        cleaned: list[str] = []
        for tag in tags:
            normalized = tag.strip().lower().replace(" ", "-")
            if normalized and normalized not in cleaned:
                cleaned.append(normalized)
        return cleaned

    @model_validator(mode="after")
    def validate_pattern_breakdowns(self) -> EntryAnalysis:
        """Enforce required structured breakdowns per pattern_type."""
        if self.pattern_type in ("epistemic_trespassing", "hybrid"):
            if self.epistemic_trespassing is None:
                raise ValueError(
                    "epistemic_trespassing breakdown is required for "
                    f"pattern_type='{self.pattern_type}'"
                )
        if self.pattern_type in ("leader_speak", "hybrid"):
            if self.leader_speak is None:
                raise ValueError(
                    "leader_speak breakdown is required for "
                    f"pattern_type='{self.pattern_type}'"
                )
        return self
