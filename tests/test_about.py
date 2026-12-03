"""The About view shows the release version, which must match pyproject.toml (and so the release tag)."""
import tomllib
from pathlib import Path

import flet as ft
from fakes import FakeApp, walk

import app_info
from views import about

ROOT = Path(__file__).resolve().parents[1]


def test_version_matches_pyproject():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert app_info.VERSION == project["version"]


def test_about_shows_name_version_team_and_bug_link():
    screen = about.view(FakeApp(lambda req: None, profile={"username": "ash"}))
    shown = " ".join(c.value for c in walk(screen) if isinstance(c, ft.Text) and c.value).upper()  # tags are caps
    assert f"VERSION {app_info.VERSION}" in shown
    assert f"TEAM {app_info.TEAM_NAME}".upper() in shown
    assert any(getattr(c, "url", None) == app_info.ISSUES_URL for c in walk(screen))
