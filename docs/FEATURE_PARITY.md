# Trellis queue and asset interfaces

Use `hapa-trellis` for the [CLI](../python/hapa_trellis_node/cli.py). The [dashboard](../web/app.js) establishes a bounded HttpOnly session with the [server](../python/hapa_trellis_node/app.py) on first use. Keep the listener on trusted loopback and treat the rendered HTML, session responses and output paths as private. The [interface contract](../docs/INTERFACES.md) distinguishes the deterministic stub from the optional Trellis Mac engine.

The [API smoke fixture](../tests/run_api_smoke.py) covers local session, capabilities, stub submission and telemetry. The checks below leave native UI behavior, real model access, output quality and downstream Card acknowledgement open. Preserve [upstream attribution](../NOTICE.md) and source rights.

| Capability | API | CLI | UI | Data source | Auth | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Connect | `GET /health`, `POST /local/session` | `health` | Dashboard health badge | Running node and local settings | Public health, same-origin loopback session | Check the service identity and protected request outcome. Do not copy credentials into receipts. | partial |
| Inspect engine readiness | `GET /capabilities`, `GET /v1/engine/status` | `capabilities`, `doctor` | Engine Readiness | Local settings and installed adapter | Session or bearer for protected HTTP, local access for diagnostics | Check the selected engine and missing requirements separately from the protocol flag. | partial |
| Queue a fixture | `POST /v1/commands` | `generate --engine stub --image-path FILE` | Queue Stub GLB or Forge Command | Authorized image and task queue | Session or bearer and permission to process the input | Confirm stub selection and capture the returned task ID. A queued task still needs an outcome. | partial |
| Track the result | `GET /v1/tasks`, `GET /v1/tasks/{task_id}` | `tasks`, `task-get --task-id ID` | Task Queue | SQLite task projection | Session or bearer | Retrieve the same task ID and compare terminal status before requesting output. | partial |
| Inspect the asset | `GET /v1/assets`, `GET /v1/assets/{asset_id}/download` | `assets`, `asset-download --asset-id ID --output FILE` | Assets | Asset records and artifact files | Session or bearer and authorized output location | Compare the fixture asset ID, format and source task. Inspect Card lineage separately if minting was enabled. | partial |
| Read operator guides | `GET /v1/docs/{name}` | Local guide files | Operator guides | Three fixed Markdown files | Session or bearer | Read the README and confirm an unknown name is rejected. | partial |
| Review queue activity | `GET /v1/events`, `GET /v1/telemetry` | No standalone event or telemetry command | Director Track shows recent events | Event log and metrics | Session or bearer | Match a fixture task event with the observed outcome. Aggregate counts alone cannot identify a task. | partial |
