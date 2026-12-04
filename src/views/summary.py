"""Summary: the last 7 days of training and eating, computed by SummaryViewModel (CCCS 106 R7)."""
import logging

import flet as ft

import ui
from viewmodels.summary_viewmodel import SummaryState, create_summary_viewmodel

BAR_HEIGHT = 90


def bars(title: str, values: list[float], labels: list[str], color: str, fmt=lambda v: f"{v:g}") -> ft.Control:
    """A small bar chart drawn with plain containers, one bar per day, scaled to the largest value."""
    top = max(values) or 1
    columns = [
        ft.Column([ui.body(fmt(v) if v else "", size=10, color=ui.C.text),
                   ft.Container(height=max(2, BAR_HEIGHT * v / top), width=18, border_radius=3,
                                bgcolor=color if v else ui.fade(color, 0x33), shadow=ui.glow(color, 0x44, 8)),
                   ui.label(day, size=10)],
                  spacing=4, horizontal_alignment=ft.CrossAxisAlignment.CENTER, alignment=ft.MainAxisAlignment.END,
                  expand=True)
        for v, day in zip(values, labels, strict=True)]
    return ui.card(ft.Column([ui.label(title, color, 11),
                              ft.Row(columns, height=BAR_HEIGHT + 44, vertical_alignment=ft.CrossAxisAlignment.END)],
                             spacing=10), padding=14)


def table(state: SummaryState) -> ft.Control:
    """The per-day numbers behind the charts."""
    head = ["Day", "Workouts", "Sets", "Volume (kg)", "Calories"]
    rows = [ft.DataRow([ft.DataCell(ft.Text(d.day.strftime("%a %b %d").replace(" 0", " "), color=ui.C.text)),
                        ft.DataCell(ft.Text(str(d.workouts))), ft.DataCell(ft.Text(str(d.sets))),
                        ft.DataCell(ft.Text(f"{d.volume_kg:,.0f}")), ft.DataCell(ft.Text(f"{d.calories:,.0f}"))])
            for d in reversed(state.days)]
    data = ft.DataTable(columns=[ft.DataColumn(ft.Text(h, color=ui.C.dim, size=12), numeric=i > 0)
                                 for i, h in enumerate(head)],
                        rows=rows, column_spacing=18, heading_row_height=36, data_row_min_height=34,
                        data_row_max_height=34, data_text_style=ft.TextStyle(color=ui.C.dim, size=13))
    return ui.card(ft.Row([data], scroll=ft.ScrollMode.AUTO), padding=8)


def view(app) -> ft.Control:
    """The Summary screen, opened from Home or Profile."""
    from views.home import NAMES
    vm = create_summary_viewmodel(app)
    box = ft.Column([ui.loading("Adding up your week...")], spacing=14)

    def render(state: SummaryState) -> None:
        labels = [d.day.strftime("%a")[:2] for d in state.days]
        top = ", ".join(f"{NAMES.get(k, k.replace('_', ' ').title())} ×{n}" for k, n in state.top_exercises)
        notes = []
        if state.meals_error:
            notes.append(ui.error_box(f"Meals couldn't be loaded, so calories show 0. {state.meals_error}",
                                      on_retry=lambda: app.run(work)))
        elif state.offline:
            notes.append(ui.body("Offline: showing the meals saved on this device.", size=12))
        box.controls = [
            *notes,
            ft.ResponsiveRow([
                ui.stat("Workouts", state.total_workouts, ui.C.primary_bright, ft.Icons.FITNESS_CENTER,
                        col={"xs": 6, "md": 3}),
                ui.stat("Active days", f"{state.active_days}/7", ui.C.accent, ft.Icons.EVENT_AVAILABLE,
                        col={"xs": 6, "md": 3}),
                ui.stat("Volume kg", f"{state.total_volume_kg:,.0f}", ui.C.gold, ft.Icons.MONITOR_WEIGHT_OUTLINED,
                        col={"xs": 6, "md": 3}),
                ui.stat("Avg kcal/day", f"{state.average_calories:,.0f}", ui.C.camera, ft.Icons.RESTAURANT,
                        col={"xs": 6, "md": 3}),
            ]),
            ft.ResponsiveRow([
                ft.Container(bars("Workouts per day", [d.workouts for d in state.days], labels, ui.C.primary_bright),
                             col={"xs": 12, "md": 6}),
                ft.Container(bars("Calories per day", [d.calories for d in state.days], labels, ui.C.camera,
                                  lambda v: f"{v / 1000:.1f}k" if v >= 1000 else f"{v:.0f}"),
                             col={"xs": 12, "md": 6}),
            ]),
            ui.section("Most logged"),
            ui.body(top or "No workouts in the last 7 days yet. Log one from Train.", color=ui.C.text),
            ui.section("Day by day"),
            table(state),
        ]
        app.page.update()

    def work():
        try:
            render(vm.load())
        except Exception:  # the screen must show a message, never a traceback
            logging.getLogger(__name__).exception("summary failed")
            box.controls = [ui.error_box("Couldn't build your summary. Check your connection and try again.",
                                         on_retry=lambda: app.run(work))]
            app.page.update()

    app.run(work)
    return ui.screen("Summary", box, subtitle="Your last 7 days, computed from your workouts and meals.")
