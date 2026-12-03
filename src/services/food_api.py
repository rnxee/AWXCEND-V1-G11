"""Food search API client: the only code that makes the food-search HTTP request (CCCS 106 API option).

It calls the backend's `search-food` REST endpoint with httpx.AsyncClient, so the window never freezes
while waiting. That endpoint looks foods up in our own food table and in USDA FoodData Central. The
USDA key stays on the server, so no API key is ever inside the app (API6), and the server's rate limit
keeps us within USDA's terms.

Every failure becomes a FoodApiError whose `message` is safe to show and whose `kind` says what went
wrong: "offline", "timeout", "http" or "bad_response" (API4).
"""
import asyncio
from collections.abc import Callable
from typing import Any

import httpx

TIMEOUT = httpx.Timeout(10.0, connect=5.0)  # API3: every request has a timeout


class FoodApiError(Exception):
    """A food search that failed. `message` is written for the user; `kind` is for code and tests."""

    def __init__(self, message: str, kind: str):
        super().__init__(message)
        self.message, self.kind = message, kind


class FoodApiClient:
    """Searches foods by name. `token()` gives the current access token; `refresh()` renews it once."""

    def __init__(self, base_url: str, api_key: str, token: Callable[[], str], refresh: Callable[[], None],
                 transport: httpx.AsyncBaseTransport | None = None):
        self.url = f"{base_url}/functions/v1/search-food"
        self.api_key, self._token, self._refresh, self._transport = api_key, token, refresh, transport

    @classmethod
    def for_api(cls, api: Any) -> "FoodApiClient":
        """A client that signs requests with the app's current session (see api.Api)."""
        def token() -> str:
            return api.session["access_token"] if api.session else api.key
        return cls(api.url, api.key, token, api.refresh)

    async def search(self, query: str) -> list[dict]:
        """Foods matching `query` (API2: the query comes from the user). Raises FoodApiError."""
        for attempt in (1, 2):
            try:
                async with httpx.AsyncClient(timeout=TIMEOUT, transport=self._transport) as client:
                    res = await client.get(self.url, params={"query": query.strip()},
                                           headers={"apikey": self.api_key, "Authorization": f"Bearer {self._token()}"})
            except httpx.TimeoutException as e:
                raise FoodApiError("Food search took too long.",
                                   "timeout") from e
            except httpx.HTTPError as e:
                raise FoodApiError("No internet connection.", "offline") from e
            if res.status_code == 401 and attempt == 1:  # an expired session: renew it once, then retry
                try:
                    await asyncio.to_thread(self._refresh)
                except Exception as e:
                    raise FoodApiError("Your session ended. Please sign in again.", "http") from e
                continue
            if res.is_error:
                raise FoodApiError(f"Food search is unavailable right now (error {res.status_code}).",
                                   "http")
            return parse_results(res)
        raise FoodApiError("Your session ended. Please sign in again.", "http")


def parse_results(res: httpx.Response) -> list[dict]:
    """The usable foods in a response. A body that isn't the expected shape is a bad_response; a single
    malformed food (no name, or nutrition that isn't an object) is skipped instead of breaking the list."""
    try:
        data = res.json()
    except ValueError as e:
        raise FoodApiError("Food search sent back something unexpected.", "bad_response") from e
    results = data.get("results") if isinstance(data, dict) else None
    if not isinstance(results, list):
        raise FoodApiError("Food search sent back something unexpected.", "bad_response")
    good = []
    for item in results:
        food = item.get("food") if isinstance(item, dict) else None
        if isinstance(food, dict) and isinstance(food.get("name"), str) and food["name"].strip() \
                and isinstance(food.get("nutrition") or {}, dict):
            good.append(item)
    return good
