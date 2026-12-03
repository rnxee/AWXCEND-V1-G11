"""Meals and food search, layer by layer, without opening a window (CCCS 106 R4, R6, R10).

ViewModel rules and validation, the meal repository against a fake server, the food API client with
httpx.MockTransport (no real network), and the SQLite food cache on a temporary file.
"""
import asyncio
import json
import sqlite3
from datetime import UTC, datetime

import httpx
import pytest

from api import Api, ApiError
from data.food_cache import FoodCache
from data.meal_repository import NO_LOCAL_MEALS, MealRepository
from services.food_api import FoodApiClient, FoodApiError
from viewmodels.meal_viewmodel import (
    MealViewModel,
    default_period,
    meal_details,
    portion,
    validate_grams,
)

RICE = {"food": {"name": "Rice, cooked", "food_id": "f1", "nutrition": {"calories": 130, "protein": 2.7,
                                                                         "carbs": 28, "fat": 0.3}}}
NOON = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)


# ---- validation and pure rules ------------------------------------------------------------------
@pytest.mark.parametrize("text, grams, error", [
    ("150", 150.0, None),
    (" 2.5 ", 2.5, None),
    ("", None, "Enter an amount in grams."),
    ("abc", None, "Amount must be a number, like 150."),
    ("0", None, "Amount must be between 1 and 5000 g."),
    ("5000.5", None, "Amount must be between 1 and 5000 g."),
])
def test_amount_validation(text, grams, error):
    assert validate_grams(text) == (grams, error)


def test_portion_and_meal_period_rules():
    assert portion({"calories": 130, "protein": 2.7}, 200)["calories"] == 260
    assert portion({"calories": 130, "protein": 2.7}, 200)["protein"] == 5.4
    assert [default_period(h) for h in (7, 12, 19, 22)] == ["Breakfast", "Lunch", "Dinner", "Snack"]
    assert meal_details({"meal_period": "Lunch", "weight_g": 200, "sync_status": "pending"}) == \
        "Lunch · 200 g · saved locally · pending sync"


# ---- fakes ---------------------------------------------------------------------------------------
class FakeRepo:
    """Records what the ViewModel asked the repository to do."""

    def __init__(self, logs=(), add_result=("online", 5)):
        self.logs, self.add_result, self.added, self.edited, self.deleted = list(logs), add_result, [], [], []

    def list_logs(self):
        from data.meal_repository import MealList
        return MealList(list(self.logs))

    def add(self, body):
        self.added.append(body)
        return self.add_result

    def edit(self, meal, grams, period):
        self.edited.append((meal["id"], grams, period))
        return "Meal updated."

    def delete(self, meal):
        self.deleted.append(meal["id"])
        return "Meal deleted."


class FakeFoodApi:
    """Answers with `results`, or raises `error`."""

    def __init__(self, results=None, error=None):
        self.results, self.error, self.queries = results or [], error, []

    async def search(self, query):
        self.queries.append(query)
        if self.error:
            raise self.error
        return self.results


def make_vm(tmp_path, repo=None, api=None):
    return MealViewModel(repo or FakeRepo(), api or FakeFoodApi([RICE]),
                         lambda: FoodCache(tmp_path / "food_cache.db"), now=lambda: NOON)


# ---- ViewModel -----------------------------------------------------------------------------------
def test_today_totals_are_derived_from_todays_logs_only(tmp_path):
    repo = FakeRepo(logs=[{"calories": 260, "protein": 5, "carbs": 56, "fat": 1, "logged_at": "2026-12-03T03:00:00+00:00"},
                          {"calories": 900, "protein": 40, "carbs": 80, "fat": 30, "logged_at": "2026-11-30T03:00:00+00:00"}])
    vm = make_vm(tmp_path, repo)
    vm.load()
    assert vm.today_totals == {"calories": 260, "protein": 5, "carbs": 56, "fat": 1}
    assert vm.state.loading is False


def test_an_invalid_amount_never_reaches_the_repository(tmp_path):
    repo = FakeRepo()
    vm = make_vm(tmp_path, repo)
    assert vm.log_meal(RICE, "", "Lunch") == (False, "Enter an amount in grams.")
    assert vm.log_meal(RICE, "100", "Brunch")[0] is False
    assert repo.added == []


def test_logging_a_meal_sends_the_portion_and_reports_gold(tmp_path):
    repo = FakeRepo(add_result=("online", 5))
    vm = make_vm(tmp_path, repo)
    ok, message = vm.log_meal(RICE, "200", "Lunch")
    assert ok and message == "Logged Rice, cooked · +5 gold"
    body = repo.added[0]
    assert (body["weight_g"], body["calories"], body["meal_period"], body["food_id"]) == (200.0, 260.0, "Lunch", "f1")


