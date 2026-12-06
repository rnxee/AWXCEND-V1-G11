"""Camera-workout view regressions for layout and live-preview updates."""
import asyncio

import flet as ft
import pytest
from fakes import button, walk

pytest.importorskip("cv2")
pytest.importorskip("mediapipe")
from views import camera


class _Prefs:
    async def get(self, key):
        return None

    async def set(self, key, value):
        pass


class _Page:
    def __init__(self):
        self.updates = 0
        self.tasks = []

    def update(self, *controls):
        self.updates += 1

    def run_task(self, *args):
        self.tasks.append(args)


class _App:
    def __init__(self):
        self.page = _Page()
        self.prefs = _Prefs()
        self.cleanups = []
        self.toasts = []

    def toast(self, message, error=False):
        self.toasts.append((message, error))


def test_camera_controls_are_not_stretched_by_the_wrapping_row():
    screen = camera.view(_App())

    dropdowns = [control for control in walk(screen) if isinstance(control, ft.Dropdown)]
    camera_dropdown = next(control for control in dropdowns if control.label == "Camera")
    preview = next(control for control in walk(screen) if isinstance(control, ft.Image))

    assert camera_dropdown.expand is None
    assert camera_dropdown.width == 230
    assert preview.expand is None
    stage = next(control for control in walk(screen) if isinstance(control, ft.Container)
                 and isinstance(control.content, ft.Stack) and preview in control.content.controls)
    assert stage.width is None and stage.height == camera.PREVIEW_HEIGHT
    assert stage.content.fit == ft.StackFit.EXPAND


def test_camera_preview_keeps_moving_without_redrawing_every_captured_frame(monkeypatch):
    captured = {}

    class FakeSession:
        def __init__(self, exercise, on_frame, on_error, **kwargs):
            captured["on_frame"] = on_frame
            captured["on_error"] = on_error
            captured["session"] = self
            captured["preview_only"] = kwargs["preview_only"]
            self.counter = type("Counter", (), {"reps": 0, "feedback": "Ready", "signal": None})()
            captured["counter"] = self.counter
            self.reader = None
            self.tracking = False

        def start(self):
            pass

        def begin_tracking(self):
            self.tracking = True

        def stop(self, wait=False):
            pass

    monkeypatch.setattr(camera, "CameraSession", FakeSession)
    ticks = iter([10.0, 10.01, 10.1])
    monkeypatch.setattr(camera.time, "perf_counter", lambda: next(ticks))
    app = _App()
    screen = camera.view(app)
    asyncio.run(app.page.tasks[0][0]())  # stored camera choice loads and opens the preview
    assert captured["preview_only"] is True
    captured["on_frame"](b"preview-frame", captured["counter"], 0)
    assert next(control for control in walk(screen) if isinstance(control, ft.Image)).src == b"preview-frame"

    button(screen, "Start").on_click(None)
    assert captured["session"].tracking is True

    updates_after_first = app.page.updates
    captured["on_frame"](b"too-soon", captured["counter"], 0)
    assert app.page.updates == updates_after_first
    captured["on_frame"](b"moving-frame", captured["counter"], 0)

    preview = next(control for control in walk(screen) if isinstance(control, ft.Image))
    assert preview.src == b"moving-frame"
    assert app.page.updates == updates_after_first + 1

    captured["on_error"]("Camera access denied")
    assert preview.visible is False
    assert any(isinstance(control, ft.Text) and control.value == "Camera access denied"
               for control in walk(screen))
