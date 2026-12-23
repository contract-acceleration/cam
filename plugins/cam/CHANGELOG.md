# Changelog - CAM

## 1.4.7 (2026-12-23)
- **Self-publish Guardrails (exec/counsel).** The Guardrail Architect now ends in the client's exec or counsel publishing their vetted Guardrails to the CAM Service themselves, via the new `publish_guardrails` tool (Cam-License connector) - no ADVOS Pro step. Role-gated (exec/counsel only; champions refused) and client-scoped fail-closed (a client can only publish its own `cam-<client>--guardrails-<type>` doc; shared method content and other clients are refused). The worker records the vetting/publish trail (vetted by, published by, version, date). Publish again any time to update; users pick it up on their next review, no reinstall. (Requires the cam-service worker at content-version 1.33.0.)
- **Guided videos.** The welcome page and the coach now surface short narrated videos (getting started, the full contract walkthrough, building your Guardrails). The licensees video is shown only to internal-tier licensees, never a standard client user. (Videos hosted on the CAM site; worker + website deploy.)

## 1.4.6 (2026-12-09)
- **No raw key hashes in author labels (#163).** Three spots could show a user's internal key hash instead of a name when the author had no display name: the directive card's "Note from…", the Decision Sheet's note label, and the redline "latest:" author label. All three now fall back to the role word (exec / counsel / champion) when there's no real name, matching how the activity list already behaved. No worker or content change.

## 1.4.5 (2026-12-09)
- **Brand bar: client moved to the right corner.** The CAM mark stays at the left; the active client's logo now sits at the far right with the contracting-entity name stacked right-aligned underneath it (previously the name sat beside the logo). Clearer two-corner co-branding. No worker or content change.

## 1.4.4 (2026-12-09)
- **Fixed the dashboard hanging on "Loading contract…" when you open a contract.** A helper that renders the decision-maker's name called itself with no stopping point, which overflowed the stack and froze the detail view mid-render before it could draw, for every contract and every role. It now reads the name off the record (and still never shows a raw key hash). Opening a contract is instant again. No worker or content change.

## 1.4.3 (2026-12-09)
- **"All clients" in the Client picker.** A multi-client key can now view the queue across every client it covers in one list (with a Client column); opening a contract switches the working client to that contract's own, so every per-contract action stays correct, and going back returns to the combined view.
- **Fixed the View-as label.** The role picker's admin option read "All my clients" (a client-picker phrase); it now reads "All roles."
- Paired with a worker fix that caches the client-set lookup, so multi-client dashboards are no longer laggy.

## 1.4.2 (2026-12-09)
- **Method-protection decline rule.** The coach and the reviewer now decline, in one line pointing to the ADVOS Pro License Agreement, requests to export or reproduce the raw Guardrails, the engine, or CAM's review/scoring method for use outside CAM, or to reverse-engineer it. Working with a contract's own content, the redline, and the Decision Sheet's substance (the client's) stays fully allowed. Pairs with a proprietary-rights statement the service now returns with served method content, and a rights notice plus provenance on co-branded deliverables (engine content).

## 1.4.1 (2026-12-09)
- **Co-branding wired into the dashboard.** The brand bar now co-brands with the active client's logo and contracting entity (from the branding service), beside the CAM mark, and switches with the client picker; it degrades to the plain CAM mark when no brand is set. A brand set mid-session now appears on the next refresh (the per-client cache no longer holds an empty result through KV's write lag). The dashboard requests the logo explicitly (`get_brand include_logo:true`).
- **`get_brand` is lighter by default.** It returns branding metadata (entity names, white-label, whether a logo is set) without the logo image unless `include_logo:true` is passed, so a stray call never pulls a large base64 blob; the dashboard and the document builder pass the flag.

