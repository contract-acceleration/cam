# CAM plugin (`cam-contract-acceleration`)

The one CAM plugin for every client. **One install, one `Cam-License` connector.** Your key determines which
client(s) you cover: a company's own team sees just their client; a counsel serving several (the ADVOS Pro
team, or outside counsel with their own book) sees their set; cross-client is refused by the service. No
per-client plugins, no swapping.

- **cam-coach** - the front door. Uses your client when your key covers one; asks which client when it covers several, then routes.
- **cam-contract-review** - loads that client's Guardrails from the CAM Service (doc_ids built from the client slug) and produces the redline + Decision Sheet + route, plus, on request, a Counterparty Messaging Pack (email + talking points). Cross-client is refused by the service.
- **cam-guardrail-architect** - author or update a client's Guardrails (counsel/exec).
- **cam-feedback** - routes to the ADVOS Pro feedback form.

**Entitlement:** your Cam-License key resolves to your client set, enforced server-side. You can only load
Guardrails for clients your key covers.

**Branding:** co-brands each deliverable and the dashboard header with the specific client's logo and
contracting entity, served per client by the branding service (`get_brand`); nothing client-specific is baked
into the plugin except the shared CAM mark. CAM is an ADVOS Pro solution; CAM prepares, a human decides and
signs; not legal advice.
