"""AWXCEND entry point: session restore, auth gate, and the app shell (nav + screens)."""
import json
import time

import flet as ft

import config
import ui
from api import Api, ApiError
from app_logging import setup_logging
from data.workout_repository import WorkoutRepository
from offline_store import OfflineStore
from viewmodels.workout_viewmodel import WorkoutViewModel
from views import auth, food, home, legal, profile, social, train

TABS = [
    ("home", "Home", ft.Icons.HOME_OUTLINED, ft.Icons.HOME),
    ("train", "Train", ft.Icons.FITNESS_CENTER_OUTLINED, ft.Icons.FITNESS_CENTER),
    ("food", "Food", ft.Icons.RESTAURANT_OUTLINED, ft.Icons.RESTAURANT),
    ("social", "Social", ft.Icons.GROUPS_OUTLINED, ft.Icons.GROUPS),
    ("profile", "Profile", ft.Icons.PERSON_OUTLINE, ft.Icons.PERSON),
]
SCREENS = {"home": home.view, "train": train.view, "food": food.view, "social": social.view, "profile": profile.view}
WIDE = 720  # px: side rail instead of the bottom bar


class App:
    """The app shell: holds the backend client, offline store and signed-in profile, and switches screens."""
    def __init__(self, page: ft.Page, prefs: ft.SharedPreferences):
        self.page = page
        self.prefs = prefs
        self.api = Api(config.SUPABASE_URL, config.SUPABASE_KEY, on_session=self._on_session)
        self.store = OfflineStore(persist=self._persist_offline)
        self.workout_vm = WorkoutViewModel(
            WorkoutRepository(self.api, self.store, sync=self.sync_pending, refresh=self.load_me),
            exercises=dict(train.EXERCISES), timed=train.TIMED,
        )
        self.me: dict | None = None      # the /profile payload
        self.tab = "home"
        self.stack: list[ft.Control] = []  # sub-screens opened over the current tab
        self.in_main = False
        self.wide: bool | None = None  # which shell is showing: side rail (True) or bottom bar (False)
        self.cleanups: list = []  # run when leaving a screen (e.g. release the camera)
        self._back_lock_until = 0.0
        self._exit_dialog_open = False
        self.body = ft.Container(expand=True)
        self.bar = ft.NavigationBar(
            destinations=[ft.NavigationBarDestination(icon=i, selected_icon=s, label=t) for _, t, i, s in TABS],
            on_change=lambda e: self.go(TABS[e.control.selected_index][0]),
            bgcolor=ui.fade(ui.C.panel, 0xf0), indicator_color=ui.fade(ui.C.primary, 0x40),
            indicator_shape=ui.CHAMFER, shadow_color=ui.C.primary, elevation=8,
            border=ft.Border(top=ft.BorderSide(1, ui.fade(ui.C.primary_bright, 0x55))),
        )
        self.rail = ft.NavigationRail(
            destinations=[ft.NavigationRailDestination(icon=i, selected_icon=s, label=t) for _, t, i, s in TABS],
            on_change=lambda e: self.go(TABS[e.control.selected_index][0]),
            label_type=ft.NavigationRailLabelType.ALL, bgcolor=ui.fade(ui.C.panel, 0xe0), min_width=84,
            leading=ft.Container(ft.Image(src="brand/awxcend-symbol.webp", width=40, height=40), padding=ft.Padding.only(top=12, bottom=12)),
            indicator_color=ui.fade(ui.C.primary, 0x40), indicator_shape=ui.CHAMFER,
        )

    # ---- platform --------------------------------------------------------------
    @property
    def is_desktop(self) -> bool:
        """True on Windows, macOS or Linux, where camera workouts are available."""
        return self.page.platform in (ft.PagePlatform.WINDOWS, ft.PagePlatform.MACOS, ft.PagePlatform.LINUX)

    @property
    def is_staff(self) -> bool:
        """True when the signed-in user is a moderator or an admin."""
        return bool(self.me) and self.me["profile"].get("role") in ("admin", "moderator")

    def run(self, fn, *args) -> None:
        """Run blocking work (API calls) off the UI thread."""
        self.page.run_thread(fn, *args)

    def toast(self, message: str, error: bool = False) -> None:
        """Show a short message at the bottom of the screen, in red when it is an error."""
        self.page.show_dialog(ft.SnackBar(ft.Text(message, color=ui.C.text),
                                          bgcolor=ui.fade(ui.C.danger, 0xdd) if error else ui.C.panel_alt))

    def _persist_offline(self, raw: str) -> None:
        # SharedPreferences is Flet's portable application-data store on both
        # targets.  Writes are scheduled on the page event loop, while the
        # store itself remains synchronous and safe for worker threads.
        self.page.run_task(self.prefs.set, "offline.store.v1", raw)

    def initialize_offline(self, raw: str | None) -> None:
        """Load the saved offline data (workouts, meals, queue) into the offline store."""
        self.store.restore(raw or "{}")

    def offline_me(self) -> dict:
        """A minimal profile built from local data, used when the app starts without internet."""
        self.workout_vm.load(self.store.list_workouts())
        return {"profile": {"username": "Offline"}, "workouts": self.workout_vm.state.logs,
                "levelInfo": {}, "restrictions": [], "pending_sync": self.store.queue_size()}

    def sync_pending(self, *, force: bool = False) -> dict[str, int]:
        """Upload queued offline workouts and meals; returns how many synced, failed and are still pending."""
        result = self.store.sync(self.api, force=force)
        if result["synced"]:
            try:
                self.load_me()
            except ApiError:
                # The local records are already marked synced.  A later view
                # refresh can fetch the authoritative profile when available.
                pass
        return result

    def close_dialog(self) -> None:
        """Close the open dialog. A toast is a dialog too: page.pop_dialog() alone would close a toast
        showing over a form and leave the form open, so a second tap would save twice."""
        while isinstance(self.page.pop_dialog(), ft.SnackBar):
            pass

    # ---- session ---------------------------------------------------------------
    def _on_session(self, session: dict | None) -> None:
        self.page.run_task(self.prefs.set, "session", json.dumps(session) if session else "")
        self.store.set_account(session["user"]["id"] if session else None)
        if session is None and self.me is not None:  # expired or signed out
            self.me = None
            self.show_auth()

    def load_me(self) -> dict:
        """Fetch the signed-in user's profile and recent workouts from the server."""
        self.me = self.api.call("profile")
        self.workout_vm.load(self.me.get("workouts", []))
        self.me["workouts"] = self.workout_vm.state.logs
        self.me["pending_sync"] = self.workout_vm.state.pending_count
        return self.me

    def sign_out(self) -> None:
        """Sign out and return to the login screen."""
        self.me = None
        self.api.sign_out()
        self.show_auth()

    # ---- layout ----------------------------------------------------------------
    def leave(self) -> None:
        """Run the clean-up callbacks of the screen being left (timers, streams)."""
        while self.cleanups:
            self.cleanups.pop()()

    def show_auth(self, screen: str = "login") -> None:
        """Show one of the sign-in screens: login, signup or forgot."""
        self.leave()
        self.in_main = False
        self.stack.clear()
        self.page.controls[:] = [ui.backdrop(ft.SafeArea(auth.SCREENS[screen](self), expand=True))]
        self.page.update()

    def show_main(self) -> None:
        """Show the main app after sign-in, then check for updated legal documents."""
        self.in_main = True
        self.stack.clear()
        self.layout()
        self.go(self.tab)
        self.run(legal.check_current, self)  # updated Terms or Privacy Policy: ask before carrying on
        self.run(self.sync_pending)

    def layout(self) -> None:
        """Build the navigation shell: a side rail on wide windows, a bottom bar on phones."""
        wide = self.wide = (self.page.width or 0) >= WIDE
        idx = [k for k, *_ in TABS].index(self.tab)
        self.bar.selected_index = self.rail.selected_index = idx
        if wide:
            edge = ft.Container(width=1, gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_CENTER, end=ft.Alignment.BOTTOM_CENTER,
                colors=[ui.fade(ui.C.primary_bright, 0x88), ui.fade(ui.C.accent, 0x55), ui.fade(ui.C.accent, 0)]))
            main = ft.Row([self.rail, edge, self.body], expand=True, spacing=0)
        else:
            main = ft.Column([self.body, self.bar], expand=True, spacing=0)
        self.page.controls[:] = [ui.backdrop(self._pop_scope(ft.SafeArea(main, expand=True)))]

    def _pop_scope(self, content: ft.Control) -> ft.Control:
        """Block route popping on Flet versions that provide PopScope.

        Flet 0.86.5 delivers Android back through ``Page.on_view_pop`` instead;
        that compatibility hook is installed in ``main`` below.
        """
        pop_scope = getattr(ft, "PopScope", None)
        if pop_scope is None:
            return content
        return pop_scope(content=content, can_pop=False, on_pop_invoked=self.on_pop_invoked)

    def on_resize(self, e=None) -> None:
        """Rebuild the shell only when the window crosses the phone/desktop width line."""
        # Only crossing the WIDE line changes the shell. Rebuilding it on every resize event re-sent the
        # whole page many times a second while a desktop window was being dragged.
        if self.in_main and ((self.page.width or 0) >= WIDE) != self.wide:
            self.layout()
            self.page.update()

    def go(self, tab: str) -> None:
        """Open a top-level tab, clearing any sub-screens."""
        self.leave()
        self.tab = tab
        self.stack.clear()
        self.bar.selected_index = self.rail.selected_index = [k for k, *_ in TABS].index(tab)
        self.body.content = SCREENS[tab](self)
        self.page.update()

    def open(self, build, *args) -> None:
        """Push a sub-screen (with a back arrow) over the current tab."""
        self.stack.append(self.body.content)
        back = ft.IconButton(ft.Icons.ARROW_BACK, on_click=lambda e: self.back(), tooltip="Back")
        self.body.content = ft.Column([ft.Container(back, padding=ft.Padding.only(left=8, top=8)), build(self, *args)],
                                      expand=True, spacing=0)
        self.page.update()

    def back(self) -> None:
        """Return to the previous sub-screen, if there is one."""
        if self.stack:
            self.leave()
            self.body.content = self.stack.pop()
            self.page.update()

    def _exit_window(self) -> None:
        """Close the host window after the user confirms the exit prompt."""
        window = getattr(self.page, "window", None)
        close = getattr(window, "close", None) or getattr(window, "destroy", None)
        if not close:
            return
        run_task = getattr(self.page, "run_task", None)
        if run_task:
            run_task(close)
        else:  # small test doubles and older hosts may expose a synchronous close
            close()

    def _show_exit_confirmation(self) -> None:
        if getattr(self, "_exit_dialog_open", False):
            return
        self._exit_dialog_open = True

        def cancel(_e):
            self._exit_dialog_open = False
            self.close_dialog()

        def confirm(_e):
            self._exit_dialog_open = False
            self.close_dialog()
            self._exit_window()

        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            title=ft.Text("Exit AWXCEND?"),
            content=ft.Text("Are you sure you want to exit?"),
            actions=[ui.button("Cancel", cancel, kind="text"),
                     ui.button("Exit", confirm, kind="danger")],
        ))

    def on_pop_invoked(self, _e=None) -> None:
        """Handle Android back without allowing Flet to pop the app shell."""
        if _e is not None:
            now = time.monotonic()
            if now < getattr(self, "_back_lock_until", 0.0):
                return
            self._back_lock_until = now + 0.35

        if self.stack:
            self.back()
        elif self.in_main and self.tab != "home":
            self.go("home")
        elif self.in_main:
            self._show_exit_confirmation()

    # Kept as a small compatibility alias for desktop keyboard navigation and
    # older callers that used the previous handler name.
    on_back = on_pop_invoked


    def on_keyboard(self, e) -> None:
        """Treat Escape and the browser Back key like the Android back button."""
        # Desktop browser-back/Escape is useful during development and mirrors
        # Android's system back without changing the tab selected underneath.
        if getattr(e, "key", "") in ("Escape", "BrowserBack"):
            self.on_back(e)


