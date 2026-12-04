"""Repository boundary for social and community Edge Function calls."""

from typing import Any


class SocialRepository:
    """Own all network calls used by the Social view."""

    def __init__(self, api: Any):
        self.api = api

    def request(self, function: str, method: str = "GET", body: Any = None,
                params: dict | None = None) -> Any:
        """Call one authenticated social Edge Function."""
        return self.api.call(function, method, body, params=params)
