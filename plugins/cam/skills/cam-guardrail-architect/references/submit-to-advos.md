# Publishing the Guardrails (self-publish)

When the exec and counsel have **vetted** the draft, they publish it to the CAM Service themselves with the **`publish_guardrails`** tool (Cam-License connector). There is no ADVOS Pro step.

**Who may publish:** the client's **exec or counsel** only. Champions cannot publish. You can only ever publish **your own client's** Guardrails.

**What to pass to `publish_guardrails`:**
- `client` - the client slug (omit if the key is single-client).
- `doc_id` - the Guardrails document id, named `cam-<client>--guardrails-<type>`, e.g. `cam-nlp--guardrails-nda`, `cam-nlp--guardrails-msa`. One doc per contract type. (It must start with `cam-<client>--`; shared method content and other clients are refused.)
- `content` - the full vetted Guardrails document (the markdown you assembled in `references/guardrail-set-format.md`).
- `contract_type` - e.g. NDA, MSA, PSA.
- `version` - the version stamped at vetting, e.g. `1.0`.
- `vetted_by` - who vetted it, e.g. `Dana Okafor, General Counsel`.

**What it does:** writes the Guardrails live and records the vetting/publish trail (who vetted, who published, version, date). Every user on that client picks it up on their **next review** - no plugin reinstall. To change the Guardrails later, publish again (same `doc_id`); the new version replaces the old and the trail updates.

**Carry the lane decision.** The chosen lane per contract type (In Development vs Live) and who made the call are part of the vetted document and the vetting record; keep them in `content` and in `vetted_by`/notes so the published Guardrails reflect it.
