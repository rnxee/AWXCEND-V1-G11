"""Camera workout (desktop): pick an exercise, count reps live, then confirm and save.

The counted reps pre-fill a normal manual log that the user confirms: these counters are
not server-validated, so the save never claims camera-verified credit.
"""
import time

import flet as ft

import ui
from pose.camera import CameraSession
from pose.counters import EXERCISES
from pose.source import parse_source
from views.train import log_workout

CAMERAS = [("0", "Webcam 1"), ("1", "Webcam 2"), ("2", "Webcam 3"), ("phone", "Phone over Wi-Fi")]
PHONE_HELP = ("Phone over Wi-Fi: install IP Webcam (Android, free). In Video preferences set Video resolution to "
              "640x480 (bigger frames can't cross Wi-Fi fast enough and reps get lost), then tap Start server and "
              "type the address it shows. Keep the phone and this computer on the same Wi-Fi. Stand the phone "
              "sideways (landscape), or use Rotate video until you look upright here. Using Phone "
              "Link, DroidCam or Iriun instead? Your phone appears as Webcam 2 or 3.")
ROTATE_OPTIONS = [("0", "Upright"), ("90", "Turn right 90°"), ("180", "Upside down"), ("270", "Turn left 90°")]
MIN_GOOD_FPS = 18  # below this, fast reps can fall between frames
MAX_UI_FPS = 15  # keep JPEG/UI updates from starving the live preview on slower desktops
PREVIEW_HEIGHT = 360