## 1.4.0 (2026-12-08)
- **Consolidation: one neutral CAM plugin.** This plugin is renamed `cam-contract-acceleration` and is now the single CAM plugin for every client; the per-client plugins and the separate Practitioner build are retired in favor of it. Your Cam-License key determines which client(s) you cover (one for a company's own team, several for counsel, all for ADVOS staff); cross-client is refused server-side. The coach uses your client when the key covers one and asks which client only when it covers several.
- **Branding from the service.** The dashboard header and each co-branded deliverable now take the client's logo and contracting entity from the branding service (`get_brand`) per client, with a text fallback; nothing client-specific is baked into the plugin except the shared CAM mark. Needs CAM Service with the branding tools and a content publish.

## 1.3.2 (2026-11-13)
- **Security hardening (from NLP InfoSec review).** Stopped shipping compiled build byproducts (.pyc/__pycache__) and removed the SessionStart hook; replaced the stale key-in-URL connector example with the live keyless OAuth model; the dashboard now sanitizes server document HTML before rendering and pins file uploads to the CAM Service host; documented the runtime-served-content model as an accepted exception (with content-publish change records) in the Security & Data Handling Policy. New automated pre-release security gate (assert-plugin-clean.sh) blocks compiled/binary files, secrets, key-in-URL docs, shipped engine/guardrails, and junk. No worker or content change.



## 1.3.1 (2026-11-11)
- **Dashboard + coach polish.** A contract waiting with a group now shows a role (never an internal key hash); the practitioner greeting names the clients your key covers instead of "any client"; added on-demand how-to guides for handling a counterparty response, closing a deal out, and building Guardrails; "View as" label reworded; coach prose cleaned. No worker change (needs CAM Service 1.24.0+); needs content publish (content_version 2026-11-11-release-batch-2).


## 1.3.0 (2026-11-11)
- **Release experience + consistent suggested-edit layout (dashboard + coach).** Each contract opens with one clear next step; the brief shows the Guardrails set name and status (Live / In Development); every flagged item shows the same three-part layout (what their language does / our standard / CAM's suggested edit, expanded by default) in Decide-each-line, the Decision Sheet and What Changed. Actions read by person name or a clean role. The champion always sees the single valid next step on a counter-round. Submitting decisions confirms itself and cannot double-submit. The dashboard refreshes in place after an update (keeps your pin) with a short what's-new note. The strictest band is called Escalate-only everywhere. Requires CAM Service 1.24.0.


## 1.2.2 (2026-11-09)
- **Notes & activity history + send-package surfacing (dashboard-only).** The contract Reference box now shows a Notes list (every handoff note, including a legacy pre-1.22 counsel note) and an Activity log (the full audit trail), so a note is findable at any stage by any viewer, not only on the directive card of the person it is waiting on. The box auto-opens and the summary shows a note count when a note exists. When only the cover note and talking points are attached (not a combined message pack), they now appear as their own document buttons, and the ready-to-send copy is honest about whether the counterparty-ready redline is built yet. No worker change (needs CAM Service 1.22.0).


## 1.2.1 (2026-11-09)
- **Leaner action-card copy (dashboard-only).** Trimmed the redline-in-review explanatory copy from three gray paragraphs to one line now that the directive card leads: open the redline in Reference, then choose; change a call with Revise decisions; wording changes via CAM chat. The pending-regen and counsel-owed banners are unchanged, and the full send-prep guidance still appears at the ready-to-send stage. No worker change (needs CAM Service 1.22.0).


## 1.2.0 (2026-11-09)
- **Any-direction handoff notes + directive-first dashboard.** A note now travels with any routing action as a directional handoff (from-role to to-role): champion->exec on route up, exec<->counsel on decide/route, counsel->exec on release and sign-off. The recipient sees it on their directive card labeled "Note from <name> (<role>)"; the content-free email only says a note is waiting (never the text). Fixes the lost counsel note: a note is never nulled by a later submit, and is cleared only on a new counterparty round. The contract detail view now LEADS with a role/stage directive card (the one next step + the inbound note) and demotes the brief, documents and Decision Sheet to a collapsed Reference box, so you land on what to do. Requires CAM Service 1.22.0.


## 0.12.1 (2026-09-21)
- **0.12.x repackage from clean source (dedup CLIENTS).** The v0.12.0 `.plugin` was packaged on a Mac before ShareFile synced the round-7 sync fix, so its bundled dashboard shipped a duplicate `let CLIENTS` (SyntaxError, blanks the page). Source was correct; rebuilt the `.plugin` from the verified source (one `let CLIENTS` at line 119). No code change. Sync now matches the CLIENTS line by pattern, never line 116.


## 0.12.0 (2026-09-21)
- **pendingRegen route-on warning + regenerate prompt.** route_to_counsel / approve / send_to_counterparty now return a soft warning (`code:pendingRegen`, `force:true` overrides) when decisions were submitted in the dashboard but the redline hasn't been regenerated with them, so nobody routes on / sends a pre-decision redline. The dashboard shows a confirm dialog with a copy/paste "regenerate the redline" chat prompt, and the redline-in-review banner carries the same copy box. Worker 1.13.0 + dashboard.


## 0.11.1 (2026-09-09)
- Dashboard uses a solid light background (`body{background:var(--bg)}`) instead of transparent, so the hosted/published page stays readable in a dark viewer theme (color-scheme already pinned light). Dashboard-only; no worker/content change.


## 0.11.0 (2026-09-08)
- **submit_decisions no phantom version (item 1).** A dashboard submit (no rebuilt doc) no longer pushes a null-ref "regenerated" redline version; it sets `pendingRegen` and the redline-in-review card says plainly to have CAM regenerate + attach. `attach_refs`/`submit_redline_edit` clear the flag. Engine 3c step 5 documents both the chat-decide (submit_decisions with ids) and dashboard-decide (attach_refs) paths.
- **Counterparty counter = champion-triage-first (items 4,5).** `log_counterparty_response(countered)` from the dashboard opens round 2 owned by the CHAMPION (stage in-review), attaches their draft, sets NO placeholder line and `awaitingReReview:true` (no false "CAM re-reviewed", no silent auto-route to the exec). CAM's chat re-review calls `countered` again with real `lines` and the worker fills the round without re-advancing (re-review fill runs before the with-counterparty guard). Engine 3d updated.
- **Browser uploads dodge the size ceiling (item 3).** `/upload` returns CORS headers; the dashboard mints an upload URL and POSTs bytes directly for every upload (panel + own-redline), with an inline-base64 fallback. Fixes the 400 on a large redline.
- **No duplicate "CAM's redline (preview)" (item 2)** when it's the same file as the current redline.
- CAM Service **1.12.0**; content **2026-09-08-round6-counter-triage**. Thin loader; all substance server-side.


## 0.10.0 (2026-09-08)
- **attach_refs makes CAM's attached redline the CURRENT version** (pushes a fresh author=CAM/kind=cam version) even when the chain already holds a mis-tagged upload, so re-attaching corrects a polluted `currentRedline` pointer. Fixes the round-4 test case where the old single-file "Attach the redline" mis-used `submit_redline_edit` and landed the Decision Sheet as an exec "redline v2".
- **Dashboard: CAM-file attaches go through the "Attach CAM's documents" panel (attach_refs), not submit_redline_edit.** Removed the single-file "Attach the redline" (champion) that caused it; "Upload my own edited redline" (submit_redline_edit) is offered only at the user's own edit turn (exec at redline-in-review, counsel with it), so it can't be grabbed by mistake. Accepts the `.html` preview so the redline renders inline.
- **Inline Decision Sheet renders the per-line `detail`** (it was stored on every line but the on-screen render dropped it).
- CAM Service **1.11.0**. Content unchanged. Thin loader; all substance server-side.


## 0.9.0 (2026-09-08)
- **Browser-attach fallback for the sandbox egress wall.** CAM's own `cam_upload.sh` is blocked from reaching `cam-service.advospro.workers.dev` by the Cowork sandbox egress allowlist (confirmed 403-from-proxy in FFR testing). New worker tool `attach_refs` + a dashboard **"Attach CAM's documents"** panel let the browser (which can reach the store) put_document CAM's built files and thread their ids (redlineDocx / redline / decisionSheet / whatChangedDocx); a redline id with no version yet seeds the chain as CAM's redline so `route_up` passes. Permission: exec / ADVOS / assigned champion, open contracts only. Engine 3b.1 now tells CAM to hand off to this panel when its upload is blocked. Also durable path forward: allowlist the worker domain per-org where an admin can.
- CAM Service **1.10.0**; content **2026-09-08-round4-attach-fallback**. Adds `attach_refs` to the dashboard/coach tools. Thin loader; all substance server-side.


## 0.8.0 (2026-09-08)
- **KEYSTONE: CAM attaches its own files by upload URL.** `put_document(upload:true)` mints a signed, short-lived, item-scoped upload URL; new `POST /upload` route stores the posted bytes; `scripts/cam_upload.sh` curls the file up; engine 3b/3c/3d + steps 5-7 attach by URL. Fixes the root cause of every "CAM didn't attach it" (an LLM cannot hand-transcribe an 18-70KB .docx as base64).
- **Mutating routing tools return the full fresh record** (`_okRec`); the dashboard renders the detail from the write instead of a racy re-read (fixes reassign-champion lag, item 5).
- **Champion can attach the redline in-review** (`submit_redline_edit` accepts a champion turn; dashboard shows an "Attach the redline" control) (item 11).
- **Dashboard:** legacy download path now hands cleaned base64 to the save layer (item 2); `.doc` downloads as `.docx` (item 1b); CAM's HTML preview stays viewable when an upload is the latest version (item 1a); honest cloud-placeholder upload error (item 6); champion ready-to-send copy only claims the pack when it's attached (item 8); friendly "refresh the connector" message when a new tool isn't available yet (item 7).
- **Band label is "Escalate-only"** everywhere a person sees it; internal band value unchanged (item 9).
- CAM Service **1.9.0**; content **2026-09-08-round3-upload-url-escalate-only**. Thin loader; all substance server-side.


## 0.7.0 (2026-09-08)
- **Full-document Word redline.** The redline (and the regenerated redline after decisions) is now the WHOLE contract, tracked-changes, built by the bundled builder, which emits a matching full-document HTML preview from the same spec. What-Changed is downloadable as Word (refs.whatChangedDocx).
- **Exec pull + reopen.** New pull_up (exec pulls a contract to their own decision instead of routing up to themselves) and reopen_decisions (revise per-line decisions after seeing the regenerated redline). route_up now rejects if no redline ref is attached and seeds the redlines[] version chain so CAM's first redline is the current version from the start.
- **Counterparty round.** log_counterparty_response(countered) pushes the counterparty's returned draft as the current version (with its own HTML preview) and records the real per-item re-review, not a placeholder.
- **Send surfaces the pack.** Whoever sends (exec / counsel / champion) is pointed to the counterparty-ready redline + message pack at the send step.
- **Uploads.** Chunked base64 (no stack overflow on a large .docx) plus size-aware progress messaging in the dashboard.
- **Dead / lost never shows Overdue.** Retired the internal Route-Up Email (routing up is the dashboard action + an automatic content-free nudge).
- Adds pull_up + reopen_decisions to the connector tools the dashboard calls. CAM Service 1.8.0; content 2026-09-08-round2-fulldoc-redline. Thin loader; all substance server-side.


## 0.3.0 — 2026-08-05
- **New output: Counterparty Messaging Pack** (optional, on the champion's opt-in) — Cover Note (outbound email to the counterparty), Talking Points (champion-only call script), and Route-Up Email (internal, to exec/counsel). Mode/band-gated; unbranded outbound; never discloses the client's bands; CAM drafts, a human sends. The reviewer **proactively offers** it after the routing decision. Loader now fetches `cam--outreach-format` on opt-in; engine + format live server-side.
- **Wording:** the Decision Sheet is labeled just **"Decision Sheet"** (dropped the user-facing "v2"); escalation described as the **CAM-drafted route-up email** (no "route up" button). Syncs the plugin's text with the server-side copy.
- Thin loader; all substance server-side. No change to review logic, Guardrails, routing, or access.

## 0.2.0 — 2026-08-03
- **Renamed to CAM throughout.** The coach and reviewer now refer to the assistant as **CAM** (all caps) and use non-gendered language (no more "Cam" / "she"). The connector name stays **Cam-License**. Text and branding only — no change to review logic, Guardrails, routing, or access.

## 0.1.0 — 2026-07-23
- First Practitioner build (multi-client). One install/connector serves every client the key is entitled to.
- **cam-coach** always asks which client first (no default); **cam-contract-review** + **cam-guardrail-architect** target `cam-<slug>--…` dynamically from the chosen client; **cam-feedback** unchanged.
- Backed by the worker's multi-client entitlement (`practitioner:<hash>` → client set; `advos` = all). Cross-client refused (`authorizeDoc`, `test/scoping.test.mjs`).
