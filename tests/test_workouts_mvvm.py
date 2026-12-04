"""Workout ViewModel and repository tests without opening a Flet window."""

from datetime import UTC, datetime, timedelta

from data.workout_repository import WorkoutRepository
from viewmodels.workout_viewmodel import WorkoutViewModel


class FakeApi:
    def __init__(self, user_id=None, response=None):
        self.user_id = user_id
        self.response = response or {"xp_earned": 12}
        self.calls = []

    def call(self, name, method="GET", body=None):
        self.calls.append((name, method, body))
        return self.response


class FakeStore:
    def __init__(self):
        self.rows = []
        self.added = []

    def add_workout(self, body):
        row = {**body, "local_id": "local-1", "id": "local-1", "sync_status": "pending"}
        self.rows.append(row)
        self.added.append(body)
        return row

    def list_workouts(self):
        return list(self.rows)

    def merge_workouts(self, remote):
        return list(remote) + [row for row in self.rows if row not in remote]

    def edit_workout(self, local_id, updates):
        row = next((row for row in self.rows if row["local_id"] == local_id), None)
        if row:
            row.update(updates)
        return row

    def delete_workout(self, local_id):
        before = len(self.rows)
        self.rows = [row for row in self.rows if row["local_id"] != local_id]
        return len(self.rows) != before


def make_vm(repo=None):
    repo = repo or WorkoutRepository(FakeApi(), FakeStore())
    return WorkoutViewModel(repo, {"squat", "plank"}, {"plank"},
                            now=lambda: datetime(2026, 12, 4, 12, tzinfo=UTC))


def test_prepare_log_validates_reps_and_converts_pounds():
    vm = make_vm()
    payload, error = vm.prepare_log("squat", "3", "10", "220.462", "lbs", "", "")
    assert error is None
    assert payload == {"exercise": "squat", "sets": 3, "reps": 10,
                       "weight_kg": 100.0, "workout_source": "manual"}


def test_prepare_log_rejects_invalid_duration_and_unknown_exercise():
    vm = make_vm()
    assert vm.prepare_log("unknown", "", "", "", "kg", "", "")[1]
    assert vm.prepare_log("plank", "", "", "", "kg", "2", "60")[1]
    assert vm.prepare_log("plank", "", "", "", "kg", "0", "30")[0] == {
        "exercise": "plank", "duration_seconds": 30, "workout_source": "manual"}


def test_online_repository_logs_through_edge_function():
    api = FakeApi(response={"xp_earned": 20})
    vm = WorkoutViewModel(WorkoutRepository(api), {"squat"}, set())
    result = vm.log({"exercise": "squat", "sets": 3, "reps": 5, "workout_source": "manual"})
    assert result.ok and result.status == "online"
    assert api.calls == [("log-workout", "POST", {
        "exercise": "squat", "sets": 3, "reps": 5, "workout_source": "manual"})]


def test_signed_in_repository_saves_before_sync_and_can_edit_or_delete_local():
    api = FakeApi(user_id="u1")
    store = FakeStore()
    repo = WorkoutRepository(api, store)
    vm = WorkoutViewModel(repo, {"squat"}, set())
    result = vm.log({"exercise": "squat", "sets": 3, "reps": 5, "workout_source": "manual"})
    assert result.ok and result.status == "local" and not api.calls
    row = store.rows[0]
    assert vm.edit(row, {"reps": 8}).message.startswith("Workout updated on this device")
    assert vm.delete(row).message == "Local workout deleted."


def test_workout_state_derives_pending_and_total_counts():
    vm = make_vm()
    vm.state.logs = [{"local_id": "a", "sync_status": "pending"}, {"id": "b", "sync_status": "synced"}]
    assert vm.state.pending_count == 1 and vm.state.total_count == 2


def test_can_delete_only_recent_manual_or_pending_workouts():
    now = datetime(2026, 12, 4, 12, tzinfo=UTC)
    recent = {"id": "w1", "workout_source": "manual", "logged_at": "2026-12-04T02:00:00+00:00"}
    old = {**recent, "logged_at": (now - timedelta(hours=25)).isoformat()}
    assert WorkoutViewModel.can_delete(recent, now)
    assert not WorkoutViewModel.can_delete(old, now)
    assert WorkoutViewModel.can_delete({"local_id": "local-1", "sync_status": "pending"}, now)
