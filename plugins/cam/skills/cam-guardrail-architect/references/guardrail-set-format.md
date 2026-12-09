# Stage 2 - per-contract-type guardrail set (format)

One guardrail set per contract type (NDA, PSA/MSA, …). Mirrors the reviewer's register so CAM can score against it.

## Header
Contract type · client's side of the table · mode (**In Development** / **Live**) · version · governing-law/forum standard for this type · risk-tier triggers (what makes a deal High) drawn from the Foundation.

## The register (the core)
A row per material term:

`# | Term | Standard (in-bounds) | Fallback (flag, negotiable band) | Escalate-only (never without escalation) | Escalation | Notes/cite`

- **Standard** = the client's preferred, in-bounds position (CAM passes it).
- **Fallback** = an acceptable negotiated band (CAM flags; in Live the champion may negotiate within it).
- **Escalate-only** = off-limits without a human decision (always routes to counsel + decision-maker).
- **Escalation** = who a flag/escalate-only goes to.

Cover the terms that matter for the type (e.g., for NDAs: mutual vs one-way, definition of Confidential Info, permitted purpose, exclusions, compelled-disclosure carve-out, term, return/destruction, residuals, non-solicit/non-compete, injunctive relief, assignment, **governing law/forum**, no-third-party-model-training, publicity). Pull the real bands from the Foundation + prior executed contracts.

## Maturity
Each type starts **In Development** (everything off-standard routes up; seeds the bands). It moves to **Live** only on the client executives' instruction to ADVOS Pro - never automatically.

## Provenance
Note where each band came from (a prior signed deal, a client decision, a counsel instruction). This is the audit trail behind the vetting record.
