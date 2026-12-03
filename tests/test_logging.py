"""Errors go to a log file in the user data folder (CCCS 106 R8), and network failures are logged."""
import logging

import httpx
import pytest

from api import Api, ApiError
from app_logging import LOG_NAME, setup_logging
from data import paths


def test_data_dir_honours_flets_storage_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path / "flet-data"))
    assert paths.data_dir() == tmp_path / "flet-data" and (tmp_path / "flet-data").is_dir()


def test_errors_are_written_to_the_log_file(tmp_path):
    path = setup_logging(tmp_path)
    setup_logging(tmp_path)  # a second call must not add a second handler (no duplicate lines)
    logging.getLogger("awxcend.test").error("disk full while saving meal 7")
    for h in logging.getLogger().handlers:
        h.flush()
    assert path == tmp_path / LOG_NAME
    assert path.read_text(encoding="utf-8").count("disk full while saving meal 7") == 1
    for h in [h for h in logging.getLogger().handlers if getattr(h, "baseFilename", "").startswith(str(tmp_path))]:
        logging.getLogger().removeHandler(h)
        h.close()


def test_network_and_server_failures_are_logged_without_tokens(caplog):
    def offline(req):
        raise httpx.ConnectError("no route", request=req)

    api = Api("https://example.supabase.co", "pub", transport=httpx.MockTransport(offline))
    api.set_session({"access_token": "secret-token", "refresh_token": "r", "user": {"id": "u1"}})
    with caplog.at_level(logging.WARNING), pytest.raises(ApiError):
        api.call("get-meal-logs", params={"q": "x"})
    assert "/functions/v1/get-meal-logs" in caplog.text and "secret-token" not in caplog.text

    caplog.clear()
    api = Api("https://example.supabase.co", "pub",
              transport=httpx.MockTransport(lambda req: httpx.Response(503, json={"error": "db down"})))
    with caplog.at_level(logging.WARNING), pytest.raises(ApiError):
        api.call("get-meal-logs")
    assert "Server error 503" in caplog.text
