"""Socket-free boundary and expiration tests with synthetic settings."""
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException, Request, Response

from hapa_trellis_node.auth import BrowserSessions, MAX_SESSIONS, authorize, require_browser


def run():
    sessions = BrowserSessions(8750)
    settings = SimpleNamespace(host="127.0.0.1", port=8750, token="fixture")
    headers = [(b"host", b"127.0.0.1:8750"), (b"origin", b"http://127.0.0.1:8750"),
               (b"x-hapa-intent", b"trellis-dashboard"), (b"sec-fetch-site", b"same-origin")]
    state = SimpleNamespace(sessions=sessions)

    def req(h=headers, **kw):
        scope = dict(type="http", scheme="http", server=("127.0.0.1", 8750),
                     client=("127.0.0.1", 12345), method="POST", path="/local/session",
                     headers=h, app=SimpleNamespace(state=state))
        return Request({**scope, **kw})

    def refused(action, status=403):
        try:
            action()
        except HTTPException as exc:
            assert exc.status_code == status
            return exc.detail
        raise AssertionError("request was accepted")

    refused(lambda: require_browser(req(), settings))
    state.listener = ("0.0.0.0",8750)
    refused(lambda: require_browser(req(), settings))
    state.listener = ("127.0.0.1",8750)
    require_browser(req(), settings)
    for i in range(len(headers)):
        refused(lambda: require_browser(req(headers[:i]+headers[i+1:]), settings))
        refused(lambda: require_browser(req(headers+[headers[i]]), settings))
        refused(lambda: require_browser(req(headers[:i]+[(headers[i][0],b"wrong")]+headers[i+1:]), settings))
    refused(lambda: require_browser(req(client=("192.0.2.1", 12345)), settings))
    refused(lambda: require_browser(req(server=("0.0.0.0", 8750)), settings))
    refused(lambda: require_browser(req(headers+[(b"forwarded",b"for=127.0.0.1")]), settings))
    refused(lambda: require_browser(req(), SimpleNamespace(host="0.0.0.0",port=8750)))
    answer = Response()
    sessions.issue(req(), answer)
    cookie = answer.headers["set-cookie"].split(";")[0].encode()
    authed = req(headers + [(b"cookie", cookie)])
    authorize(authed, settings)
    refused(lambda: authorize(req(headers[2:]+[(b"cookie",cookie)]), settings))
    refused(lambda: authorize(req(headers+[(b"cookie",cookie),(b"authorization",b"Bearer denied")]),settings))
    sessions.issue(authed, Response())
    assert len(sessions.expires)==1
    with patch('hapa_trellis_node.auth.time.monotonic',return_value=max(sessions.expires.values())+1):
        assert refused(lambda: authorize(authed, settings),401)=={"code":"session_required","phase":"pre_dispatch"}
        sessions.issue(authed,Response())
        assert sessions.current(authed) is None
    for i in range(MAX_SESSIONS-1):
        sessions.issue(req(), Response())
    refused(lambda:sessions.issue(req(),Response()),429)
    print("PASS · loopback, origin, intent, header cardinality, resume, expiry and capacity")


if __name__ == "__main__":
    run()
