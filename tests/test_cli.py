"""Tests for oraplanviz_agent.cli -- console output the user relies on."""

from __future__ import annotations

import io
import logging
import sys

from oraplanviz_agent import cli


class _FakeServer:
    def serve_forever(self):
        raise KeyboardInterrupt

    def server_close(self):
        pass


def test_banner_reaches_a_non_tty_stdout_before_serving(monkeypatch):
    """Under nohup, `| tee` or Docker stdout is block-buffered; the token must
    still be written out before the server starts blocking."""
    raw = io.BytesIO()
    stdout = io.TextIOWrapper(raw, encoding="utf-8", line_buffering=False, write_through=False)
    monkeypatch.setattr(sys, "stdout", stdout)
    seen_at_serve = {}

    class Server(_FakeServer):
        def serve_forever(self):
            seen_at_serve["bytes"] = raw.getvalue()
            raise KeyboardInterrupt

    monkeypatch.setattr(cli, "create_server", lambda *a, **k: Server())
    assert cli.main(["--token", "tok-123"]) == 0
    assert b"Bearer token:      tok-123" in seen_at_serve["bytes"]


def test_statement_log_is_shown_and_access_log_only_when_verbose(monkeypatch):
    monkeypatch.setattr(cli, "create_server", lambda *a, **k: _FakeServer())

    cli.main(["--token", "t"])
    assert logging.getLogger("oraplanviz_agent.db").getEffectiveLevel() == logging.INFO
    assert logging.getLogger("oraplanviz_agent.server").getEffectiveLevel() == logging.WARNING

    cli.main(["--token", "t", "--verbose"])
    assert logging.getLogger("oraplanviz_agent.server").getEffectiveLevel() == logging.INFO
    # Running main twice must not print every line twice.
    console = [
        h
        for h in logging.getLogger("oraplanviz_agent").handlers
        if getattr(h, "_oraplanviz_console", False)
    ]
    assert len(console) == 1
