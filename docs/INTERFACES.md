# Hapa Trellis Interface Contract

Loopback authenticated API on port 8750 with CLI `hapa-trellis`. Commands: `serve`, `health`, `capabilities`, `generate`, task/asset reads/downloads, and `doctor`. SwiftUI and Electron shells are the UI surfaces.

CLI help verified. The deterministic stub is the local verification path; real image-to-3D generation requires a configured Trellis Mac engine.

## Dashboard access

Open the local root at the configured literal address. The browser sends an
empty `POST /local/session` with an exact same-origin `Origin` and `Host`,
`Sec-Fetch-Site: same-origin` and `X-Hapa-Intent: trellis-dashboard`. A valid
session resumes with its original deadline. The first-party client keeps
credentials in the browser cookie jar and sends the intent on protected reads
and writes. Writes require the exact origin. Trusted programmatic clients
continue to use bearer authorization.

Only a 401 with `detail.code` equal to `session_required` and `detail.phase`
equal to `pre_dispatch` permits one automatic session recovery and one repeat
of the original request. Ambiguous timeouts and other errors require checking
the queue. The dashboard stops automatic refresh after an error.

`GET /v1/docs/{name}` accepts `overview`, `interfaces` or `parity`. Its source
field names the relative document. The browser renders the body as text.
