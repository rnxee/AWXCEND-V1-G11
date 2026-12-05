"""Summary ViewModel tests (CCCS 106 R7): every number is computed from the stored logs."""
from datetime import date, datetime, timedelta

from data.meal_repository import MealList
from data.workout_repository import WorkoutList
from viewmodels.summary_viewmodel import (
    SummaryViewModel,
    local_day,
    summarize,
    volume_kg,
)

TODAY = date(2026, 12, 4)


def at(day: date, hour: int = 12) -> str:
    """A local-time ISO timestamp on that day."""
    return datetime(day.year, day.month, day.day, hour).astimezone().isoformat()


def test_daily_totals_and_trends_come_from_the_logs():
    workouts = [
        {"exercise": "squat", "sets": 3, "reps": 5, "weight_kg": 100, "logged_at": at(TODAY)},
        {"exercise": "pushup", "sets": 2, "reps": 20, "logged_at": at(TODAY)},
        {"exercise": "squat", "sets": 5, "reps": 5, "weight_kg": 80, "logged_at": at(TODAY - timedelta(days=2))},
        {"exercise": "plank", "duration_seconds": 60, "logged_at": at(TODAY - timedelta(days=7))},  # 8 days ago
    ]
    meals = [{"calories": 600, "logged_at": at(TODAY)}, {"calories": 900.5, "logged_at": at(TODAY)},
             {"calories": 2000, "logged_at": at(TODAY - timedelta(days=1))}]
    s = summarize(workouts, meals, TODAY)

    assert [d.day for d in s.days] == [TODAY - timedelta(days=n) for n in range(6, -1, -1)]  # oldest first
    today = s.days[-1]
    assert (today.workouts, today.sets, today.volume_kg, today.calories) == (2, 5, 1500, 1500.5)
    assert s.days[-3].volume_kg == 2000
    assert s.total_workouts == 3  # the plank is outside the 7 days
    assert s.active_days == 2
    assert s.total_volume_kg == 3500
    assert s.average_calories == (1500.5 + 2000) / 2  # only days with meals count
    assert s.top_exercises == [("squat", 2), ("pushup", 1)]


def test_empty_and_damaged_rows_do_not_break_the_summary():
    s = summarize([{"exercise": "squat", "logged_at": "not a date"}, {"logged_at": None}],
                  [{"calories": None, "logged_at": at(TODAY)}], TODAY)
    assert s.total_workouts == 0 and s.average_calories == 0 and s.top_exercises == []
    assert volume_kg({"sets": "x", "reps": 5, "weight_kg": 10}) == 0
    assert local_day("2026-12-04T03:00:00") is not None  # a timestamp without a zone is read as UTC


class FakeWorkouts:
    def list_logs(self, remote=None):
        return WorkoutList(list(remote or []))


class FakeMeals:
    def __init__(self, result):
        self.result = result

    def list_logs(self):
        return self.result


def test_viewmodel_keeps_workouts_when_meals_fail():
    workouts = [{"exercise": "squat", "sets": 1, "reps": 1, "logged_at": at(TODAY)}]
    vm = SummaryViewModel(FakeWorkouts(), FakeMeals(MealList(error="No internet connection.")),
                          lambda: workouts, today=lambda: TODAY)
    state = vm.load()
    assert state.total_workouts == 1 and not state.loading
    assert state.meals_error == "No internet connection."


def test_viewmodel_marks_offline_meals():
    vm = SummaryViewModel(FakeWorkouts(), FakeMeals(MealList([{"calories": 300, "logged_at": at(TODAY)}], offline=True)),
                          list, today=lambda: TODAY)
    state = vm.load()
    assert state.offline and state.days[-1].calories == 300
