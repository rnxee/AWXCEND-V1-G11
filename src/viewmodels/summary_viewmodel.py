"""Summary (CCCS 106 R7): totals and 7-day trends computed from the player's stored workouts and meals.

Nothing here is stored: every number is derived from the logs each time the screen loads. No Flet code,
so the rules are tested without a window.
"""
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta

from data.meal_repository import MealRepository
from data.workout_repository import WorkoutRepository

DAYS = 7


@dataclass
class DayRow:
    """One day of the summary table."""
    day: date
    workouts: int = 0
    sets: int = 0
    volume_kg: float = 0.0
    calories: float = 0.0


@dataclass
class SummaryState:
    """What the Summary screen shows."""
    days: list[DayRow] = field(default_factory=list)
    top_exercises: list[tuple[str, int]] = field(default_factory=list)
    loading: bool = True
    offline: bool = False
    meals_error: str | None = None

    @property
    def total_workouts(self) -> int:
        """Workouts logged in the last 7 days."""
        return sum(d.workouts for d in self.days)

    @property
    def active_days(self) -> int:
        """Days in the last 7 with at least one workout."""
        return sum(1 for d in self.days if d.workouts)

    @property
    def total_volume_kg(self) -> float:
        """Kilograms lifted in the last 7 days (sets × reps × weight)."""
        return sum(d.volume_kg for d in self.days)

    @property
    def average_calories(self) -> float:
        """Average calories per day, over the days that have meals logged."""
        eaten = [d.calories for d in self.days if d.calories]
        return sum(eaten) / len(eaten) if eaten else 0.0


def local_day(iso: str | None) -> date | None:
    """The local calendar day of a server timestamp (one without a zone is UTC), or None if unreadable."""
    try:
        t = datetime.fromisoformat(iso or "")
    except ValueError:
        return None
    return (t if t.tzinfo else t.replace(tzinfo=UTC)).astimezone().date()


def volume_kg(workout: dict) -> float:
    """Sets × reps × weight for a weighted workout; 0 for bodyweight or timed ones."""
    try:
        return int(workout.get("sets") or 1) * int(workout.get("reps") or 0) * float(workout.get("weight_kg") or 0)
    except (TypeError, ValueError):
        return 0.0


def summarize(workouts: list[dict], meals: list[dict], today: date, days: int = DAYS) -> SummaryState:
    """Per-day rows for the `days` days ending today (oldest first) and the most logged exercises."""
    rows = {today - timedelta(days=n): DayRow(today - timedelta(days=n)) for n in range(days - 1, -1, -1)}
    counts: Counter[str] = Counter()
    for w in workouts:
        row = rows.get(local_day(w.get("logged_at")))
        if row is None:
            continue
        row.workouts += 1
        row.sets += int(w.get("sets") or 1)
        row.volume_kg += volume_kg(w)
        counts[w.get("exercise") or "other"] += 1
    for m in meals:
        row = rows.get(local_day(m.get("logged_at")))
        if row is not None:
            row.calories += float(m.get("calories") or 0)
    return SummaryState(days=list(rows.values()), top_exercises=counts.most_common(3), loading=False)


class SummaryViewModel:
    """Loads workouts and meals through their repositories and computes the summary."""

    def __init__(self, workouts: WorkoutRepository, meals: MealRepository, remote_workouts: Callable[[], list],
                 today: Callable[[], date] | None = None):
        self.workouts, self.meals, self.remote_workouts = workouts, meals, remote_workouts
        self.today = today or date.today
        self.state = SummaryState()

    def load(self) -> SummaryState:
        """Fetch the logs (blocking: the view runs it off the UI thread) and recompute the summary.
        Workouts come with the profile; if meals can't be loaded, the summary still shows workouts."""
        workouts = self.workouts.list_logs(self.remote_workouts()).logs
        meals = self.meals.list_logs()
        self.state = summarize(workouts, meals.logs, self.today())
        self.state.offline, self.state.meals_error = meals.offline, meals.error
        return self.state


def create_summary_viewmodel(app) -> SummaryViewModel:
    """Wire a SummaryViewModel to the app's backend client, offline store and signed-in profile."""
    store = getattr(app, "store", None)
    return SummaryViewModel(WorkoutRepository(app.api, store), MealRepository(app.api, store),
                            lambda: (app.me or {}).get("workouts", []))
