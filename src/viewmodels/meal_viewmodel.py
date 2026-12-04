"""Meals and food search: the state, the rules and the commands behind the Food screen (MVVM).

No Flet here, so every rule is tested without opening a window. The view draws `state` and calls the
commands; the ViewModel talks to the meal repository, the food API client and the food cache.
"""
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime

from data.food_cache import FoodCache
from data.meal_repository import MealRepository
from data.meal_repository import RepositoryError as ApiError
from data.paths import data_dir
from services.food_api import FoodApiClient, FoodApiError

PERIODS = ["Breakfast", "Lunch", "Dinner", "Snack"]
MACROS = ("calories", "protein", "carbs", "fat", "fiber", "sugar")
MIN_GRAMS, MAX_GRAMS = 1, 5000
SYNC_LABELS = {"pending": "saved locally · pending sync", "failed": "saved locally · sync failed",
               "synced": "synchronized"}


@dataclass
class MealState:
    """Everything the Food screen shows. The view only reads it."""
    logs: list[dict] = field(default_factory=list)
    loading: bool = True
    offline: bool = False
    logs_error: str | None = None
    query: str = ""
    results: list[dict] = field(default_factory=list)
    search_status: str = "idle"          # idle | loading | ok | cached | empty | error
    search_message: str = ""
    last_updated: datetime | None = None  # when cached results were fetched (API5)


def default_period(hour: int) -> str:
    """The meal most people are eating at this hour."""
    return "Breakfast" if hour < 10 else "Lunch" if hour < 15 else "Dinner" if hour < 21 else "Snack"


def portion(per_100g: dict, grams: float) -> dict:
    """Nutrition of `grams` of a food whose values are given per 100 g."""
    return {k: round((per_100g.get(k) or 0) * grams / 100, 1) for k in MACROS}


def validate_grams(text: str | None) -> tuple[float | None, str | None]:
    """An amount typed by the user: (grams, None) when valid, else (None, a message for the field)."""
    raw = (text or "").strip()
    if not raw:
        return None, "Enter an amount in grams."
    try:
        grams = float(raw)
    except ValueError:
        return None, "Amount must be a number, like 150."
    if not MIN_GRAMS <= grams <= MAX_GRAMS:
        return None, f"Amount must be between {MIN_GRAMS} and {MAX_GRAMS} g."
    return grams, None


def meal_details(meal: dict) -> str:
    """The small line under a meal's name: period, amount and its sync state."""
    base = f"{meal.get('meal_period', '')} · {float(meal.get('weight_g') or 0):g} g"
    return " · ".join(x for x in (base, SYNC_LABELS.get(meal.get("sync_status"), "")) if x)