def view(app) -> ft.Control:
    """The camera workout screen (desktop only)."""
    state = {"key": "pushup", "session": None, "tracking": False, "active": True}
    img = ft.Image(src="brand/awxcend-symbol.webp", fit=ft.BoxFit.CONTAIN, gapless_playback=True,
                   border_radius=12)
    preview_error = ft.Container(ft.Text("", color=ui.C.text, text_align=ft.TextAlign.CENTER),
                                 alignment=ft.Alignment.CENTER, padding=24, visible=False)
    reps = ui.num(0, 56, ui.C.camera)
    feedback = ft.Text("", size=16, color=ui.C.text, text_align=ft.TextAlign.CENTER)
    angle = ui.body("", size=12)
    stream = ft.Text("", size=12, color=ui.C.dim, text_align=ft.TextAlign.CENTER)
    tip = ui.body(EXERCISES["pushup"].tip, color=ui.C.text, expand=True)
    start = ui.button("Start", None, icon=ft.Icons.PLAY_ARROW, kind="camera", height=48)
    stop = ui.button("Finish", None, icon=ft.Icons.STOP, kind="danger", height=48, visible=False)

    def pick(key):
        state["key"] = key
        tip.value = EXERCISES[key].tip
        tip.update()
        open_preview()

    picker = ui.chips([(k, ex.label) for k, ex in EXERCISES.items()], "pushup", pick)

    # Camera source: a webcam (a phone via Phone Link / DroidCam / Iriun shows up as one) or a
    # phone streaming over Wi-Fi (IP Webcam app). The choice is remembered on this computer.
    # Do not expand this field inside the wrapping Row. Flet otherwise gives the dropdown the
    # remaining height of the scrollable screen, which looks like a large gray camera preview and
    # pushes the actual camera controls below the fold.
    cam = ui.dropdown("Camera", CAMERAS, "0", width=230)
    phone_url = ui.field("Phone address (from the IP Webcam app)", hint_text="192.168.1.5:8080",
                         expand=True, visible=False)
    cam_help = ui.body(PHONE_HELP, size=12, visible=False)
    # If the phone stands the other way the video arrives sideways; turning it upright lets every
    # check (like push-ups' "body level with the floor") see you the right way up.
    rotate = ui.dropdown("Rotate video", ROTATE_OPTIONS, "0", width=190)

    def on_rotate(e=None):
        if state["session"]:
            state["session"].rotate = int(rotate.value)
        app.page.run_task(app.prefs.set, "camera.rotate", rotate.value)

    rotate.on_select = on_rotate

    def on_cam(e=None):
        phone_url.visible = cam_help.visible = cam.value == "phone"
        app.page.update()
        if e is not None:
            open_preview()

    cam.on_select = on_cam

    async def load_choice():
        choice, url = await app.prefs.get("camera.choice"), await app.prefs.get("camera.url")
        turn = await app.prefs.get("camera.rotate")
        if turn in dict(ROTATE_OPTIONS):
            rotate.value = turn
        if choice in dict(CAMERAS):
            cam.value = choice
        phone_url.value = url or ""
        if not state["active"]:
            return
        on_cam()
        open_preview()

    app.page.run_task(load_choice)

    last_ui_frame = 0.0

    def on_frame(session, jpg: bytes, counter, countdown_left: float):
        nonlocal last_ui_frame
        if not state["active"] or state["session"] is not session:
            return
        now = time.perf_counter()
        if last_ui_frame and now - last_ui_frame < 1 / MAX_UI_FPS:
            return
        last_ui_frame = now
        # Pose processing continues for every newest frame; only visual redraws are capped.
        img.src = jpg
        preview_error.visible = False
        reps.value = str(counter.reps)
        feedback.value = ("Preview ready · press Start to count reps" if not state["tracking"] else
                          "Get ready..." if countdown_left else counter.feedback)
        angle.value = f"Joint angle {counter.signal:.0f}°" if counter.signal is not None else ""
        reader = session.reader
        if reader and reader.fps:
            w, h = reader.size
            slow = reader.fps < MIN_GOOD_FPS
            stream.value = f"Camera {w}×{h} · {reader.fps:.0f} fps" + (
                " - too slow, reps may be missed. " + ("Set IP Webcam to 640x480." if cam.value == "phone"
                                                       else "Close other apps using the camera.") if slow else "")
            stream.color = ui.C.gold if slow else ui.C.dim
        app.page.update(img, preview_error, reps, feedback, angle, stream)

    def on_error(session, msg: str):
        if not state["active"] or state["session"] is not session:
            return
        halt()
        feedback.value = msg
        preview_error.content.value = msg
        preview_error.visible = True
        img.visible = False
        stream.value = "Check macOS System Settings → Privacy & Security → Camera, then press Start to retry."
        stream.color = ui.C.gold
        app.page.update()

    def halt():
        if state["session"]:
            state["session"].stop()
            state["session"] = None
        state["tracking"] = False
        start.visible, stop.visible = True, False
        picker.disabled = cam.disabled = phone_url.disabled = False
        app.page.update()

    def open_preview(tracking=False):
        nonlocal last_ui_frame
        if not state["active"]:
            return
        if state["session"]:
            state["session"].stop(wait=True)
            state["session"] = None
        try:
            source = parse_source(phone_url.value) if cam.value == "phone" else int(cam.value)
        except ValueError as ex:
            feedback.value = str(ex)
            app.page.update()
            return
        session = CameraSession(state["key"], lambda jpg, counter, left: on_frame(session, jpg, counter, left),
                                lambda msg: on_error(session, msg), source=source,
                                rotate=int(rotate.value), preview_only=not tracking)
        state["session"], state["tracking"] = session, tracking
        last_ui_frame = 0.0
        feedback.value = "Opening camera..."
        stream.value = ""
        img.src = "brand/awxcend-symbol.webp"
        img.visible = True
        preview_error.visible = False
        app.page.update()
        session.start()

    def begin(e):
        app.page.run_task(app.prefs.set, "camera.choice", cam.value)
        app.page.run_task(app.prefs.set, "camera.url", phone_url.value.strip())
        if state["session"] is None:
            open_preview(tracking=True)
            if state["session"] is None:
                return
        else:
            state["tracking"] = True
            state["session"].begin_tracking()
        start.visible, stop.visible = False, True
        picker.disabled = cam.disabled = phone_url.disabled = True
        reps.value, feedback.value = "0", "Get ready..."
        app.page.update()

    def finish(e):
        session = state["session"]
        counted = session.counter.reps if session else 0
        halt()
        confirm(counted)

    def confirm(counted: int):
        ex = EXERCISES[state["key"]]
        rep_f = ui.number_field("Reps", counted, expand=True)
        weight_f = ui.number_field("Weight (kg, optional)", "", decimals=True, expand=True)

        def save(e):
            r = int(rep_f.value or 0)
            if not 1 <= r <= 300:
                app.toast("Reps must be 1-300.", error=True)
                return
            app.close_dialog()
            w = float(weight_f.value) if weight_f.value else None
            log_workout(app, {"exercise": ex.log_as, "sets": 1, "reps": r, "weight_kg": w})

        app.page.show_dialog(ft.AlertDialog(
            title=ft.Text(f"Save {ex.label} set?"),
            content=ft.Column([ui.body(f"The camera counted {counted} rep{'s' if counted != 1 else ''}. "
                                       "Fix the number if it missed any, then save."),
                               ft.Row([rep_f, weight_f], spacing=10)], tight=True, spacing=12, width=420),
            actions=[ui.button("Discard", lambda e: app.close_dialog(), kind="text"),
                     ui.button("Save set", save, icon=ft.Icons.CHECK, kind="camera")]))

    start.on_click, stop.on_click = begin, finish

    def close_screen():
        state["active"] = False
        halt()

    app.cleanups.append(close_screen)

    stage = ft.Container(ft.Stack([img, preview_error], fit=ft.StackFit.EXPAND), bgcolor=ui.C.panel, border_radius=12,
                         border=ft.Border.all(1, ui.fade(ui.C.camera, 0x55)),
                         height=PREVIEW_HEIGHT, alignment=ft.Alignment.CENTER)
    hud = ui.card(ft.Column([ui.label("Reps", ui.C.camera), reps, feedback, angle, stream],
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=6), padding=14)
    return ui.screen(
        "Camera workout", picker,
        ft.Row([cam, rotate], spacing=10, wrap=True), ft.Row([phone_url]), cam_help,
        ui.card(ft.Row([ft.Icon(ft.Icons.LIGHTBULB_OUTLINE, color=ui.C.gold), tip], spacing=10), padding=12),
        stage, hud, ft.Row([start, stop], alignment=ft.MainAxisAlignment.CENTER),
        ui.body("Good light and your whole body in frame make counting reliable. "
                "Video stays between your camera and this computer.", size=12, text_align=ft.TextAlign.CENTER),
    )
