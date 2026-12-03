"""About: the app's name, the release version, the team, and where to report a bug."""
import flet as ft

import app_info
import ui


def view(app) -> ft.Control:
    """The About screen, opened from Profile. The version shown here is the release tag's version."""
    team = ft.Column([
        ft.Row([ui.avatar(name or role, 36, ui.C.accent),
                ft.Column([ft.Text(name or role, color=ui.C.text, font_family="LatoBold"),
                           ui.body(f"{role} · {owns}" if name else owns, size=12)],
                          spacing=2, expand=True)])
        for name, role, owns in app_info.TEAM], spacing=12)
    return ui.screen(
        "About",
        ui.card(ft.Column([
            ft.Image(src="brand/awxcend-wordmark.webp", width=220, fit=ft.BoxFit.CONTAIN),
            ui.body(app_info.DESCRIPTION, color=ui.C.text),
            ft.Row([ui.tag(f"Version {app_info.VERSION}", ui.C.primary_bright),
                    ui.tag(f"Team {app_info.TEAM_NAME}", ui.C.gold),
                    ui.tag(f"{app_info.LICENSE} license", ui.C.dim)], wrap=True, spacing=6),
        ], spacing=12), padding=18),
        ui.section("Team"), ui.card(team, padding=16),
        ui.section("Help"),
        ui.card(ft.Column([
            ui.body("Found a bug? Open an issue on GitHub, or use Report a problem on your Profile.",
                    color=ui.C.text),
            ft.Row([ui.button("Report a bug on GitHub", url=app_info.ISSUES_URL, icon=ft.Icons.BUG_REPORT_OUTLINED,
                              kind="ghost"),
                    ui.button("Source code", url=app_info.REPO_URL, icon=ft.Icons.CODE, kind="text")],
                   wrap=True),
        ], spacing=10), padding=16),
        subtitle="Only made-up (synthetic) data is used in this project's tests, screenshots and demo.",
    )