class MealViewModel:
    """State and commands for meals and food search. Observers are told after every change."""

    def __init__(self, repo, food_api, food_cache: Callable, now: Callable[[], datetime] | None = None):
        """`food_cache` is a function returning the cache, so the cache file is only opened when needed."""
        self.repo, self.food_api, self._cache_factory, self._cache = repo, food_api, food_cache, None
        self.now = now or (lambda: datetime.now().astimezone())
        self.state = MealState()
        self._observers: list[Callable[[], None]] = []

    # ---- observing -------------------------------------------------------------------------
    def subscribe(self, observer: Callable[[], None]) -> None:
        """Call `observer` after every state change (the view redraws there)."""
        self._observers.append(observer)

    def _changed(self) -> None:
        for observer in self._observers:
            observer()

    def _food_cache(self):
        if self._cache is None:
            self._cache = self._cache_factory()
        return self._cache

    # ---- derived state ---------------------------------------------------------------------
    def is_today(self, iso: str) -> bool:
        """Whether a server timestamp falls on today's date in the user's time zone."""
        try:
            return datetime.fromisoformat(iso).astimezone().date() == self.now().date()
        except (ValueError, TypeError):
            return False

    @property
    def today_totals(self) -> dict[str, float]:
        """Calories and macros eaten today, computed from the logs (never stored twice)."""
        today = [m for m in self.state.logs if self.is_today(m.get("logged_at", ""))]
        return {k: sum(float(m.get(k) or 0) for m in today) for k in ("calories", "protein", "carbs", "fat")}

    def suggested_period(self) -> str:
        """The meal period to preselect for a new log."""
        return default_period(self.now().hour)

    # ---- commands --------------------------------------------------------------------------
    def load(self) -> None:
        """Load recent meals (blocking: the view runs it off the UI thread)."""
        result = self.repo.list_logs()
        self.state.logs, self.state.offline, self.state.logs_error = result.logs, result.offline, result.error
        self.state.loading = False
        self._changed()

    async def search(self, query: str) -> None:
        """Search foods through the API; on failure fall back to the last good answer, labelled with its age."""
        q = query.strip()
        if len(q) < 2:
            self.state.search_status, self.state.search_message = "error", "Type at least 2 letters to search."
            self._changed()
            return
        s = self.state
        s.query, s.search_status, s.search_message, s.last_updated = q, "loading", "", None
        self._changed()
        try:
            results = await self.food_api.search(q)
        except FoodApiError as err:
            cached = self._food_cache().get(q)
            if cached:
                s.results, s.last_updated = cached
                s.search_status, s.search_message = "cached", f"{err.message} Showing saved results."
            else:
                s.results, s.search_status = [], "error"
                s.search_message = f"{err.message} There are no saved results for “{q}” yet."
            self._changed()
            return
        self._food_cache().put(q, results)
        s.results = results
        s.search_status = "ok" if results else "empty"
        s.search_message = "" if results else f"No foods found for “{q}”."
        self._changed()

    def build_log(self, item: dict, grams: float, period: str, serving_label: str | None) -> dict:
        """The log-meal request for `grams` of a search result."""
        food = item["food"]
        per100 = food.get("nutrition") or {}
        body = {"logged_method": "manual_scale", "food_name": food["name"][:200], "meal_period": period,
                "weight_g": grams, **portion(per100, grams),
                "nutrition_snapshot": {"food": food, "per_100g": per100, "serving_label": serving_label}}
        if food.get("food_id"):
            body["food_id"] = food["food_id"]
        elif food.get("usda_fdc_id"):
            body["usda_fdc_id"] = int(food["usda_fdc_id"])
        if serving_label:
            body["serving_label"] = serving_label
        return body

    def log_meal(self, item: dict, grams_text: str, period: str, serving_label: str | None = None) -> tuple[bool, str]:
        """Validate and log a meal. Returns (ok, message for the user)."""
        grams, error = validate_grams(grams_text)
        if error:
            return False, error
        if period not in PERIODS:
            return False, "Choose a meal: Breakfast, Lunch, Dinner or Snack."
        body = self.build_log(item, grams, period, serving_label)
        try:
            where, gold = self.repo.add(body)
        except ApiError as ex:
            return False, str(ex)
        self.load()
        if where == "local":
            return True, "Meal saved on this device. It will sync when the connection returns."
        bonus = f" · +{gold} gold" if gold else ""
        return True, f"Logged {body['food_name']}{bonus}" + (" · synced" if where == "synced" else "")

    def edit_meal(self, meal: dict, grams_text: str, period: str) -> tuple[bool, str]:
        """Change a meal's amount and period. Returns (ok, message)."""
        grams, error = validate_grams(grams_text)
        if error:
            return False, error
        try:
            message = self.repo.edit(meal, grams, period)
        except ApiError as ex:
            self.load()
            return False, str(ex)
        self.load()
        return True, message

    def delete_meal(self, meal: dict) -> tuple[bool, str]:
        """Delete a meal. Returns (ok, message)."""
        try:
            message = self.repo.delete(meal)
        except ApiError as ex:
            self.load()
            return False, str(ex)
        self.load()
        return True, message


def create_meal_viewmodel(app) -> "MealViewModel":
    """Wire a MealViewModel to the app's backend client, offline store and the local food cache."""
    repo = MealRepository(app.api, getattr(app, "store", None), getattr(app, "sync_pending", None))
    return MealViewModel(repo, FoodApiClient.for_api(app.api), lambda: FoodCache(data_dir() / "food_cache.db"))
