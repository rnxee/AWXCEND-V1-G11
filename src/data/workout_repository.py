"""Workout persistence through the backend client and the offline store.

The view and ViewModel never decide whether a workout belongs in the local queue
or should be sent to Supabase.  This repository owns that boundary and keeps the
existing Edge Function API as the server-side authority for rewards and rules.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from api import ApiError

# The error callers of the data layer catch, so ViewModels never import the backend client.
RepositoryError = ApiError


@dataclass
class WorkoutList:
    """Workout rows available to the current account and any load error."""

    logs: list[dict] = field(default_factory=list)
    offline: bool = False
    error: str | None = None


class WorkoutRepository:
    """Persist workouts online or through the account-scoped offline queue."""

    def __init__(self, api: Any, store: Any = None, sync: Callable[[], Any] | None = None,
                 refresh: Callable[[], Any] | None = None):
        self.api, self.store, self.sync, self.refresh = api, store, sync, refresh

    def _offline_ready(self) -> bool:
        """Return whether this account can use durable local workout storage."""
        return bool(self.api.user_id and self.store is not None)

    def list_logs(self, remote: list[dict] | None = None) -> WorkoutList:
        """Merge the server profile's workouts with local pending records."""
        rows = list(remote or [])
        if self._offline_ready():
            rows = self.store.merge_workouts(rows)
        return WorkoutList(rows, offline=False)

    def add(self, body: dict) -> tuple[str, dict]:
        """Save a workout locally first for signed-in users, then attempt sync."""
        if not self._offline_ready():
            return "online", self.api.call("log-workout", "POST", body) or {}
        local = self.store.add_workout(body)
        if self.sync:
            self.sync()
        current = next((w for w in self.store.list_workouts()
                        if w.get("local_id") == local["local_id"]), local)
        return ("synced" if current.get("sync_status") == "synced" else "local"), current

    def edit(self, workout: dict, updates: dict) -> tuple[str, dict]:
        """Edit a pending local workout or ask the server to perform its transaction."""
        if self._local_only(workout):
            updated = self.store.edit_workout(workout["local_id"], updates)
            if not updated:
                raise ApiError("That workout is no longer on this device.")
            return "local", updated
        result = self.api.call("edit-workout", "POST", {"workout_log_id": workout["id"], **updates}) or {}
        if self.refresh:
            self.refresh()
        return "online", result

    def delete(self, workout: dict) -> tuple[str, dict]:
        """Delete a pending local workout or ask the server to undo its rewards."""
        if self._local_only(workout):
            if not self.store.delete_workout(workout["local_id"]):
                raise ApiError("That workout is no longer on this device.")
            return "local", {}
        result = self.api.call("delete-workout", "POST", {"workout_log_id": workout["id"]}) or {}
        if self.refresh:
            self.refresh()
        return "online", result

    @staticmethod
    def _local_only(workout: dict) -> bool:
        """Return whether the row exists only in the local pending queue."""
        return workout.get("sync_status") != "synced" and bool(workout.get("local_id"))
