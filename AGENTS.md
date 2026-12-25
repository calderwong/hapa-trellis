# Agent Guide — hapa-trellis

<!-- HAPA_ECOSYSTEM_AGENT_CONTEXT_START -->
## Ecosystem stage and claim discipline

- Treat this repository's Hapa-facing work as **First Pass / Prototype Stage** unless the owning docs explicitly declare a narrower, evidence-backed maturity for the capability in scope. Never imply a general stability, compatibility, availability, support, or production-readiness guarantee.
- `Core` means important to current ecosystem operation, not production-ready. Preserve explicit local states such as released, verified, MVP, scaffold, deprecated, or archive/reference, and keep each claim bounded to its evidence.
- Use Hapa as an artist kit: apps/nodes are work surfaces or specialized paints, Cards/Decks are reusable swatches and recipes, agents are paintbrushes, and protocols keep the canvas attributable and reversible. Begin from the nearest existing app, Card, agent pattern, or protocol as a jump-off point; inspect it, adapt it, verify it, and write useful evidence back.
- Preserve origin ownership, custody, authority, privacy, licenses, upstream attribution, and lineage. Hapa presence or integration never transfers upstream ownership.
- The open invite to for-profit and nonprofit teams is exploratory. Do not imply partnership, endorsement, acceptance, compatibility, decentralization, funding, nonprofit status, commerce capability, or commercial terms without separate evidence and explicit human approval.
- Canonical guidance: `$HAPA_FRONT_DOOR_ROOT/docs/ECOSYSTEM_STAGE_AND_PARTICIPATION.md` ([public copy](https://github.com/calderwong/hapa/blob/main/docs/ECOSYSTEM_STAGE_AND_PARTICIPATION.md)).
<!-- HAPA_ECOSYSTEM_AGENT_CONTEXT_END -->

## Repository role

`hapa-trellis` is Hapa's Mac-first image-to-3D integration node. It owns the
local auth, queue, persistence, provenance Cards, telemetry, UI/API/CLI/desktop
surfaces, deterministic test stub, and adapter seam. It does not own the
Trellis Mac engine, Microsoft TRELLIS.2, upstream models, weights, setup,
licenses, quality, or performance claims.

## Capability orientation for agents

- **Paint/work surface:** turn an explicitly sourced image into a queued 3D
  generation task and a provenance-bearing asset/Card result.
- **Jump-off rule:** use the deterministic stub to validate Hapa contracts; use
  a separately configured upstream engine only when its environment, model
  access, and terms are ready.
- **Current claim:** `phase-0-1-prototype-integration`. API/CLI/UI parity is
  bounded to the stub. A successful stub task is not proof of Trellis model
  availability or output quality.
- **Custody:** keep source-image rights, engine/model identity, parameters,
  hashes, outputs, and operator decisions explicit. No live Overwind Card
  acknowledgement path is declared.
- **Attribution:** preserve `NOTICE.md` and the upstream links in
  `hapa-node.json`; never present upstream research, ports, model access, or
  generation claims as Hapa inventions.

Read `README.md`, `NOTICE.md`, `SECURITY.md`, `hapa-node.json`, and
`docs/INTERFACES.md` before implementation.

## Safe edit boundaries

- Keep credentials, tokens, local databases, logs, caches, generated build output, and operator-private evidence out of Git.
- Preserve source provenance and append-only Hapa board/event history.
- Prefer loopback defaults for local services and do not broaden authority through implementation convenience.
- Verify the relevant package, runtime, smoke, and UI checks documented by the repository before handoff.
- Keep the stub and real-engine results visibly distinct in API, CLI, UI,
  telemetry, Cards, tests, and documentation.
- Keep model weights, gated credentials, input media, generated assets,
  `.node_token`, and runtime databases outside Git.

## New Application Build Gate

Whenever an agent picks up, resumes, or receives a handoff for a new application build task, it MUST complete this gate before implementation:

1. Re-read `$HAPA_FRONT_DOOR_ROOT/docs/HAPA_PROTOCOL_STANDARDS.md` on every pickup, resume, or handoff.
2. Confirm the intended app root and repository boundary. Every new standalone app MUST be initialized as its own Git repository before implementation files are created.
3. Inspect `git status --short --branch`, then establish or update the app README and `AGENTS.md`.
4. Record the standards review and verified repository root in the task, handoff, session note, or append-only board evidence.


## Completion Commit Protocol

- Finish every implementation pass with the relevant verification gates.
- Review the diff and keep credentials, runtime state, generated build output, and unrelated operator data out of Git.
- Commit completed work before handoff unless the user explicitly asks for an uncommitted draft.
- Use the repository's configured identity; never change global Git identity as part of a task.

## Dashboard and release checks

Verify the literal loopback session and the separate CLI credential path using
the four checks in the README. Keep the operator guides allowlisted. Test a
typed rejection, expiry recovery and ambiguous write response before changing
retry behavior. Never record cookies, bearer values or session response headers.

## Code and documentation always sync — 2026-12-25

Push what you commit, at once. Code and documentation always sync to this repository's home on GitHub, public or private, and nobody asks Calder about it. Data that a running copy made follows `.hapa/sync.json`; without a rule it stays. Keys never go. Never force. The rule: [Code, documentation and data](https://github.com/calderwong/hapa/blob/main/docs/CODE_DOCS_AND_DATA.md).
