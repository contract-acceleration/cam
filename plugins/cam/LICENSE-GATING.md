# License gating (v0.4.x - server-authoritative)

CAM's gate lives on the **CAM Service**, not in the plugin. The reviewer is a thin **loader**: it fetches
the guardrails, engine, and formats via the **Cam-License** connector's `get_content`, and *fetching is the
license check*. There is no local off-switch to toggle - the switch is the service's
`content/guardrails-status.json → gate.enabled`.

**Status for the the client pilot: ON (as of 2026-07-22).** `get_content` serves only a **recognized, active**
Cam-License:
- unknown / missing key → `ok:false` ("not connected") - always.
- gate ON + expired/invalid → `ok:false` ("license inactive") - **fail-closed**.
- gate ON + Stripe/worker outage → `ok:true` - **fail-open** (never strand a paying client).

Every gated skill stops on `ok:false` and never reviews from memory.

## To change it (ADVOS Pro only - no plugin reinstall)
Flip `gate.enabled` in the service's `guardrails-status.json`, bump `content_version`, re-publish content.
Takes effect on every client's next call. Moving a guardrails In Development → Live is the same kind of
server-side change, and only on the client's executives' instruction.

## What this means for the pilot
Because the gate is ON, the client must connect an **active** Cam-License. That key must resolve to an
active/trialing Stripe subscription on the CAM account (a comp/trial is fine), or be added to the worker's
recognized-key allowlist. Without an active key, `get_content` fails closed and CAM won't review.
