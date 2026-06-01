import threading
import time

import pytest

from receiptflow.config import settings


def test_supports_color_false_when_not_tty(monkeypatch):
    from receiptflow.utils import terminal_ui

    monkeypatch.setattr(terminal_ui.sys.stdout, "isatty", lambda: False)
    monkeypatch.delenv("NO_COLOR", raising=False)
    assert terminal_ui.supports_color() is False


def test_supports_color_false_when_no_color_env(monkeypatch):
    from receiptflow.utils import terminal_ui

    monkeypatch.setattr(terminal_ui.sys.stdout, "isatty", lambda: True)
    monkeypatch.setenv("NO_COLOR", "1")
    assert terminal_ui.supports_color() is False


def test_dots_loader_noop_when_cli_debug_off(monkeypatch):
    from receiptflow.utils.terminal_ui import DotsLoader

    monkeypatch.setattr(settings, "cli_debug", False)
    before = threading.active_count()
    with DotsLoader():
        time.sleep(0.05)
    after = threading.active_count()
    assert after == before


def test_dots_loader_noop_when_not_tty(monkeypatch):
    from receiptflow.utils import terminal_ui
    from receiptflow.utils.terminal_ui import DotsLoader

    monkeypatch.setattr(settings, "cli_debug", True)
    monkeypatch.setattr(terminal_ui.sys.stdout, "isatty", lambda: False)
    before = threading.active_count()
    with DotsLoader():
        time.sleep(0.05)
    after = threading.active_count()
    assert after == before


def test_print_functions_no_crash_when_debug_off(monkeypatch, capsys):
    from receiptflow.utils.terminal_ui import (
        print_llm_in,
        print_llm_out,
        print_node_header,
        print_state,
    )

    monkeypatch.setattr(settings, "cli_debug", False)
    print_node_header("test_node")
    print_state("STATE IN", "{}")
    print_llm_in("prompt")
    print_llm_out('{"ok": true}')
    captured = capsys.readouterr()
    assert captured.out == ""
