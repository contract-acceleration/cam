# What's new in CAM

## v1.4.7 (2026-12-23)
- **Self-publish Guardrails.** Your exec or counsel now publishes your vetted Guardrails to the CAM Service themselves, straight from the Guardrail Architect - no ADVOS Pro step. Publish again any time to update them; everyone picks up the new version on their next review.
- **Guided videos.** Short narrated walkthroughs (getting started, the full contract flow, building your Guardrails) are on your welcome page, and CAM points you to them when they help.

## v1.4.6 (2026-12-09)
- **Cleaner author labels.** Where a note or redline had no name attached, the dashboard now shows the role (exec, counsel, champion) instead of an internal ID.

## v1.4.5 (2026-12-09)
- **Cleaner co-branding.** CAM sits at the top-left; your client's logo now sits at the top-right with the client name underneath it.

## v1.4.4 (2026-12-09)
- **Fixed: opening a contract hung on "Loading contract…".** The contract detail view now opens instantly again, for every contract and every role.

## v1.4.3 (2026-12-09)
- **See all your clients at once.** If your key covers more than one client, the Client picker now has an "All clients" option that shows every client's queue together. Open any contract and CAM focuses that client automatically.
- **Faster, and a clearer "View as" label** ("All roles").

## v1.4.2 (2026-12-09)
- **Method stays inside CAM.** CAM now declines requests to export or rebuild its review method or a client's Guardrails for use outside CAM, and marks its own documents as proprietary (used under license). Working with your contracts, redlines, and decisions is unchanged.

## v1.4.1 (2026-12-09)
- **Your client's logo on the dashboard.** The top of the dashboard now shows the active client's logo and name next to the CAM mark, and switches when you change clients. If a brand was just set, it shows on the next refresh.

## v1.4.0 (2026-12-08)
- **One CAM plugin for everyone.** CAM is now a single plugin: your Cam-License key determines which client(s) you cover, so there is no separate per-client version to install. A company's own team sees just their client; counsel serving several sees their set. If your key covers one client, CAM just uses it; if several, CAM asks which client a contract is for.
- **Co-branding comes from the service.** Each deliverable and the dashboard header now carry the specific client's logo and contracting entity, served per client, so nothing client-specific is baked into the plugin except the shared CAM mark.

## v1.3.2 (2026-11-13)
- **Security hardening.** Document previews are now sanitized before they display, file uploads only go to the CAM Service address, build byproducts no longer ship, and the sign-in documentation matches the live keyless, no-key-in-URL login. No change to how you use CAM.

## v1.3.1 (2026-11-11)
- **Clearer names for who holds a contract.** A contract waiting with a group now reads as a role (for example "the exec" or "Counsel").
- **Plainer greeting about your access.** CAM names the clients your key covers instead of a vague "any client."
- **More how-to guides on demand.** Ask CAM how to handle a counterparty's response, how to close a deal out, or how to build your Guardrails, and it walks you through it.

## v1.3.0 (2026-11-11)
- **Every screen leads with one clear next step.** Each contract now opens with the single thing to do next, and the documents, Decision Sheet, and history tuck into a Reference section below, so you are not hunting for the action.
- **Actions show who did them, by name.** Notes and steps read as a person's name (or a clean role like Counsel) where appropriate.
- **A consistent "suggested edit" layout on every flagged item.** For each item you now see the same three things, in the same order: what the counterparty's language does, what your standard is, and CAM's suggested edit (in an expandable box). The same layout shows up in What Changed.
- **The champion always sees the one valid next step.** When a counterparty pushes back, CAM says plainly whether you can settle it yourself (and the limit), or whether it has to be routed up.
- **Submitting decisions confirms itself.** After you submit, the screen updates to the next step.
- **The Guardrails line shows its name and status** (Live or In Development) right in the brief.
- **One clear name for the strictest band.** It is always called Escalate-only, consistently, everywhere you see it.
- **Your dashboard refreshes itself after an update.** You no longer have to ask, CAM updates it in place and keeps your pin, and gives you a quick "what's new" note.

## v1.1.2 (2026-11-08)
- **Steadier redlines under the hood.** The redline builder now reaches edits placed just after a line break or next to a hyperlink, and it refuses to apply a change it can only partly make rather than applying half of it silently.

## v1.1.1 (2026-11-08)
- **Clearer message when a redline can only be downloaded.** If a redline has no inline HTML preview attached, the viewer now says so plainly and tells you to download it, or to re-attach it through "Attach CAM's documents" with its preview so it shows inline next time (instead of a bare "this is a Word file").

## v1.1.0 (2026-11-08)
- **Adding a new client has a clear path now.** If you ask CAM to onboard or add a new client, it points you the right way instead of guessing: ADVOS staff are routed to the internal onboarding workflow, and an outside counsel can start the new client's Guardrails right here (via the Guardrail Architect) and hand the rest (user keys, publishing, entitlement) to ADVOS Pro. CAM will not try to provision keys or publish from this plugin.

## v0.12.0 (2026-09-21)
- **The dashboard warns before you route a stale redline.** If you recorded decisions but CAM hasn't rebuilt the redline yet, Route to counsel / Approve / Send now ask you to confirm, and hand you a ready-to-paste prompt to have CAM regenerate the redline first. You can still proceed if you mean to.


## v0.11.1 (2026-09-09)
- **Dark-mode readability:** the dashboard now uses its own light background instead of borrowing the viewer's, so text stays readable when your app is in dark mode.


