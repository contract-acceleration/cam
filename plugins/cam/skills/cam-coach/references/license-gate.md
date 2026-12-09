# License Gate - how CAM's gating works (v0.4.x, server-authoritative)

**The gate lives server-side, not here.** In this build the reviewer is a thin **loader**: it fetches the
guardrails, engine, and formats from ADVOS Pro via the **Cam-License** connector's `get_content`, and *fetching is
the license check*. There is no local master switch to toggle - the switch is the service's
`content/guardrails-status.json → gate.enabled`.

**Current state (2026-07-22): gate is ON.** `get_content` serves only a **recognized, active** Cam-License:
- unknown / missing key → `ok:false` ("not connected") - always, even apart from entitlement.
- gate ON + expired/invalid subscription → `ok:false` ("license inactive") - **fail-closed**.
- gate ON + Stripe/worker outage or unknown → `ok:true` - **fail-open** (never strand a paying client).

## What the skills do
Every gated skill (cam-contract-review) calls `get_content` first and **stops on `ok:false`** - it does not
review, and never reconstructs the guardrails or method from memory. It warmly relays the returned message and
offers to help the champion connect their Cam-License.

## Changing the gate (ADVOS Pro only - no plugin reinstall)
Flip `gate.enabled` in the service's `guardrails-status.json`, bump `content_version`, re-publish content. Every
client picks it up on the next call. Turning a guardrails In Development → Live is the same kind of server-side
change, and only on the client's executives' instruction.

## At paywall go-live (note only)
When the gate is on for real, connection is gated on acceptance of the **CAM Terms of Use & License
Agreement** (HTML link provided by ADVOS Pro). The gate already enforces the license server-side; the Terms link
is surfaced to the champion at connect time. No action needed here - it's a service-side wiring step.
