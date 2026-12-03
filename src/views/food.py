"""Food tab: today's totals, food search (API option), logging a portion, and recent meals.

A thin view (MVVM): it draws MealViewModel's state and forwards user actions to its commands. The
rules (validation, totals, the API fallback to the cache) live in viewmodels/meal_viewmodel.py.
"""
import flet as ft

import ui
from data.food_cache import FoodCache
from data.meal_repository import MealRepository
from data.paths import data_dir
from services.food_api import FoodApiClient
from viewmodels.meal_viewmodel import (
    PERIODS,
    MealViewModel,
    meal_details,
    portion,
    validate_grams,
)


def make_viewmodel(app) -> MealViewModel:
    """Wire the ViewModel to the app's backend client, offline store and the local food cache."""
    repo = MealRepository(app.api, getattr(app, "store", None), getattr(app, "sync_pending", None))
    return MealViewModel(repo, FoodApiClient.for_api(app.api), lambda: FoodCache(data_dir() / "food_cache.db"))


def view(app, vm: MealViewModel | None = None) -> ft.Control:
    """The Food screen. Pass `vm` to use a prepared ViewModel (tests)."""
    vm = vm or make_viewmodel(app)
    totals = ft.ResponsiveRow(spacing=10, run_spacing=10)
    logs_box = ft.Column([ui.loading()], spacing=10)
    results = ft.Column(spacing=8)
    search = ui.field("Search foods (e.g. kanin)", prefix_icon=ft.Icons.SEARCH, expand=True)  # one line on phones

    def redraw() -> None:
        """Draw the current state. Called by the ViewModel after every change."""
        draw_totals()
        draw_logs()
        draw_results()
        app.page.update()

    def draw_totals() -> None:
        """Today's totals as four tiles (2 x 2 on phones: four numbers side by side broke mid-number)."""
        t, tile = vm.today_totals, {"col": {"xs": 6, "sm": 3}}
        totals.controls = [ui.stat("kcal", round(t["calories"]), ui.C.gold, **tile),
                           ui.stat("Protein", f"{t['protein']:.0f} g", ui.C.food, **tile),
                           ui.stat("Carbs", f"{t['carbs']:.0f} g", ui.C.primary_bright, **tile),
                           ui.stat("Fat", f"{t['fat']:.0f} g", ui.C.accent, **tile)]

    def draw_logs() -> None:
        """Recent meals, an offline note, or the reason they couldn't be loaded."""
        s = vm.state
        if s.loading:
            logs_box.controls = [ui.loading()]
            return
        if s.logs_error and not s.logs:
            logs_box.controls = [ui.error_box(s.logs_error, lambda: app.run(vm.load))]
            return
        cards = [meal_card(m) for m in s.logs[:15]] or [ui.empty("No meals logged yet.", ft.Icons.RESTAURANT)]
        note = [ui.card(ft.Row([ft.Icon(ft.Icons.WIFI_OFF, color=ui.C.gold),
                                ui.body("Offline mode · showing meals saved on this device.", size=12)]),
                        accent=ui.fade(ui.C.gold, 0x88))] if s.offline else []
        logs_box.controls = note + cards

    def meal_card(meal: dict) -> ft.Control:
        """One logged meal with its edit and delete buttons."""
        return ui.card(ft.Row([
            ft.Column([ft.Text(meal.get("food_name", ""), color=ui.C.text, font_family="LatoBold"),
                       ui.body(meal_details(meal), size=12)], spacing=2, expand=True),
            ft.Text(f"{round(float(meal.get('calories') or 0))} kcal", color=ui.C.gold),
            ft.IconButton(ft.Icons.EDIT_OUTLINED, icon_color=ui.C.dim, tooltip="Edit meal",
                          on_click=lambda e: edit_dialog(meal)),
            ft.IconButton(ft.Icons.DELETE_OUTLINE, icon_color=ui.C.dim, tooltip="Delete meal",
                          on_click=lambda e: confirm_delete(meal)),
        ]), padding=12)

    def draw_results() -> None:
        """Search results, a progress indicator, or the failure message with cached results."""
        s = vm.state
        if s.search_status == "loading":
            results.controls = [ui.loading("Searching...")]
        elif s.search_status == "idle":
            results.controls = []
        elif s.search_status in ("error", "empty"):
            icon = ft.Icons.SEARCH_OFF if s.search_status == "empty" else ft.Icons.WIFI_OFF
            results.controls = [ui.empty(s.search_message, icon)]
        else:
            head = []
            if s.search_status == "cached":
                stamp = s.last_updated.astimezone().strftime("%b %d, %I:%M %p").replace(" 0", " ")
                head = [ui.body(f"{s.search_message} Last updated {stamp}.", color=ui.C.gold, size=12)]
            results.controls = head + [result_row(item) for item in s.results]

    def result_row(item: dict) -> ft.Control:
        """One food from the search, tapped to log it."""
        f = item["food"]
        n = f.get("nutrition") or {}
        tag = "estimate" if f.get("is_estimate") else (f.get("source") or "")
        return ui.card(ft.Row([
            ft.Column([ft.Text(f.get("name", ""), color=ui.C.text, font_family="LatoBold"),
                       ui.body(f"{round(n.get('calories') or 0)} kcal · {round(n.get('protein') or 0)} g protein"
                               " per 100 g" + (f" · {tag}" if tag else ""), size=12)], spacing=2, expand=True),
            ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE, color=ui.C.food),
        ]), padding=12, on_click=lambda e: log_dialog(item))

    def run_and_toast(command, *args) -> None:
        """Run a ViewModel command off the UI thread and show its message."""
        def work():
            ok, message = command(*args)
            app.toast(message, error=not ok)
        app.run(work)

    def edit_dialog(meal: dict) -> None:
        """Change a meal's amount or meal period."""
        was = float(meal.get("weight_g") or 0) or 1.0
        grams = ui.number_field("Amount (g)", f"{was:g}", decimals=True)
        period = ui.dropdown("Meal", [(p, p) for p in PERIODS], meal.get("meal_period") or PERIODS[0])
        preview = ui.body(f"{round(float(meal.get('calories') or 0))} kcal", color=ui.C.text)

        def refresh(e=None):
            preview.value = f"{round(float(meal.get('calories') or 0) * float(grams.value or 0) / was)} kcal"
            preview.update()

        def save(e):
            _, error = validate_grams(grams.value)
            if error:
                grams.error = error
                grams.update()
                return
            app.close_dialog()
            run_and_toast(vm.edit_meal, meal, grams.value, period.value)
        grams.on_change = refresh
        app.page.show_dialog(ft.AlertDialog(
            title=ft.Text(f"Edit {meal.get('food_name', 'meal')}"),
            content=ft.Container(ft.Column([ft.Row([grams, period], spacing=10), preview], tight=True, spacing=12),
                                 width=440),
            actions=[ui.button("Cancel", lambda e: app.close_dialog(), kind="text"), ui.button("Save", save)]))

    def confirm_delete(meal: dict) -> None:
        """Ask before deleting a meal."""
        def go(e):
            app.close_dialog()
            run_and_toast(vm.delete_meal, meal)
        app.page.show_dialog(ft.AlertDialog(
            title=ft.Text("Delete this meal?"),
            content=ft.Text(f"{meal.get('food_name', '')} · {round(float(meal.get('calories') or 0))} kcal "
                            "comes off today's totals."),
            actions=[ui.button("Keep", lambda e: app.close_dialog(), kind="text"),
                     ui.button("Delete", go, kind="danger")]))

    def log_dialog(item: dict) -> None:
        """Log a portion of a food, by grams or by one of its serving sizes."""
        f = item["food"]
        per100 = f.get("nutrition") or {}
        servings = item.get("servings") or []
        grams = ui.number_field("Amount (g)", servings[0]["grams"] if servings else 100, decimals=True, expand=True)
        period = ui.dropdown("Meal", [(p, p) for p in PERIODS], vm.suggested_period(), expand=True)
        chosen = {"label": servings[0]["label"] if servings else None}

        def summary() -> str:
            m = portion(per100, float(grams.value or 0))
            return f"{m['calories']:.0f} kcal · P {m['protein']:g} g · C {m['carbs']:g} g · F {m['fat']:g} g"

        preview = ui.body(summary(), color=ui.C.text)

        def refresh(e=None):
            preview.value = summary()
            preview.update()

        def pick_serving(label):
            s = next(s for s in servings if s["label"] == label)
            chosen["label"] = label
            grams.value = f"{s['grams']:g}"
            grams.update()
            refresh()

        def save(e):
            _, error = validate_grams(grams.value)
            if error:  # the message goes next to the field, and the dialog stays open
                grams.error = error
                grams.update()
                return
            app.close_dialog()
            run_and_toast(vm.log_meal, item, grams.value, period.value, chosen["label"])

        grams.on_change = refresh
        rows = [ui.body(f"Per 100 g: {round(per100.get('calories') or 0)} kcal", size=12)]
        if servings:
            rows.append(ui.chips([(s["label"], f"{s['label']} ({s['grams']:g} g)") for s in servings[:6]],
                                 servings[0]["label"], pick_serving))
        rows += [ft.Row([grams, period], spacing=10), preview]
        app.page.show_dialog(ft.AlertDialog(
            title=ft.Text(f["name"]), content=ft.Column(rows, tight=True, spacing=12, width=440),
            actions=[ui.button("Cancel", lambda e: app.close_dialog(), kind="text"),
                     ui.button("Log meal", save, icon=ft.Icons.CHECK, kind="food")]))

    def do_search(e=None) -> None:
        """Start an async search: the window stays responsive while it runs (API1)."""
        app.page.run_task(vm.search, search.value or "")

    vm.subscribe(redraw)
    search.on_submit = do_search
    app.run(vm.load)
    from views import plan  # local: plan is a sibling screen
    return ui.screen(
        "Food", ui.section("Today"), totals,
        ui.button("Food budget", lambda e: app.open(plan.budget), icon=ft.Icons.SAVINGS_OUTLINED, kind="ghost"),
        ft.Row([search, ft.IconButton(ft.Icons.SEARCH, on_click=do_search, tooltip="Search")]),
        results, ui.section("Recent meals"), logs_box,
        subtitle="Nutrition values are estimates. Log what you ate to track your macros.",
    )
