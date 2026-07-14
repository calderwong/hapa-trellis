# Security

`hapa-trellis` is local-first.

- The API binds to `127.0.0.1` by default.
- All non-public endpoints require `Authorization: Bearer <token>`.
- The local token is stored in `.node_token` and can be overridden with `HAPA_TRELLIS_TOKEN`.
- Generated outputs are written outside Git by default under `~/hapa_artifacts/hapa-trellis`.
- External engine setup is explicit; this node does not silently download gated model weights.

Do not expose the node API to an untrusted network without an additional security review.
