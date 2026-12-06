"""How the server picks the user's time zone (resolve_local_tz), and `python -m`."""

import runpy
import sys
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from apple_calendar_mcp import __version__, timeutil
from apple_calendar_mcp.timeutil import TZ_ENV_VAR, resolve_local_tz, to_local


def test_bad_names_are_skipped(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(TZ_ENV_VAR, "Not/AZone")
    monkeypatch.setenv("TZ", ":Europe/Istanbul")
    assert resolve_local_tz("") == ZoneInfo("Europe/Istanbul")


def test_zone_comes_from_the_localtime_link(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(TZ_ENV_VAR, raising=False)
    monkeypatch.delenv("TZ", raising=False)
    monkeypatch.setattr(timeutil.Path, "resolve", lambda self: Path("/var/db/timezone/zoneinfo/Asia/Tokyo"))
    assert resolve_local_tz() == ZoneInfo("Asia/Tokyo")


@pytest.mark.parametrize("target", [Path("/etc/no-zone-here"), OSError("unreadable")])
def test_falls_back_to_the_system_offset(monkeypatch: pytest.MonkeyPatch, target: object) -> None:
    def resolve(self: Path) -> Path:
        if isinstance(target, Exception):
            raise target
        assert isinstance(target, Path)
        return target

    monkeypatch.delenv(TZ_ENV_VAR, raising=False)
    monkeypatch.delenv("TZ", raising=False)
    monkeypatch.setattr(timeutil.Path, "resolve", resolve)
    tz = resolve_local_tz()
    assert tz == datetime.now().astimezone().tzinfo


def test_to_local() -> None:
    utc = datetime(2026, 12, 7, 6, 0, tzinfo=UTC)
    assert to_local(utc, ZoneInfo("Europe/Istanbul")).hour == 9


def test_runs_as_a_module(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(sys, "argv", ["applecal-mcp", "--version"])
    with pytest.raises(SystemExit) as exit_info:
        runpy.run_module("apple_calendar_mcp", run_name="__main__")
    assert exit_info.value.code in (0, None)
    assert __version__ in capsys.readouterr().out