async def main(page: ft.Page):
    """Flet entry point: set up logging, the page and the app, then restore the saved session."""
    try:
        setup_logging()
    except OSError:  # a read-only data folder must not stop the app; it just runs without a log file
        pass
    page.title = "AWXCEND"
    page.theme_mode = ft.ThemeMode.DARK
    page.theme = page.dark_theme = ui.theme()
    page.fonts = ui.FONTS
    page.bgcolor = ui.C.void
    page.padding = 0
    try:
        page.window.min_width, page.window.min_height = 380, 640
        page.window.width, page.window.height = 1100, 780
    except AttributeError:
        pass  # mobile: no window

    prefs = ft.SharedPreferences()
    app = App(page, prefs)
    app.picker = ft.FilePicker()
    page.services.append(app.picker)
    page.on_resize = app.on_resize
    # Flet 0.86.5 sends Android's system back through on_view_pop. Newer
    # versions use PopScope, which is installed around the app shell in layout.
    page.on_view_pop = app.on_pop_invoked
    page.on_keyboard_event = app.on_keyboard


    if not config.SUPABASE_KEY:
        page.add(ui.screen("Setup needed", ui.error_box("config.py has no SUPABASE_KEY yet.")))
        return

    app.initialize_offline(await prefs.get("offline.store.v1"))
    saved = await prefs.get("session")
    if not saved:
        app.show_auth()
        return
    app.api.set_session(json.loads(saved))
    page.add(ui.loading("Signing you in..."))

    def restore():
        try:
            app.load_me()
        except ApiError as ex:
            if ex.status:  # the server turned this saved login down: forget it
                app.api.set_session(None)
                app.show_auth()
                app.toast(str(ex), error=True)
            else:  # offline: keep the saved login and use the durable local view
                app.me = app.offline_me()
                app.show_main()
                app.toast("Offline mode: local workouts and meals are still available.", error=True)
        else:
            app.show_main()

    app.run(restore)


def selfcheck(out_path: str) -> None:
    """`AWXCEND.exe --selfcheck result.txt`: prove a packaged build can run camera tracking (MediaPipe
    engine + pose model + OpenCV) without opening a window. Writes 'ok ...' or the error to out_path."""
    try:
        import numpy as np

        from pose.camera import MODEL, BaseOptions, mp, vision
        opts = vision.PoseLandmarkerOptions(base_options=BaseOptions(model_asset_path=MODEL),
                                            running_mode=vision.RunningMode.VIDEO)
        with vision.PoseLandmarker.create_from_options(opts) as landmarker:
            frame = np.zeros((480, 640, 3), np.uint8)
            landmarker.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=frame), 0)
        import flet_geolocator  # noqa: F401  (GPS for runs and walks: must be inside the package too)
        result = f"ok model={MODEL} geolocator"
    except Exception as e:  # noqa: BLE001  (report anything: this is a diagnostic, written to the result file)
        result = f"FAILED {type(e).__name__}: {e}"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(result + "\n")


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 2 and sys.argv[1] == "--selfcheck":
        selfcheck(sys.argv[2])
    else:
        ft.run(main, assets_dir="assets")
