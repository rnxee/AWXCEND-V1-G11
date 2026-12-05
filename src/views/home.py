"""Dashboard: level + rank hero, stats, quick actions, recent workouts."""
from datetime import UTC, datetime, timedelta

import flet as ft

import ui
from api import ApiError
from viewmodels.workout_viewmodel import WorkoutViewModel
from views.train import EXERCISES, workout_viewmodel

NAMES = dict(EXERCISES)


def _streak(me: dict) -> int:
    s = me.get("streak")
    if isinstance(s, dict):
        return int(s.get("current_streak") or 0)
    return int(me["profile"].get("streak") or 0)


def workout_line(w: dict) -> str:
    """A workout as one line of text, for example 'Squat · 3×10 · 60 kg'."""
    ex = w.get("exercise") or ""
    name = NAMES.get(ex) or ex.replace("_", " ").title()
    if w.get("duration_seconds"):
        s = int(w["duration_seconds"])
        return f"{name} · {s // 60}:{s % 60:02d}"  # a 45 s plank is "0:45", not "1 min"
    if not w.get("reps"):  # public profiles don't send a timed set's duration: show the exercise alone
        return name
    parts = [name, f"{w.get('sets') or 1}×{w['reps']}"]
    if w.get("weight_kg"):
        parts.append(f"{w['weight_kg']:g} kg")
    return " · ".join(parts)


def sync_label(record: dict) -> str:
    """A short label for a record's sync state."""
    return {
        "pending": "saved locally · pending sync",
        "failed": "saved locally · sync failed",
        "synced": "synchronized",
    }.get(record.get("sync_status"), "")


def deletable(w: dict, now: datetime | None = None) -> bool:
    """What delete-workout accepts: a hand-logged workout from the last 24 hours."""
    return WorkoutViewModel.can_delete(w, now)


def confirm_delete_workout(app, w: dict, after) -> None:
    """Ask for confirmation, then delete the workout and call after() when done."""
    vm = workout_viewmodel(app)

    def go(e):
        app.close_dialog()

        def work():
            result = vm.delete(w)
            if not result.ok:
                app.toast(result.message, error=True)
                return
            app.toast(result.message)
            after()
        app.run(work)
    app.page.show_dialog(ft.AlertDialog(
        title=ft.Text("Delete this workout?"),
        content=ft.Text(f"{workout_line(w)}\nThe {w.get('xp_earned') or 0} XP it earned is taken back."),
        actions=[ui.button("Keep", lambda e: app.close_dialog(), kind="text"),
                 ui.button("Delete", go, kind="danger")]))


def edit_workout(app, w: dict, after) -> None:
    """Correct a manual workout's numbers. The server takes the old one back and logs the new one in a
    single transaction, so XP and rank always match (edit-workout)."""
    timed = bool(w.get("duration_seconds"))
    sets = ui.number_field("Sets", w.get("sets") or 1, expand=True)
    reps = ui.number_field("Reps", w.get("reps") or "", expand=True)
    weight = ui.number_field("Weight (kg)", f"{w['weight_kg']:g}" if w.get("weight_kg") else "", decimals=True, expand=True)
    seconds = ui.number_field("Time (seconds)", w.get("duration_seconds") or "")
    vm = workout_viewmodel(app)

    def save(e):
        updates, error = vm.prepare_edit(w, sets.value, reps.value, weight.value, seconds.value)
        if error:
            app.toast(error, error=True)
            return
        app.close_dialog()

        def work():
            result = vm.edit(w, updates)
            if not result.ok:
                app.toast(result.message, error=True)
                return
            if result.status == "online":
                app.toast(f"Workout updated · {result.data.get('previous_xp', 0)} → "
                          f"{result.data.get('xp_earned', 0)} XP")
            else:
                app.toast(result.message)
            after()
        app.run(work)
    app.page.show_dialog(ft.AlertDialog(
        title=ft.Text(f"Edit {workout_line({'exercise': w.get('exercise')})}"),
        content=ft.Container(ft.Column([seconds] if timed else [ft.Row([sets, reps]), weight], tight=True, spacing=12),
                             width=360),
        actions=[ui.button("Cancel", lambda e: app.close_dialog(), kind="text"), ui.button("Save", save)]))


