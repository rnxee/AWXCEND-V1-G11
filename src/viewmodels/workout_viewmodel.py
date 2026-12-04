"""Workout state, validation, derived values, and commands.

This module intentionally imports no Flet code.  It can be exercised entirely
with a fake repository and is shared by the Train and Home views.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from data.workout_repository import RepositoryError as ApiError
from data.workout_repository import WorkoutRepository


@dataclass
class WorkoutState:
    """Everything the workout screens need to draw."""

    logs: list[dict] = field(default_factory=list)
    error: str | None = None
    message: str = ""
    offline: bool = False

    @property
    def pending_count(self) -> int:
        """Number of local rows that still need synchronization."""
        return sum(1 for row in self.logs if row.get("sync_status") != "synced" and row.get("local_id"))

    @property
    def total_count(self) -> int:
        """Total number of workout rows currently visible."""
        return len(self.logs)


@dataclass(frozen=True)
class WorkoutResult:
    """Result of a repository command, suitable for a thin Flet view."""

    ok: bool
    status: str = ""
    data: dict = field(default_factory=dict)
    message: str = ""


class WorkoutViewModel:
    """Rules and commands for manual workouts, independent of Flet controls."""

    def __init__(self, repository, exercises: Iterable[str], timed: Iterable[str],
                 now: Callable[[], datetime] | None = None):
        self.repository = repository
        self.exercises = set(exercises)
        self.timed = set(timed)
        self.now = now or (lambda: datetime.now(UTC))
        self.state = WorkoutState()

    def load(self, remote: list[dict] | None = None) -> WorkoutState:
        """Load server rows plus local pending rows into the observable state."""
        result = self.repository.list_logs(remote)
        self.state.logs = result.logs
        self.state.offline = result.offline
        self.state.error = result.error
        return self.state

    def prepare_log(self, exercise: str, sets: str | None, reps: str | None,
                    weight: str | None, unit: str, minutes: str | None,
                    seconds: str | None) -> tuple[dict | None, str | None]:
        """Validate the Train form and return a server-shaped payload."""
        if exercise not in self.exercises:
            return None, "Pick an exercise from the list."
        if exercise in self.timed:
            total, error = self._integer_pair(minutes, seconds, "duration")
            if error:
                return None, error
            if not 1 <= total <= 21600:
                return None, "Duration must be between 1 second and 6 hours."
            return {"exercise": exercise, "duration_seconds": total, "workout_source": "manual"}, None

        sets_value, error = self._integer(sets, "Sets")
        if error:
            return None, error
        reps_value, error = self._integer(reps, "Reps")
        if error:
            return None, error
        if not 1 <= sets_value <= 20:
            return None, "Sets must be 1-20."
        if not 1 <= reps_value <= 300:
            return None, "Reps must be 1-300."
        weight_value, error = self._weight(weight, unit)
        if error:
            return None, error
        return {"exercise": exercise, "sets": sets_value, "reps": reps_value,
                "weight_kg": weight_value, "workout_source": "manual"}, None

    def prepare_edit(self, workout: dict, sets: str | None, reps: str | None,
                     weight: str | None, seconds: str | None) -> tuple[dict | None, str | None]:
        """Validate the edit dialog and return only fields accepted by the server."""
        if workout.get("duration_seconds"):
            duration, error = self._integer(seconds, "Time")
            if error:
                return None, error
            if not 1 <= duration <= 21600:
                return None, "Time must be between 1 second and 6 hours."
            return {"duration_seconds": duration}, None
        sets_value, error = self._integer(sets, "Sets")
        if error:
            return None, error
        reps_value, error = self._integer(reps, "Reps")
        if error:
            return None, error
        if not 1 <= sets_value <= 20:
            return None, "Sets must be 1-20."
        if not 1 <= reps_value <= 300:
            return None, "Reps must be 1-300."
        weight_value, error = self._weight(weight, "kg")
        if error:
            return None, error
        return {"sets": sets_value, "reps": reps_value, "weight_kg": weight_value}, None

    def log(self, payload: dict) -> WorkoutResult:
        """Persist a validated workout and report whether it is local or synchronized."""
        try:
            status, response = self.repository.add(payload)
            self.state.message = ("Workout saved on this device. It will sync when the connection returns."
                                  if status == "local" else "Workout synchronized.")
            self.state.error = None
            return WorkoutResult(True, status, response, self.state.message)
        except (ApiError, OSError, ValueError) as exc:
            self.state.error = str(exc)
            return WorkoutResult(False, "error", message=str(exc))

    def edit(self, workout: dict, updates: dict) -> WorkoutResult:
        """Edit a workout through the repository."""
        try:
            status, response = self.repository.edit(workout, updates)
            self.state.error = None
            message = ("Workout updated on this device; it will sync when online."
                       if status == "local" else "Workout updated.")
            self.state.message = message
            return WorkoutResult(True, status, response, message)
        except (ApiError, OSError, ValueError) as exc:
            self.state.error = str(exc)
            return WorkoutResult(False, "error", message=str(exc))

    def delete(self, workout: dict) -> WorkoutResult:
        """Delete a workout through the repository."""
        try:
            status, response = self.repository.delete(workout)
            self.state.error = None
            message = "Local workout deleted." if status == "local" else \
                f"Workout deleted · −{response.get('xp_removed', 0)} XP"
            self.state.message = message
            return WorkoutResult(True, status, response, message)
        except (ApiError, OSError, ValueError) as exc:
            self.state.error = str(exc)
            return WorkoutResult(False, "error", message=str(exc))

    @staticmethod
    def can_delete(workout: dict, now: datetime | None = None) -> bool:
        """Mirror the server's 24-hour rule for hand-logged workouts."""
        if workout.get("sync_status") != "synced" and workout.get("local_id"):
            return True
        if workout.get("workout_source") != "manual" or not workout.get("id"):
            return False
        raw = workout.get("logged_at")
        if not raw:
            return False
        try:
            stamp = datetime.fromisoformat(str(raw))
            if stamp.tzinfo is None:
                stamp = stamp.replace(tzinfo=UTC)
            current = (now or datetime.now(UTC)).astimezone(UTC)
            return timedelta(0) <= current - stamp <= timedelta(hours=24)
        except (TypeError, ValueError):
            return False

    @staticmethod
    def _integer(value: str | None, label: str) -> tuple[int, str | None]:
        raw = str(value or "").strip()
        if not raw:
            return 0, f"{label} is required."
        try:
            return int(raw), None
        except ValueError:
            return 0, f"{label} must be a whole number."

    @classmethod
    def _integer_pair(cls, minutes: str | None, seconds: str | None,
                      label: str) -> tuple[int, str | None]:
        mins, error = cls._integer(minutes, "Minutes")
        if error:
            return 0, error
        secs, error = cls._integer(seconds, "Seconds")
        if error:
            return 0, error
        if mins < 0 or secs < 0 or secs >= 60:
            return 0, f"{label.title()} must use valid minutes and seconds."
        return mins * 60 + secs, None

    @staticmethod
    def _weight(value: str | None, unit: str) -> tuple[float | None, str | None]:
        raw = str(value or "").strip()
        if not raw:
            return None, None
        try:
            weight = float(raw)
        except ValueError:
            return None, "Weight must be a number."
        if unit == "lbs":
            weight = round(weight / 2.20462, 2)
        if not 0 <= weight <= 500:
            return None, "Weight must be 0-500 kg."
        return weight, None


def create_workout_viewmodel(app, exercises: dict, timed: Iterable[str]) -> "WorkoutViewModel":
    """Wire a WorkoutViewModel to the app's backend client and offline store."""
    repo = WorkoutRepository(app.api, getattr(app, "store", None),
                             sync=getattr(app, "sync_pending", None), refresh=getattr(app, "load_me", None))
    return WorkoutViewModel(repo, exercises=dict(exercises), timed=timed)
