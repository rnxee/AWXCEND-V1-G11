# Design pattern cards

Source of Part II §4 of the Capstone Manuscript. Class diagrams: Mermaid sources in this folder (`observer.mmd`, `adapter.mmd`, `strategy.mmd`), rendered to `docs/manuscript/figures/`. Layer diagram: `layers.mmd`. White-box control flow graph of `WorkoutViewModel.prepare_log`: `cfg_prepare_log.mmd`.

## Pattern card 1: Observer (GoF, behavioral)

| Field | Content |
|---|---|
| Intent | Let an object notify the objects that depend on it when its state changes, without knowing who they are. |
| Problem in AWXCEND | The meals ViewModel must update the Food screen after every search, log, edit and delete, but it must not import Flet, so that it can be tested without a window (NFR-13, ADR-001). |
| Participants in the code | Subject: MealViewModel (src/viewmodels/meal_viewmodel.py), with subscribe(observer) and _changed(). Observer: the redraw callback that views/food.py registers. State: MealState. |
| How it works | The view calls vm.subscribe(redraw) once. Each command (log_meal, edit_meal, delete_meal, load, search) changes vm.state and calls _changed(), which calls every registered observer; the view then redraws from vm.state. |
| Cost and trade-off | One more indirection to follow when debugging (the redraw is not called directly). Observers are never unsubscribed, which is safe only because a ViewModel lives as long as its screen. |
| Requirements | FR-08 to FR-11, NFR-13 |
| Verified by | tests/test_meals_mvvm.py::test_observers_hear_every_change; every meals ViewModel test runs without Flet |

Diagram: observer.mmd

## Pattern card 2: Adapter (GoF, structural)

| Field | Content |
|---|---|
| Intent | Convert the interface of a class into the interface the client expects. |
| Problem in AWXCEND | The ViewModel needs one simple call, search(query), that returns a list of foods or raises one error type. The HTTP library (httpx) instead gives responses with status codes and raises several exception types, and an expired session needs a refresh and a retry. |
| Participants in the code | Client: MealViewModel. Adapter: FoodApiClient (src/services/food_api.py). Adaptee: httpx.AsyncClient and the search-food Edge Function. Helpers: parse_results() and FoodApiError(kind). |
| How it works | search(query) sends the GET request with the session token, refreshes the session once on HTTP 401, turns timeouts into FoodApiError("timeout"), connection errors into "offline" and other errors into "http", and turns the JSON into food dictionaries, skipping malformed items. |
| Cost and trade-off | An extra class to maintain. The three error kinds are coarse: the ViewModel cannot tell a 500 from a 503, which is acceptable because the user sees the same message. |
| Requirements | FR-08, NFR-01, NFR-02 |
| Verified by | TC-49 (test_no_internet_and_timeouts), test_api_failures_become_friendly_errors, test_an_expired_session_is_refreshed_once (tests/test_meals_mvvm.py), using a fake network transport |

Diagram: adapter.mmd

## Pattern card 3: Strategy (GoF, behavioral)

| Field | Content |
|---|---|
| Intent | Define a family of algorithms, put each one behind the same interface, and let the client choose one at run time. |
| Problem in AWXCEND | Camera rep counting (FR-12) uses the same counting rules for every exercise (start position, depth, timing), but each exercise is measured differently: push-ups and curls by the elbow angle, squats by the knee angle, lunges by the front knee. Without a pattern, RepCounter would need an if/else per exercise. |
| Participants in the code | Context: RepCounter (src/pose/counters.py). Each Exercise in EXERCISES holds its strategy in the measure field. Concrete strategies: the functions _pushup, _squat, _lunge and _curl, which all take the landmarks and return a Reading. |
| How it works | RepCounter(key) looks up EXERCISES[key] and calls ex.measure(landmarks) on every frame; the counting state machine is the same for all exercises. A new exercise needs only a new measure function and an Exercise entry. |
| Cost and trade-off | The strategies are plain Python functions, so the shared interface is only a type (Callable) and is not checked by a base class. Each exercise needs its own thresholds, tuned from recorded sessions. |
| Requirements | FR-12 |
| Verified by | TC-24, TC-25 (tests/test_counters.py), TC-26 (tests/test_replay.py, real recorded sets) |

Diagram: strategy.mmd
