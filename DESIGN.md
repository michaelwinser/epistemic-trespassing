# Project Design: Institutional Rhetoric & Epistemic Observatory

## 1. Mission & Editorial Thesis
This publication records and deconstructs public pronouncements made by institutional leaders (CEOs, heads of state, central bankers, and prominent technologists). Rather than traditional fact-checking, the site focuses on **pragmatics**—how public figures deploy authority and strategic language to shift norms, move markets, or alter regulatory environments.

## 2. Core Taxonomy

### A. Epistemic Trespassing
Coined by philosopher Nathan Ballantyne, epistemic trespassing occurs when experts or high-status figures in one domain cross into another domain where they lack competence and pass judgment without acquiring the necessary expertise.

*   **Analytical Structure:**
    *   **The Claim:** The literal assertion made by the speaker.
    *   **The Speaker's Domain:** Their verified credentials, sphere of competence, and institutional incentives.
    *   **The Target Domain Reality:** Established consensus, empirical evidence, or methodological standards within the trespassed field.
*   **Sub-Patterns:**
    *   *Credential Halo:* Assuming success in finance, software, or politics confers mastery over unrelated fields (e.g., epidemiology, macroeconomics, geopolitics, cryptography).
    *   *First-Principles Hubris:* Dismissing decades of domain-specific nuance or regulatory safeguards as mere "friction" or "an engineering problem."

### B. Leader-Speak (Perlocutionary Rhetoric)
Grounded in J.L. Austin’s Speech Act Theory, this pattern tracks the gap between what a leader says, what they signal, and the real-world outcome they are engineering by speaking.

*   **Analytical Structure:**
    *   **The Text (Locutionary Act):** The exact verbatim quote and immediate context.
    *   **The Subtext (Illocutionary Intent):** What they actually mean—the strategic ambiguity, dog whistle, or internal signal to stakeholders.
    *   **The Lever (Perlocutionary Effect):** What they are attempting to *change* in the world by uttering the statement (e.g., jawboning markets, moving the Overton window, inducing regulatory paralysis, or signaling faction loyalty).

---

## 3. Pretotyping & Validation Strategy
Before writing automation code or building custom ingestion pipelines, the editorial model will be validated manually ("Wizard of Oz" pretotyping):
1.  **Manual Signal Run:** Run targeted queries on recent news cycles and manually prompt an LLM to generate entries using the Markdown schemas above.
2.  **Editorial Friction Test:** Edit and publish 10–15 entries by hand to test whether the taxonomy holds up against real-world ambiguity and whether the resulting posts feel sharp, fair, and distinct from standard commentary.
3.  **Prompt Calibration:** Refine the classification rubrics based on false positives encountered during manual runs before automating Stage 1 & 2.

---

## 4. Target System Architecture (Post-Validation)

```
[RSS / Transcripts / Manual Bookmarklet]
                 │
                 ▼
   ┌───────────────────────────┐
   │  Pass 1: Triage Worker    │  (gemini-2.5-flash)
   │  Filter & Score (1-10)    │  Discards score < 7
   └─────────────┬─────────────┘
                 │ (Score >= 7)
                 ▼
   ┌───────────────────────────┐
   │  Pass 2: Deconstruction   │  (gemini-2.5-pro + Google Search Grounding)
   │  Structured JSON -> MDX   │  Verifies credentials & market context
   └─────────────┬─────────────┘
                 │
                 ▼
   ┌───────────────────────────┐
   │  Git Staging (drafts/)    │  Opens Pull Request with generated MDX
   └─────────────┬─────────────┘
                 │ (Human Review & Merge)
                 ▼
   ┌───────────────────────────┐
   │  Static Site Build        │  Astro + Pagefind (Deployed to Edge)
   └───────────────────────────┘
```

### Component Breakdown
*   **Stage 1 — Ingestion:** High-signal feeds (earnings call transcripts, congressional hearings, central bank speeches, tech keynotes) plus a lightweight bookmarklet for manual URL submission.
*   **Stage 2 — Two-Pass Analysis:**
    *   *Pass 1 (`gemini-2.5-flash`):* Cheap, high-throughput triage returning strict JSON (`has_signal`, `category`, `confidence_score`, `extracted_quote`).
    *   *Pass 2 (`gemini-2.5-pro` + Grounding):* Deep analysis using Search Grounding to verify the speaker's background and historical context, outputting frontmatter and structured prose.
*   **Stage 3 — Human-in-the-Loop Editorial Gate:** Automated workers never push to `main`. Every candidate arrives as a Git Pull Request in `drafts/`. Merging triggers deployment.
*   **Stage 4 — Static Frontend:** Built with **Astro** and indexed via **Pagefind**. First-class taxonomy routes (`/speakers/[slug]`, `/patterns/[type]`, `/levers/[mechanism]`) allow longitudinal tracking of specific figures and rhetorical tactics.