## v0.11.0 (2026-09-08)
- **Your adjustments now actually show up.** When you submit decisions, the redline no longer looks unchanged: the dashboard says plainly that CAM is regenerating it, and once CAM rebuilds and attaches the updated redline (applying your exact wording), you review that. No more silent "nothing changed."
- **Counterparty rounds are cleaner.** When you log that the counterparty sent back a draft, it no longer jumps straight to the decision-maker with an empty "CAM re-reviewed" line. It waits for CAM to actually re-review their draft, then it sits with the champion to triage and route up, the same way a first review does.
- **Big files upload reliably.** Uploading a large redline or edited document no longer fails with a size error; the browser sends the file straight to CAM's store.
- **No more duplicate redline buttons.** "CAM's redline (preview)" only appears when it's actually a different document from the current redline.


## v0.10.0 (2026-09-08)
- **Attaching CAM's documents is cleaner.** Use the **Attach CAM's documents** panel to add the redline, its preview, the Decision Sheet, and What Changed in one step. (The old single-file "Attach the redline" button is gone, it could accidentally file the Decision Sheet as a redline.) "Upload my own edited redline" now shows only when it's your turn to edit the redline.
- **The Decision Sheet now shows the full note for each line** on screen (what to change and why), not just "revise." It always had the detail; the on-screen view was dropping it.
- **The inline redline shows up** when you attach its `.html` preview alongside the Word file in the panel.


## v0.9.0 (2026-09-08)
- **"Attach CAM's documents" in the dashboard.** If CAM builds your redline and files but can't upload them from its own workspace (a network limit in some environments), open the contract and use **Attach CAM's documents**: your browser uploads the redline, its preview, the Decision Sheet, and What Changed straight to CAM's store, and the contract is ready to route up. CAM will tell you when to use it.


## v0.8.0 (2026-09-08)
- **CAM now attaches its own documents.** The redline, What Changed, the counterparty-ready redline, and the message pack show up in the dashboard on their own, so the "no redline, nothing to open" gaps are gone. (CAM sends the file straight to CAM's secure store instead of trying to hand it over as text, which never worked for real Word files.)
- **As champion, you can attach the redline while a contract is in review** (the "Attach the redline" button by the documents), so nothing is stuck if you're the one running it.
- **Reassigning a champion updates the detail view right away**, no need to leave and come back.
- **Downloads are reliable**, including the Decision Sheet and legacy `.doc` files (they come down as `.docx`, which Word opens).
- **You can always read a redline inline.** Even after you upload your own Word version, CAM's own redline stays viewable as its own preview.
- **Clearer upload error** when a file is a cloud file that isn't downloaded to your computer yet: open it once, then try again.
- **The no-go band is now called "Escalate-only"** (a clearer name for the strictest, do-not-agree-on-your-own band; the old label was too close to "redline," the marked-up draft).
- **If a new action ever says "not available,"** refresh the Cam-License connector and ask CAM to reopen your dashboard.


## v0.7.0 (2026-09-08)
- **The redline you download is now the full contract in Word.** Every section, with the tracked changes shown in context, not just the parts CAM changed. Open it, accept or reject, and send it on.
- **"What changed" is downloadable too**, as a short Word summary of the decisions, not only an on-screen view.
- **Exec: pull a contract up to your own desk.** Instead of "routing up to yourself," you pull a contract from the champion (or back from counsel) to your own decision. After you see the updated redline you can also revise your decisions before it moves on.
- **Sending is clearer.** Whoever sends (exec, counsel, or champion) is pointed to the counterparty-ready redline and the message pack right at the send step. CAM still never contacts the counterparty; a person always sends.
- **Uploads are reliable and show progress.** Uploading your own redline, the counterparty's returned draft, or the final version now works for large files and shows a clear "uploading" message so it never looks stuck.
- **The counterparty's returned draft is handled properly.** When you log their response, CAM re-reviews their actual changes and shows their version as the current one, with real per-item recommendations for the round.
- **Dead or lost contracts no longer show as overdue.**


## v0.5.1 (2026-08-27)
- Clearer decision panel: each flagged line now shows a short plain-language description and CAM's recommendation (no more bare items), the contract's assigned champion is shown (or "none assigned"), and elapsed time displays correctly.


## v0.5.0 (2026-08-20)
- **Contracts show up the moment CAM reviews them.** A contract now appears in your dashboard as **In review** (with the clock running) as soon as CAM reviews it, even before it is routed anywhere, so nothing sits unseen. From there you route it up, send it to the counterparty, or close it out.


## v0.3.0 - 2026-08-05
- **New: a Counterparty Messaging Pack.** After a review, CAM can draft the **email to send the counterparty** with your redline and **talking points for the call** - plus, when something needs sign-off, the **email to route it to the client's exec/counsel**. CAM offers it right after the review; it only drafts (you edit and send), stays within what's cleared to negotiate, and never reveals the client's fallback positions.
- The one-page review summary is now simply called the **Decision Sheet** (dropped the internal "v2" label).

## v0.2.0 - 2026-08-03
- **Say hi to CAM.** The assistant is now called **CAM** everywhere (all caps, no "she/her") - same helper, clearer name. Your **Cam-License** connection is unchanged.

## v0.1.0 - 2026-07-23
- First Practitioner build: one install and one connection handle **all** your CAM clients. CAM asks which client each contract is for, then reviews against that client's Guardrails.