def test_a_meal_saved_offline_says_so(tmp_path):
    vm = make_vm(tmp_path, FakeRepo(add_result=("local", None)))
    assert vm.log_meal(RICE, "100", "Dinner") == (True, "Meal saved on this device. It will sync when the connection returns.")


def test_observers_hear_every_change(tmp_path):
    vm = make_vm(tmp_path)
    heard = []
    vm.subscribe(lambda: heard.append(vm.state.search_status))
    asyncio.run(vm.search("rice"))
    assert heard == ["loading", "ok"]


def test_a_good_search_is_cached_and_a_failed_one_shows_the_cache_with_its_age(tmp_path):
    vm = make_vm(tmp_path, api=FakeFoodApi([RICE]))
    asyncio.run(vm.search("Rice"))
    assert vm.state.search_status == "ok" and vm.state.results == [RICE]

    vm.food_api = FakeFoodApi(error=FoodApiError("No internet connection.", "offline"))
    asyncio.run(vm.search("  rice "))       # same query, typed differently
    assert vm.state.search_status == "cached" and vm.state.results == [RICE]
    assert vm.state.last_updated is not None
    assert vm.state.search_message == "No internet connection. Showing saved results."


def test_a_failed_search_with_nothing_saved_explains_both(tmp_path):
    vm = make_vm(tmp_path, api=FakeFoodApi(error=FoodApiError("Food search took too long.", "timeout")))
    asyncio.run(vm.search("adobo"))
    assert vm.state.search_status == "error" and vm.state.results == []
    assert vm.state.search_message == "Food search took too long. There are no saved results for “adobo” yet."


def test_too_short_a_search_is_refused_without_calling_the_api(tmp_path):
    api = FakeFoodApi([RICE])
    vm = make_vm(tmp_path, api=api)
    asyncio.run(vm.search(" a "))
    assert api.queries == [] and vm.state.search_message == "Type at least 2 letters to search."


# ---- food API client (fake transport, no network) -------------------------------------------------
def client(handler):
    refreshed = []
    c = FoodApiClient("https://example.supabase.co", "pub", lambda: "token", lambda: refreshed.append(1),
                      transport=httpx.MockTransport(handler))
    return c, refreshed


def test_api_sends_the_users_query_with_the_session_and_parses_results():
    seen = []

    def handler(req):
        seen.append((req.url.params["query"], req.headers["authorization"]))
        return httpx.Response(200, json={"results": [RICE, {"food": {"name": ""}}, {"food": "bad"},
                                                    {"food": {"name": "Odd", "nutrition": "lots"}}]})
    c, _ = client(handler)
    assert asyncio.run(c.search(" rice ")) == [RICE]            # the three malformed foods are skipped
    assert seen == [("rice", "Bearer token")]


@pytest.mark.parametrize("handler, kind", [
    (lambda req: httpx.Response(500, json={"error": "boom"}), "http"),
    (lambda req: httpx.Response(200, text="<html>oops</html>"), "bad_response"),
    (lambda req: httpx.Response(200, json={"foods": []}), "bad_response"),
])
def test_api_failures_become_friendly_errors(handler, kind):
    c, _ = client(handler)
    with pytest.raises(FoodApiError) as err:
        asyncio.run(c.search("rice"))
    assert err.value.kind == kind and "Traceback" not in err.value.message


@pytest.mark.parametrize("exc, kind", [(httpx.ConnectError, "offline"), (httpx.ReadTimeout, "timeout")])
def test_no_internet_and_timeouts(exc, kind):
    def handler(req):
        raise exc("down", request=req)
    c, _ = client(handler)
    with pytest.raises(FoodApiError) as err:
        asyncio.run(c.search("rice"))
    assert err.value.kind == kind


def test_an_expired_session_is_refreshed_once():
    calls = []

    def handler(req):
        calls.append(1)
        return httpx.Response(401, json={"msg": "expired"}) if len(calls) == 1 else httpx.Response(200, json={"results": [RICE]})
    c, refreshed = client(handler)
    assert asyncio.run(c.search("rice")) == [RICE] and refreshed == [1] and len(calls) == 2


# ---- SQLite food cache ---------------------------------------------------------------------------
def test_cache_keeps_the_newest_answer_per_query(tmp_path):
    cache = FoodCache(tmp_path / "c.db")
    assert cache.get("rice") is None
    cache.put("Rice", [RICE], datetime(2026, 12, 1, tzinfo=UTC))
    cache.put(" rice ", [RICE, RICE], datetime(2026, 12, 2, tzinfo=UTC))
    results, fetched = cache.get("RICE")
    assert len(results) == 2 and fetched == datetime(2026, 12, 2, tzinfo=UTC)