def view(app) -> ft.Control:
    """The Home (dashboard) screen."""
    me, p = app.me, app.me["profile"]
    lvl = me.get("levelInfo") or {}
    need = lvl.get("xpForNextLevel") or 1
    week_ago = datetime.now(UTC) - timedelta(days=7)
    this_week = sum(1 for w in me.get("workouts", [])
                    if (w.get("logged_at") or "") >= week_ago.isoformat()[:19])

    level = lvl.get("level", 1)
    hero = ui.card(ft.Column([
        ft.Row([ui.diamond(ui.C.primary_bright, 7), ui.label("Status window", ui.C.primary_bright, 11)], spacing=8),
        ft.Row([
            ui.avatar(p.get("username", "?"), 60, ui.C.accent),
            ft.Column([ui.body("Welcome back,", size=12),
                       ui.heading(p.get("username", ""), 20),
                       ft.Row([ui.tag(ui.rank_text(p), ui.C.gold),
                               ui.tag(ui.FOCUS_LABEL.get(p.get("focus_type"), "Hybrid Athlete"), ui.C.accent)],
                              spacing=6, wrap=True)],
                      spacing=4, expand=True),
            ft.Column([ui.label("Level", ui.C.dim, 10), ui.num(level, 40, ui.C.primary_bright)],
                      horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=0),
        ], vertical_alignment=ft.CrossAxisAlignment.CENTER),
        ui.xp_bar((lvl.get("xpIntoLevel") or 0) / need, height=12),
        ft.Row([ui.body(f"{lvl.get('xpIntoLevel', 0):,} / {need:,} XP", ui.C.text, 12),
                ui.body(f"{lvl.get('xpToNextLevel', 0):,} XP to level {level + 1}", size=12)],
               alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
    ], spacing=12), padding=18)

    stats = ft.Row([
        ui.stat("Total XP", int(p.get("xp") or 0), ui.C.primary_bright, ft.Icons.BOLT),
        ui.stat("Streak", f"{_streak(me)} d", ui.C.gold, ft.Icons.LOCAL_FIRE_DEPARTMENT),
        ui.stat("This week", this_week, ui.C.food, ft.Icons.FITNESS_CENTER),
    ], spacing=10)

    def action(text, icon, color, on_click):
        return ui.card(ft.Column([ui.icon_chip(icon, color, 40),
                                  ft.Text(text, size=12, color=ui.C.text, font_family="LatoBold",
                                          text_align=ft.TextAlign.CENTER)],
                                 horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                 alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                       padding=10, on_click=on_click, col={"xs": 4, "md": 2}, height=104,
                       alignment=ft.Alignment.CENTER, accent=color)

    from views import (  # local: avoids import cycles between screens
        coach,
        social,
        summary,
        train,
    )
    actions = ft.ResponsiveRow([
        action("Log workout", ft.Icons.EDIT_NOTE, ui.C.primary, lambda e: app.go("train")),
        action("Camera", ft.Icons.CAMERA_ALT_OUTLINED, ui.C.camera, lambda e: train.open_camera(app)),
        action("Log meal", ft.Icons.RESTAURANT, ui.C.food, lambda e: app.go("food")),
        action("AI coach", ft.Icons.AUTO_AWESOME, ui.C.accent, lambda e: app.open(coach.view)),
        action("Leaderboard", ft.Icons.LEADERBOARD, ui.C.gold, lambda e: app.open(social.leaderboard)),
        action("Summary", ft.Icons.INSIGHTS, ui.C.primary_bright, lambda e: app.open(summary.view)),
    ], spacing=10, run_spacing=10)

    recent = me.get("workouts", [])[:6]
    recent_list = ft.Column([
        ft.Row([ft.Icon(ft.Icons.CAMERA_ALT if w.get("workout_source") == "camera" else ft.Icons.FITNESS_CENTER,
                        color=ui.C.dim, size=18),
                ft.Text(workout_line(w), expand=True, color=ui.C.text),
                ft.Column([ft.Text(f"+{w.get('xp_earned') or 0} XP", color=ui.C.primary_bright, font_family="LatoBold"),
                           ui.body(" · ".join(x for x in (ui.when(w.get("logged_at", "")), sync_label(w)) if x), size=11)],
                          horizontal_alignment=ft.CrossAxisAlignment.END, spacing=0),
                *([ft.IconButton(ft.Icons.EDIT_OUTLINED, icon_color=ui.C.dim, tooltip="Edit workout",
                                 on_click=lambda e, w=w: edit_workout(app, w, lambda: app.go("home"))),
                   ft.IconButton(ft.Icons.DELETE_OUTLINE, icon_color=ui.C.dim, tooltip="Delete workout",
                                 on_click=lambda e, w=w: confirm_delete_workout(app, w, lambda: app.go("home")))]
                  if deletable(w) else [])])
        for w in recent
    ], spacing=12) if recent else ui.empty("No workouts yet. Log your first one!", ft.Icons.FITNESS_CENTER)

    def refresh(e=None):
        def work():
            try:
                app.load_me()
            except ApiError as ex:
                app.toast(str(ex), error=True)
                return
            app.go("home")
        app.run(work)

    def show_again(e):
        from views.account import set_active
        set_active(app, True, lambda: app.go("home"))

    friend_note = [ui.card(ft.Row([ft.Icon(ft.Icons.VISIBILITY_OFF, color=ui.C.gold),
                                   ft.Text("Your account is hidden.", expand=True),
                                   ui.button("Show it again", show_again, kind="text")]),
                           accent=ui.fade(ui.C.gold, 0x88))] if p.get("deactivated_at") else []
    friend_note += [ui.card(ft.Row([ft.Icon(ft.Icons.GAVEL, color=ui.C.danger),
                                    ft.Text(r.get("message", ""), color=ui.C.text, expand=True)]),
                            accent=ui.fade(ui.C.danger, 0x88)) for r in me.get("restrictions") or []]
    if me.get("pendingFriendRequests"):
        n = me["pendingFriendRequests"]
        friend_note += [ui.card(ft.Row([ft.Icon(ft.Icons.PERSON_ADD, color=ui.C.accent),
                                       ft.Text(f"{n} friend request{'s' if n > 1 else ''} waiting", expand=True),
                                       ft.Icon(ft.Icons.CHEVRON_RIGHT, color=ui.C.dim)]),
                               on_click=lambda e: social.open_tab(app, "friends"), accent=ui.fade(ui.C.accent, 0x66))]

    pending = int(me.get("pending_sync") or app.store.queue_size())
    if pending:
        def retry_sync(e):
            def work():
                result = app.sync_pending(force=True)
                if result["failed"]:
                    app.toast("Some offline records are still waiting for a connection.", error=True)
                else:
                    app.toast("Offline records synchronized.")
                app.go("home")
            app.run(work)
        friend_note += [ui.card(ft.Row([ft.Icon(ft.Icons.CLOUD_UPLOAD_OUTLINED, color=ui.C.gold),
                                        ui.body(f"{pending} offline record{'s' if pending != 1 else ''} waiting to sync.", size=12,
                                                expand=True),
                                        ui.button("Retry", retry_sync, kind="text")]),
                                accent=ui.fade(ui.C.gold, 0x88))]

    return ui.screen(
        "Dashboard", hero, stats, *friend_note,
        ui.section("Quick actions"), actions,
        ui.section("Recent workouts"), ui.card(recent_list),
        actions=[ft.IconButton(ft.Icons.REFRESH, on_click=refresh, tooltip="Refresh")],
    )
