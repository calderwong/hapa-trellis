# Agent Guide — hapa-trellis

## Repository role

This is the canonical local source root for **hapa trellis**. Read `README.md` and `hapa-node.json` before implementation, and preserve the declared UI, CLI, API, data, and Hapa coordination boundaries.

## Safe edit boundaries

- Keep credentials, tokens, local databases, logs, caches, generated build output, and operator-private evidence out of Git.
- Preserve source provenance and append-only Hapa board/event history.
- Prefer loopback defaults for local services and do not broaden authority through implementation convenience.
- Verify the relevant package, runtime, smoke, and UI checks documented by the repository before handoff.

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
