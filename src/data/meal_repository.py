"""Meal logs: the only code that reads or writes them, on the server or in the offline store.

On the server, meals live in Supabase (`fitrack_logs`, linked to `users` and `foods` by foreign keys)
and are reached through Edge Functions, which check the user and the rules. Offline, they are kept in
the local offline store and synced later.
"""
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from api import ApiError

# The error the data layer raises when the server refuses or can't be reached. ViewModels catch this name,
# so they never import the backend client themselves.
RepositoryError = ApiError

NO_LOCAL_MEALS = "No meals are saved on this device yet. Connect to load your meal history."


@dataclass
class MealList:
    """Meals to show, whether they came from this device only, and why the server couldn't be used."""
    logs: list[dict] = field(default_factory=list)
    offline: bool = False
    error: str | None = None


class MealRepository:
    """`api` is the backend client; `store` is the offline store (None when it isn't available);
    `sync` sends meals saved offline to the server."""

    def __init__(self, api: Any, store: Any = None, sync: Callable[[], None] | None = None):
        self.api, self.store, self.sync = api, store, sync

    def _offline_ready(self) -> bool:
        """Offline saving needs a signed-in user and the offline store."""
        return bool(self.api.user_id and self.store is not None)

    def list_logs(self) -> MealList:
        """Recent meals: from the server, or from this device when the server can't be reached."""
        try:
            logs = self.api.call("get-meal-logs").get("logs", [])
        except ApiError as ex:
            if not self._offline_ready():
                return MealList(error=str(ex))
            local = self.store.list_meals()
            return MealList(local, offline=True) if local else MealList(error=f"{NO_LOCAL_MEALS} {ex}")
        if self._offline_ready():
            logs = self.store.merge_meals(logs)
        return MealList(logs)

    def add(self, body: dict) -> tuple[str, int | None]:
        """Log a meal. Returns ("online" | "synced" | "local", gold earned or None).
        Signed-in users save on the device first, so nothing is lost without internet."""
        if not self._offline_ready():
            res = self.api.call("log-meal", "POST", body)
            return "online", res.get("gold_awarded")
        local = self.store.add_meal(body)
        if self.sync:
            self.sync()
        current = next((m for m in self.store.list_meals() if m.get("local_id") == local["local_id"]), local)
        if current.get("sync_status") != "synced":
            return "local", None
        return "synced", current.get("gold_awarded")

    @staticmethod
    def _local_only(meal: dict) -> bool:
        """A meal saved on this device that the server doesn't have yet."""
        return meal.get("sync_status") != "synced" and bool(meal.get("local_id"))

    def edit(self, meal: dict, grams: float, period: str) -> str:
        """Change a meal's amount and meal period. Returns the message for the user."""
        if self._local_only(meal):
            if self.store is not None and self.store.edit_meal(meal["local_id"], grams, period):
                return "Meal updated on this device; it will sync when online."
            return "That meal is no longer on this device."
        self.api.call("edit-meal", "POST", {"meal_log_id": meal["id"], "weight_g": grams, "meal_period": period})
        return "Meal updated."

    def delete(self, meal: dict) -> str:
        """Delete a meal. Returns the message for the user."""
        if self._local_only(meal):
            if self.store is not None and self.store.delete_meal(meal["local_id"]):
                return "Local meal deleted."
            return "That meal is no longer on this device."
        self.api.call("delete-meal", "POST", {"meal_log_id": meal["id"]})
        return "Meal deleted."
