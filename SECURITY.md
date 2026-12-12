# Security

`hapa-trellis` is local-first.

- The API binds to `127.0.0.1` by default.
- CLI and API clients use bearer authorization. Keep the local credential out
  of page content, browser storage, command histories, URLs and logs.
- The first-party browser exchanges an empty POST for an opaque, host-only
  HttpOnly, SameSite=Strict cookie. It expires after 15 minutes or a server
  restart. At most 64 sessions are held in process. There is no GET issuance.
- Use `hapa-trellis serve` on literal loopback. Direct ASGI imports have no browser session authority. Third-party interactive documentation scripts are disabled. The schema remains available at `/openapi.json`. The server checks the peer,
  configured listener, host, origin, fetch metadata and explicit UI intent.
  Cookies alone cannot authorize commands. No reverse proxy is supported.
- This is a single-user local trust boundary. Cookies are host scoped, so use
  a trusted workstation with trusted loopback services. Close untrusted local
  services before use. A local program with account access can also read the
  CLI credential. For suspected disclosure, stop the service, replace its
  credential through the owner and restart only under operator control.
- The local token is stored in `.node_token` and can be overridden with `HAPA_TRELLIS_TOKEN`.
- Generated outputs are written outside Git by default under `~/hapa_artifacts/hapa-trellis`.
- External engine setup is explicit; this node does not silently download gated model weights.

Do not expose the node API to an untrusted network without an additional security review.