def test_a_damaged_cache_row_is_ignored(tmp_path):
    cache = FoodCache(tmp_path / "c.db")
    db = sqlite3.connect(tmp_path / "c.db")
    with db:
        db.execute("INSERT INTO food_search_cache VALUES (?, ?, ?)", ("rice", "not json", "not a date"))
    db.close()
    assert cache.get("rice") is None


def test_cache_queries_are_parameterized(tmp_path):
    cache = FoodCache(tmp_path / "c.db")
    cache.put("x'); DROP TABLE food_search_cache; --", [RICE])
    assert cache.get("x'); DROP TABLE food_search_cache; --") is not None   # stored as text, table intact


# ---- meal repository (fake server) ---------------------------------------------------------------
def api_with(handler, signed_in=False):
    api = Api("https://example.supabase.co", "pub", transport=httpx.MockTransport(handler))
    if signed_in:
        api.set_session({"access_token": "t", "refresh_token": "r", "user": {"id": "u1"}})
    return api


class FakeStore:
    def __init__(self, meals=()):
        self.meals = [dict(m) for m in meals]

    def list_meals(self):
        return list(self.meals)

    def merge_meals(self, server):
        return server + [m for m in self.meals if m.get("sync_status") != "synced"]

    def add_meal(self, body):
        meal = {**body, "local_id": "L1", "sync_status": "pending"}
        self.meals.append(meal)
        return meal

    def edit_meal(self, local_id, grams, period):
        return any(m["local_id"] == local_id for m in self.meals)

    def delete_meal(self, local_id):
        return any(m["local_id"] == local_id for m in self.meals)


def test_repository_reads_the_server_and_falls_back_to_this_device():
    online = MealRepository(api_with(lambda req: httpx.Response(200, json={"logs": [{"id": "m1"}]})))
    assert online.list_logs().logs == [{"id": "m1"}]

    def down(req):
        raise httpx.ConnectError("down", request=req)
    offline = MealRepository(api_with(down, signed_in=True), FakeStore([{"local_id": "L9", "sync_status": "pending"}]))
    result = offline.list_logs()
    assert result.offline and result.logs[0]["local_id"] == "L9"
    assert NO_LOCAL_MEALS in MealRepository(api_with(down, signed_in=True), FakeStore()).list_logs().error


def test_repository_edits_and_deletes_on_the_server_or_on_this_device():
    sent = []

    def handler(req):
        sent.append((req.url.path.rsplit("/", 1)[-1], json.loads(req.content)))
        return httpx.Response(200, json={"success": True})
    repo = MealRepository(api_with(handler, signed_in=True), FakeStore([{"local_id": "L1", "sync_status": "pending"}]))
    assert repo.edit({"id": "m1", "sync_status": "synced"}, 300.0, "Lunch") == "Meal updated."
    assert repo.delete({"id": "m1", "sync_status": "synced"}) == "Meal deleted."
    assert repo.edit({"local_id": "L1", "sync_status": "pending"}, 50.0, "Snack") == \
        "Meal updated on this device; it will sync when online."
    assert sent == [("edit-meal", {"meal_log_id": "m1", "weight_g": 300.0, "meal_period": "Lunch"}),
                    ("delete-meal", {"meal_log_id": "m1"})]


def test_a_server_refusal_reaches_the_user_as_a_message(tmp_path):
    class Refusing(FakeRepo):
        def delete(self, meal):
            raise ApiError("Meal not found.", 404)
    vm = make_vm(tmp_path, Refusing())
    assert vm.delete_meal({"id": "m1"}) == (False, "Meal not found.")


def test_repository_logs_online_without_a_session_and_on_the_device_when_signed_in():
    sent = []

    def handler(req):
        sent.append(req.url.path.rsplit("/", 1)[-1])
        return httpx.Response(200, json={"gold_awarded": 5})
    assert MealRepository(api_with(handler)).add({"food_name": "Rice"}) == ("online", 5)
    assert sent == ["log-meal"]

    store = FakeStore()
    synced = []
    repo = MealRepository(api_with(handler, signed_in=True), store, sync=lambda: synced.append(1))
    assert repo.add({"food_name": "Rice"}) == ("local", None)          # saved first, then a sync attempt
    assert synced == [1] and store.meals[0]["sync_status"] == "pending"

    store.meals[0].update(sync_status="synced", gold_awarded=7)        # the sync went through
    store.add_meal = lambda body: store.meals[0]
    assert repo.add({"food_name": "Rice"}) == ("synced", 7)


def test_a_local_meal_that_disappeared_says_so():
    repo = MealRepository(api_with(lambda req: httpx.Response(200, json={})), FakeStore())
    gone = {"local_id": "L404", "sync_status": "pending"}
    assert repo.edit(gone, 10.0, "Snack") == repo.delete(gone) == "That meal is no longer on this device."
