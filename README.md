# hapa-trellis

[Interface coverage and verification](docs/FEATURE_PARITY.md)

<!-- HAPA_ECOSYSTEM_CONTEXT_START -->
## Hapa ecosystem context

Unless this repository explicitly declares a narrower, evidence-backed maturity for a particular capability, treat its Hapa-facing work as **First Pass / Prototype Stage**. Interfaces and workflows may change. There is no general promise of stability, compatibility, uptime, production support, or fitness for a particular use. A label such as **Core** describes current ecosystem importance, not production readiness; a declared release, verified state, MVP, scaffold, or archive status applies only to the named surface and supporting evidence.

Use Hapa as an artist kit. Apps and nodes are work surfaces or specialized paints; Cards and Decks are reusable swatches, recipes, constraints, and remembered techniques; agents are paintbrushes that apply and combine them; Hapa protocols keep the canvas attributable, bounded, and reversible. Start from the closest existing app, Card, agent pattern, or protocol as a **jump-off point**, adapt that pre-existing wisdom to the new problem, verify the result, and preserve source ownership, custody, licenses, attribution, and lineage.

Calder welcomes **for-profit and nonprofit teams and organizations** to suggest a clearly attributed ecosystem presence, service integration, public-interest pilot, connector, Card/Deck, agent route, or future decentralized-commerce experiment. This is an open invitation to explore, not a promise of partnership, acceptance, compatibility, decentralization, funding, commerce capability, or commercial outcome. Canonical guidance: `$HAPA_FRONT_DOOR_ROOT/docs/ECOSYSTEM_STAGE_AND_PARTICIPATION.md` ([public copy](https://github.com/calderwong/hapa/blob/main/docs/ECOSYSTEM_STAGE_AND_PARTICIPATION.md)).
<!-- HAPA_ECOSYSTEM_CONTEXT_END -->

[Hapa integration](https://github.com/calderwong/hapa-trellis) · [Trellis Mac](https://github.com/shivampkumar/trellis-mac) · [Microsoft TRELLIS.2](https://github.com/microsoft/TRELLIS.2)

## Place in the Hapa artist kit

Hapa Trellis is an image-to-3D preparation and provenance work surface. It lets
an operator or agent begin from an image Card, queue a bounded generation job,
and return a 3D asset plus source/engine lineage that another Hapa app can
inspect instead of treating an opaque model output as ownerless truth.

| Question | Truthful answer |
| --- | --- |
| Best jump-off point for | Local image-to-3D queue, API/CLI/UI integration, deterministic pipeline tests, and provenance-bearing 3D Asset Cards. |
| Hapa-owned layer | Loopback auth, task queue, persistence, telemetry, Cards, UI/API/CLI/desktop shells, deterministic stub, and engine adapter. |
| Upstream-owned layer | The Trellis Mac port and Microsoft TRELLIS.2 research/model/runtime; their licenses, model terms, access, quality, and performance claims remain upstream. |
| Neighboring Hapa capabilities | Source-image/Card origins provide inputs; Overwind may acknowledge a separately published Card event; Avatar/scene/viewer nodes may consume an approved 3D asset. No live Card-plane publication is declared here. |
| What the stub proves | Queue, parity, persistence, and provenance mechanics only—not Trellis model availability or 3D quality. |

**Current state:** Phase 0/1 prototype integration. API/CLI/UI parity is declared
for the deterministic stub surface. The real engine is optional, separately
configured, and subject to upstream setup and model-access requirements.

`.hapaTrellis` is a Mac-first Hapa node for image-to-3D asset generation. It exposes one truthful command contract across UI, CLI, and API, uses a local authenticated FastAPI service for long-running generation, and mints generated 3D assets as provenance-bearing Hapa Cards.

## Ownership and upstream attribution

| Role | Source | What it owns |
| --- | --- | --- |
| Hapa Trellis node | This repository | Hapa auth, queue, persistence, Cards, telemetry, UI/API/CLI, desktop shells, stub engine, and the Trellis adapter. |
| Upstream Trellis Mac | [shivampkumar/trellis-mac](https://github.com/shivampkumar/trellis-mac) | The Mac 3D-generation engine, port-specific implementation, setup, releases, and upstream performance/quality claims. |
| Foundational upstream | [Microsoft TRELLIS.2](https://github.com/microsoft/TRELLIS.2) | The underlying TRELLIS.2 research and implementation lineage used by the Mac port. |

**Hapa relationship: Integrated.** Hapa does not claim invention of Trellis, Trellis Mac, their model, or their generation results. The Hapa-owned work is the node contract and integration layer around the explicitly configured upstream engine.

## Current phase

This scaffold implements the Phase 0/1 truth spine:

- Local FastAPI node with bearer auth
- `.node_token` discovery
- SQLite task, asset, and event projection
- Async queue and worker lifecycle
- Deterministic stub engine for tests
- Trellis Mac adapter seam
- CLI/API command parity
- SwiftUI package shell with Mode Gravity surfaces
- Electron desktop shell and double-click launcher

The real Trellis Mac engine is integrated behind
`HAPA_TRELLIS_ENGINE=trellis-mac` and
`HAPA_TRELLIS_ENGINE_DIR=/path/to/trellis-mac`. A legacy Calder-workstation
path may be auto-detected by the adapter, but public clones should always set
`HAPA_TRELLIS_ENGINE_DIR` explicitly.

## Quick start

```bash
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
hapa-trellis serve
```

Open http://127.0.0.1:8750/ in a local browser. The dashboard establishes its
own short-lived session. Use **Operator guides** for the README, interface
contract and verification table. The CLI discovers its credential locally.
With the same virtual environment active, check the node from a second shell.

```bash
hapa-trellis health
hapa-trellis capabilities
```

If the service is unreachable, confirm the configured port and literal loopback
address. If the dashboard stops refreshing, use **Refresh Runtime**. Check the
queue before resubmitting a command whose outcome is unclear. A session timeout
does not cancel work already accepted by the queue.

## Generate with the stub engine

```bash
hapa-trellis generate --image-path /path/to/input.png --output-format glb --quality standard
```

In the browser, enter the path of an authorized local image before choosing
**Queue Stub GLB**. The task ID appears as soon as the node accepts the job.
Watch for a successful terminal status before selecting **Download**.

The stub engine creates deterministic local assets and Cards without downloading Trellis weights. It is for parity, queue, and provenance tests only.

## Real Trellis Mac engine

Set:

```bash
export HAPA_TRELLIS_ENGINE=trellis-mac
export HAPA_TRELLIS_ENGINE_DIR=/path/to/trellis-mac
```

The adapter expects a Trellis Mac checkout with a usable Python environment and `generate.py`. Model downloads, Hugging Face authentication, and gated model access must be handled explicitly by the operator.

Check readiness:

```bash
.venv/bin/hapa-trellis doctor
scripts/check_trellis_model_access.sh
```

If the checkout is found but not ready, run the upstream setup explicitly:

```bash
cd /path/to/trellis-mac
hf auth login
bash setup.sh
```

Then launch with:

```bash
export HAPA_TRELLIS_ENGINE=trellis-mac
export HAPA_TRELLIS_ENGINE_DIR=/path/to/trellis-mac
.venv/bin/hapa-trellis serve
```

The adapter runs `generate.py` using the Trellis checkout's `.venv/bin/python` by default. Override with `HAPA_TRELLIS_ENGINE_PYTHON` if needed.

Run a real queued smoke after model access is granted:

```bash
scripts/generate_real_trellis_asset.sh
```

## Dashboard

Run:

```bash
./launch_hapa_trellis_desktop.command
```

Or double-click:

```text
Launch Hapa Trellis.command
```

The desktop launcher starts the Electron shell, which launches or reuses the local FastAPI node, validates `.hapaTrellis` health/capabilities, and loads the authenticated loopback dashboard.

Developer launch commands:

```bash
scripts/launch_hapa_trellis.sh --setup
scripts/launch_hapa_trellis.sh --run
scripts/launch_hapa_trellis.sh --electron
scripts/launch_hapa_trellis.sh --open
```

## Runtime files

- `.node_token`: local bearer token
- `data/hapa_trellis.db`: SQLite projection
- `data/runtime.json`: local runtime discovery record
- `~/hapa_artifacts/hapa-trellis/runs/<task_id>/`: generated assets and Cards

## Doctrine

- Integrity over fake progress
- Queue-first for heavy generation
- Hypercore/Card provenance compatibility
- CLI/API/UI parity
- Loopback-first local control plane

## Publication and license boundary

The Hapa integration layer is attributed to Hapa.ai / Calder Wong unless a file
says otherwise. Microsoft TRELLIS.2, Trellis Mac, FastAPI, Electron, and other
dependencies remain independent upstream work under their own licenses and
model terms. Public visibility does not grant model access, redistribute upstream weights, or
validate upstream quality/performance claims.

[MIT](LICENSE): free to use, change and sell. The notice stays with it. Who made it, what is in it from others and what is not given: [NOTICE.md](NOTICE.md). Why this license: [Licenses and credit](https://github.com/calderwong/hapa/blob/main/docs/LICENSING.md).

## Verify without model access

Use the project virtual environment and Node 20 or later. The API test owns
one temporary loopback listener and an isolated stub queue. It creates no
production tasks. The policy and client checks require no running server.

```bash
.venv/bin/python -B tests/session_policy.py
node tests/session_client.cjs
.venv/bin/python -B tests/run_api_smoke.py
.venv/bin/python -B tests/run_baseline.py
```

## Documentation

Use the [documentation index](docs/INDEX.md) for this checkout's interface,
source ownership and verification boundaries.
