"""Social tab: Gymunnity feed + community chat, friends, direct messages, leaderboard."""
import base64
import logging
import threading
from datetime import UTC, datetime, timedelta

import flet as ft

import ui
from api import ApiError
from viewmodels.social_viewmodel import SocialViewModel, create_social_viewmodel

log = logging.getLogger(__name__)

REPORT_REASONS = [("harassment", "Harassment or bullying"), ("spam", "Spam"), ("impersonation", "Impersonation"),
                  ("inappropriate_content", "Inappropriate content"), ("cheating", "Cheating / faking stats"),
                  ("other", "Other")]
MAX_IMAGE = 1_900_000  # create-post takes JPEGs up to ~2 MB
MAX_POST_IMAGES = 10
MAX_CHAT_WORDS = 100  # chat-send and send-dm refuse more (MAX_CHAT_WORDS in _shared/validation.ts)
EDIT_WINDOW = timedelta(minutes=15)  # EDIT_WINDOW_MINUTES in _shared/messageRules.ts
REPORT_ATTACHMENT_EXTENSIONS = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png",
                                "webp": "image/webp", "pdf": "application/pdf"}
MAX_REPORT_ATTACHMENTS = 5
MAX_REPORT_ATTACHMENT_BYTES = 5 * 1024 * 1024


def social_viewmodel(app) -> SocialViewModel:
    """Return the app-scoped social ViewModel, lazily for view tests."""
    vm = getattr(app, "social_vm", None)
    if vm is None:
        vm = create_social_viewmodel(app)
        app.social_vm = vm
    return vm


def too_long(text: str) -> str | None:
    """An error message when a chat message is over the word limit, else None."""
    n = len(text.split())
    return f"Keep messages to {MAX_CHAT_WORDS} words (this one has {n})." if n > MAX_CHAT_WORDS else None


def prepare_jpeg(data: bytes, name: str) -> bytes | None:
    """Downscale/re-encode a picked photo to a JPEG under the upload limit (OpenCV on desktop)."""
    try:
        import cv2
        import numpy as np
    except ImportError:  # phone build: accept JPEGs that already fit
        return data if name.lower().endswith((".jpg", ".jpeg")) and len(data) <= MAX_IMAGE else None
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        return None
    scale = 1280 / max(img.shape[:2])
    if scale < 1:
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    for quality in (85, 75, 60, 45):
        ok, jpg = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality])
        if ok and len(jpg) <= MAX_IMAGE:
            return jpg.tobytes()
    return None


def local_photo(data: bytes, **kwargs) -> ft.Image:
    """Build a picker preview on both the pinned Flet release and newer Flet."""
    try:
        return ft.Image(src=data, **kwargs)
    except TypeError:  # Flet 0.86 exposes local bytes as src_base64 instead
        return ft.Image(src_base64=base64.b64encode(data).decode("ascii"), **kwargs)


def report_attachment_mime(name: str) -> str | None:
    """The MIME type of an allowed problem-report attachment, or None if the type isn't allowed."""
    suffix = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    return REPORT_ATTACHMENT_EXTENSIONS.get(suffix)


# ---- shared bits ----------------------------------------------------------------
def open_profile(app, user_id: str) -> None:
    """Open a player's profile (the user's own Profile tab for themselves)."""
    from views import profile
    if user_id == app.api.user_id:
        app.go("profile")
    else:
        app.open(profile.public, user_id)


def report_dialog(app, user_id: str, username: str, message: dict | None = None, kind: str | None = None) -> None:
    """The dialog for reporting a user or a message."""
    reason = {"v": None}
    details = ui.field("Details (optional)", multiline=True, min_lines=2, max_lines=4, max_length=500)

    def send(e):
        if not reason["v"]:
            app.toast("Pick a reason.", error=True)
            return
        body = {"reported_user_id": user_id, "reason": reason["v"], "details": details.value.strip()}
        if message:
            body.update(message_type=kind, message_id=message["id"])
        app.close_dialog()

        def work():
            try:
                social_viewmodel(app).request("report-user", "POST", body)
                app.toast("Report sent. A moderator will review it.")
            except ApiError as ex:
                app.toast(str(ex), error=True)
        app.run(work)

    quote = [ui.card(ft.Text(message.get("message", ""), color=ui.C.dim, italic=True), padding=10)] if message else []
    app.page.show_dialog(ft.AlertDialog(
        title=ft.Text(f"Report {'message from ' if message else ''}{username}"),
        content=ft.Column([*quote, ui.label("Reason"),
                           ui.chips(REPORT_REASONS, "", lambda k: reason.update(v=k)), details],
                          tight=True, spacing=10, width=440, scroll=ft.ScrollMode.AUTO),
        actions=[ui.button("Cancel", lambda e: app.close_dialog(), kind="text"),
                 ui.button("Send report", send, kind="danger")]))


def editable(m: dict, now: datetime | None = None) -> bool:
    """True while a message is inside its edit window."""
    t = ui.parse_time(m.get("created_at"))
    return t is not None and (now or datetime.now(UTC)) - t < EDIT_WINDOW


def show_gallery(app, urls: list[str], selected: int = 0) -> None:
    """Open one image at a time without changing the feed's scroll position."""
    if not urls:
        return
    state = {"index": max(0, min(selected, len(urls) - 1))}
    image = ft.Image(src=urls[state["index"]], fit=ft.BoxFit.CONTAIN, expand=True,
                     gapless_playback=True)
    counter = ui.body("", size=12)
    previous = ft.IconButton(ft.Icons.CHEVRON_LEFT, tooltip="Previous photo")
    following = ft.IconButton(ft.Icons.CHEVRON_RIGHT, tooltip="Next photo")

    def render():
        image.src = urls[state["index"]]
        counter.value = f"{state['index'] + 1} / {len(urls)}"
        previous.disabled = state["index"] == 0
        following.disabled = state["index"] == len(urls) - 1
        app.page.update()

    def move(delta: int):
        state["index"] = max(0, min(len(urls) - 1, state["index"] + delta))
        render()

    previous.on_click = lambda e: move(-1)
    following.on_click = lambda e: move(1)
    render()
    app.page.show_dialog(ft.AlertDialog(
        title=ft.Text("Photo gallery"),
        content=ft.Column([ft.Container(image, height=min(560, max(260, (getattr(app.page, "height", None) or 800) * 0.65)),
                                        expand=True),
                           ft.Row([previous, counter, following], alignment=ft.MainAxisAlignment.CENTER)],
                          tight=True, width=min(760, max(300, (getattr(app.page, "width", None) or 480) - 32))),
        actions=[ui.button("Close", lambda e: app.close_dialog(), kind="text")]))


def image_gallery(app, urls: list[str]) -> ft.Control:
    """Responsive, aspect-ratio-preserving thumbnails for a post."""
    urls = [url for url in urls if isinstance(url, str) and url]
    if not urls:
        return ft.Container()
    available = max(320, getattr(app.page, "width", None) or 480)
    columns = 1 if len(urls) == 1 else min(3, len(urls))
    width = max(120, min(300, (available - 32 - (columns - 1) * 8) / columns))
    height = min(280, max(150, width * 0.72))
    return ft.Row([
        ft.GestureDetector(
            content=ft.Container(
                ft.Image(src=url, width=width, height=height, fit=ft.BoxFit.CONTAIN,
                         gapless_playback=True),
                width=width, height=height, bgcolor=ui.C.panel_alt, border_radius=10,
            ),
            on_tap=lambda e, i=i: show_gallery(app, urls, i),
        ) for i, url in enumerate(urls)
    ], wrap=True, spacing=8, run_spacing=8)


def comments_dialog(app, post: dict) -> None:
    """Show a persistent comment thread and let the user reply at any depth."""
    comments_box = ft.Column([ui.loading()], spacing=8, scroll=ft.ScrollMode.AUTO, expand=True)
    composer = ui.field("Write a comment", multiline=True, max_lines=3, max_length=1000, expand=True)
    reply_note = ui.body("", size=11, color=ui.C.accent, visible=False)
    state = {"reply_to": None}

    def begin_reply(comment):
        state["reply_to"] = comment["id"]
        reply_note.value = f"Replying to {(comment.get('user') or {}).get('username', 'this comment')}"
        reply_note.visible = True
        composer.focus()
        app.page.update()

    def clear_reply(e=None):
        state["reply_to"] = None
        reply_note.value, reply_note.visible = "", False
        app.page.update()

    def choose_reaction(comment):
        options = [("like", "Like"), ("love", "Love"), ("fire", "Fire"), ("strong", "Strong")]

        def pick(reaction):
            app.close_dialog()

            def work():
                try:
                    social_viewmodel(app).request("post-comments", "POST", {"action": "react", "comment_id": comment["id"],
                                                             "reaction": reaction})
                except ApiError as ex:
                    app.toast(str(ex), error=True)
                    return
                load()
            app.run(work)

        app.page.show_dialog(ft.AlertDialog(
            title=ft.Text("React to comment"),
            content=ft.Column([ui.button(label, lambda e, value=value: pick(value), kind="text")
                               for value, label in options] + [
                                   ui.button("Remove reaction", lambda e: pick(None), kind="ghost")],
                              tight=True),
            actions=[ui.button("Cancel", lambda e: app.close_dialog(), kind="text")]))

    def edit_comment(comment):
        editor = ui.field("Comment", value=comment.get("content", ""), multiline=True, max_lines=4,
                          max_length=1000)

        def save(e):
            content = editor.value.strip()
            if not content:
                app.toast("Comment is required.", error=True)
                return
            app.close_dialog()

            def work():
                try:
                    social_viewmodel(app).request("post-comments", "POST", {"action": "edit", "comment_id": comment["id"],
                                                             "content": content})
                except ApiError as ex:
                    app.toast(str(ex), error=True)
                    return
                load()
            app.run(work)

        app.page.show_dialog(ft.AlertDialog(
            title=ft.Text("Edit comment"), content=ft.Container(editor, width=440),
            actions=[ui.button("Cancel", lambda e: app.close_dialog(), kind="text"), ui.button("Save", save)]))

    def render(comments):
        children: dict[str | None, list[dict]] = {}
        for comment in comments:
            children.setdefault(comment.get("parent_comment_id"), []).append(comment)

        def branch(parent, depth=0, seen=None):
            seen = seen or set()
            controls = []
            for comment in children.get(parent, []):
                if comment["id"] in seen:
                    continue
                seen.add(comment["id"])
                user = comment.get("user") or {}
                counts = comment.get("reaction_counts") or {}
                reaction_total = sum(counts.values())
                current_reaction = comment.get("my_reaction")
                reaction_label = (current_reaction.title() if current_reaction else "React") + f" ({reaction_total})"
                actions = [
                    ui.button(reaction_label, lambda e, comment=comment: choose_reaction(comment), kind="text"),
                    ui.button("Reply", lambda e, comment=comment: begin_reply(comment), kind="text"),
                ]
                if comment.get("user_id") == app.api.user_id:
                    actions.append(ui.button("Edit", lambda e, comment=comment: edit_comment(comment), kind="text"))
                card = ft.Container(ft.Column([
                    ft.Row([ui.avatar(user.get("username", "?"), 28),
                            ft.Column([ft.Text(user.get("username", "deleted user"), color=ui.C.text,
                                               font_family="LatoBold"),
                                       ui.body(f"{ui.when(comment.get('created_at'))}"
                                               + (" · edited" if comment.get("edited_at") else ""), size=10)],
                                      spacing=0, expand=True)], spacing=8),
                    ft.Text(comment.get("content", ""), color=ui.C.text, selectable=True),
                    ft.Row(actions, spacing=0),
                ], spacing=5), padding=ft.Padding.only(left=min(depth, 8) * 18, top=6, bottom=6))
                controls.append(card)
                controls.extend(branch(comment["id"], depth + 1, seen))
            return controls

        comments_box.controls = branch(None) or [ui.empty("No comments yet. Start the conversation.", ft.Icons.FORUM_OUTLINED)]
        comments_box.update()

    def load():
        try:
            comments = social_viewmodel(app).request("post-comments", params={"post_id": post["id"]}).get("comments", [])
        except ApiError as ex:
            comments_box.controls = [ui.error_box(str(ex), lambda: app.run(load))]
            app.page.update()
            return
        render(comments)
        app.page.update()

    def submit(e=None):
        content = composer.value.strip()
        if not content:
            app.toast("Write a comment first.", error=True)
            return
        body = {"action": "add", "post_id": post["id"], "content": content,
                "parent_comment_id": state["reply_to"]}
        composer.value = ""
        clear_reply()

        def work():
            try:
                social_viewmodel(app).request("post-comments", "POST", body)
            except ApiError as ex:
                composer.value = content
                app.toast(str(ex), error=True)
                app.page.update()
                return
            load()
        app.run(work)

    app.page.show_dialog(ft.AlertDialog(
        title=ft.Text("Comments"),
        content=ft.Column([comments_box, reply_note,
                           ft.Row([composer, ft.IconButton(ft.Icons.SEND, on_click=submit,
                                                           tooltip="Send comment", icon_color=ui.C.primary)],
                                  vertical_alignment=ft.CrossAxisAlignment.END)],
                          tight=True, width=min(560, max(300, (getattr(app.page, "width", None) or 480) - 32)),
                          height=min(660, max(360, (getattr(app.page, "height", None) or 800) * 0.75))),
        actions=[ui.button("Close", lambda e: app.close_dialog(), kind="text")]))
    app.run(load)


def chat_panel(app, fetch, send, bubble, poll_s: float, hint: str, mine=None, change=None) -> ft.Control:
    """Messages newest at the bottom, 'Load older' paging, polling for new ones, and a composer.
    fetch(before) -> (messages oldest-first, has_more); send(text); bubble(msg) -> control.
    mine(msg) and change(action, msg, text) let people edit (15 min) or delete their own messages."""
    msgs: list[dict] = []
    state = {"has_more": False}
    stop = threading.Event()
    lv = ft.ListView(expand=True, spacing=8, auto_scroll=True, padding=ft.Padding.symmetric(vertical=8))
    older = ui.button("Load older messages", lambda e: app.run(load_older), kind="text", visible=False)
    box = ui.field(hint, expand=True, max_length=500, on_submit=lambda e: submit())

    def own(m):
        b = bubble(m)
        return ft.GestureDetector(b, on_tap=lambda e: own_menu(m)) if mine and mine(m) else b

    def render():
        lv.controls = [own(m) for m in msgs] or [ui.empty("No messages yet. Say hi!", ft.Icons.CHAT_BUBBLE_OUTLINE)]
        older.visible = state["has_more"]
        try:
            app.page.update()
        except Exception:  # screen already left
            log.debug("Chat update after leaving", exc_info=True)
            stop.set()

    def merge(new: list[dict], front: bool = False):
        seen = {m["id"]: m for m in msgs}
        fresh = [m for m in new if m["id"] not in seen]
        changed = False
        for m in new:  # an edit made elsewhere (or just now) shows up on the next poll
            old = seen.get(m["id"])
            if old is not None and old.get("message") != m.get("message"):
                old.update(m)
                changed = True
        if not front and new:  # a message inside the page just fetched that isn't in it any more was deleted
            keep = {m["id"] for m in new}
            first = min(m["created_at"] for m in new)
            gone = [m for m in msgs if m["id"] not in keep and m["created_at"] >= first]
            msgs[:] = [m for m in msgs if m not in gone]
            changed = changed or bool(gone)
        if front:
            msgs[:0] = fresh
        else:
            msgs.extend(fresh)
        return bool(fresh) or changed

    def own_menu(m):
        def edit(e):
            app.close_dialog()
            edit_dialog(m)

        def delete(e):
            app.close_dialog()
            app.run(act, "delete", m, None)
        can = editable(m)
        app.page.show_dialog(ft.AlertDialog(
            title=ft.Text("Your message"), content=ft.Text(m.get("message", ""), color=ui.C.dim),
            actions=[ui.button("Cancel", lambda e: app.close_dialog(), kind="text"),
                     ui.button("Delete", delete, kind="text"),
                     ui.button("Edit", edit) if can else ui.body("Editing closes after 15 minutes", size=11)]))

    def edit_dialog(m):
        box = ui.field("Message", value=m.get("message", ""), multiline=True, max_lines=4, max_length=2000)

        def save(e):
            text = box.value.strip()
            if not text:
                return
            if problem := too_long(text):
                app.toast(problem, error=True)
                return
            app.close_dialog()
            app.run(act, "edit", m, text)
        app.page.show_dialog(ft.AlertDialog(
            title=ft.Text("Edit message"), content=ft.Container(box, width=420),
            actions=[ui.button("Cancel", lambda e: app.close_dialog(), kind="text"), ui.button("Save", save)]))

    def act(action, m, text):
        try:
            change(action, m, text)
            page, _ = fetch(None)
        except ApiError as ex:
            app.toast(str(ex), error=True)
            return
        if action == "delete":  # the poll also drops it, but not until the next tick
            msgs[:] = [x for x in msgs if x["id"] != m["id"]]
        merge(page)
        render()

    def load_older():
        try:
            page, state["has_more"] = fetch(msgs[0]["created_at"] if msgs else None)
        except ApiError as ex:
            app.toast(str(ex), error=True)
            return
        lv.auto_scroll = False
        merge(page, front=True)
        render()

    def poll():
        first = True
        while not stop.is_set():
            try:
                page, more = fetch(None)
                if first:
                    state["has_more"] = more
                if merge(page) or first:
                    lv.auto_scroll = True
                    render()
                first = False
            except ApiError as ex:
                if first:
                    lv.controls = [ui.error_box(str(ex))]
                    render()
                    return
            stop.wait(poll_s)

    def submit():
        text = box.value.strip()
        if not text:
            return
        if problem := too_long(text):  # the text stays in the box to trim
            app.toast(problem, error=True)
            return
        box.value = ""
        app.page.update()

        def work():
            try:
                send(text)
                page, _ = fetch(None)
                lv.auto_scroll = True
                merge(page)
                render()
            except ApiError as ex:
                box.value = text
                app.toast(str(ex), error=True)
                app.page.update()
        app.run(work)

    app.cleanups.append(stop.set)
    lv.controls = [ui.loading()]
    app.run(poll)
    composer = ft.Row([box, ft.IconButton(ft.Icons.SEND, on_click=lambda e: submit(), icon_color=ui.C.primary,
                                          tooltip="Send")])
    return ft.Column([older, lv, composer], expand=True, spacing=6)


# ---- feed --------------------------------------------------------------------------
def feed(app) -> ft.Control:
    """The Gymunnity feed (fitness and food posts)."""
    state = {"tab": "fitness"}
    posts = ft.Column([ui.loading()], spacing=12)

    def load():
        try:
            items = social_viewmodel(app).request("get-posts", params={"tab": state["tab"]}).get("posts", [])
        except ApiError as ex:
            posts.controls = [ui.error_box(str(ex), lambda: app.run(load))]
            app.page.update()
            return
        posts.controls = [post_card(p) for p in items] or [ui.empty("No posts yet. Share the first one!", ft.Icons.FORUM_OUTLINED)]
        app.page.update()

    def post_card(p):
        user = p.get("users") or {}
        head = ft.Row([
            ft.Container(ui.avatar(user.get("username", "?"), 36), on_click=lambda e: open_profile(app, p["user_id"])),
            ft.Column([ft.Text(user.get("username", ""), color=ui.C.text, font_family="LatoBold"),
                       ui.body(f"{user.get('rank') or ''} · {ui.when(p.get('created_at'))}", size=11)],
                      spacing=0, expand=True),
        ])
        if p.get("user_id") == app.api.user_id:
            head.controls.append(ft.IconButton(ft.Icons.EDIT_OUTLINED, icon_color=ui.C.dim, tooltip="Edit post",
                                               on_click=lambda e: edit_post(app, p, lambda: app.run(load))))
            head.controls.append(ft.IconButton(ft.Icons.DELETE_OUTLINE, icon_color=ui.C.dim, tooltip="Delete post",
                                               on_click=lambda e: confirm_delete(p)))
        parts = [head]
        if p.get("title"):
            parts.append(ui.heading(p["title"], 16))
        parts.append(ft.Text(p.get("content", ""), color=ui.C.text, selectable=True))
        images = p.get("images") or ([p["image_url"]] if p.get("image_url") else [])
        if images:
            parts.append(image_gallery(app, images))
        if p.get("tab") == "food" and p.get("calories") is not None:
            parts.append(ui.body(f"{p['calories']} kcal · P {p.get('protein')} g · C {p.get('carbs')} g · F {p.get('fat')} g",
                                 color=ui.C.food, size=13))
            if p.get("ingredients"):
                parts.append(ui.body(f"Ingredients: {p['ingredients']}", size=13))
        parts.append(ft.Row([
            ui.button(f"Comments ({p.get('comment_count', 0)})", lambda e: comments_dialog(app, p),
                      icon=ft.Icons.FORUM_OUTLINED, kind="text")
        ], alignment=ft.MainAxisAlignment.END))
        return ui.card(ft.Column(parts, spacing=10))

    def confirm_delete(p):
        def go(e):
            app.close_dialog()

            def work():
                try:
                    social_viewmodel(app).request("delete-post", "POST", {"post_id": p["id"]})
                    app.toast("Post deleted.")
                    load()
                except ApiError as ex:
                    app.toast(str(ex), error=True)
            app.run(work)
        app.page.show_dialog(ft.AlertDialog(title=ft.Text("Delete this post?"),
                                            content=ft.Text("The post and its photo are removed for good."),
                                            actions=[ui.button("Keep", lambda e: app.close_dialog(), kind="text"),
                                                     ui.button("Delete", go, kind="danger")]))

    def switch(tab):
        state["tab"] = tab
        posts.controls = [ui.loading()]
        app.page.update()
        app.run(load)

    app.run(load)
    return ft.Column([
        ft.Row([ui.chips([("fitness", "Fitness"), ("food", "Food")], "fitness", switch),
                ui.button("New post", lambda e: new_post(app, state["tab"], lambda: app.run(load)), icon=ft.Icons.ADD)],
               alignment=ft.MainAxisAlignment.SPACE_BETWEEN, wrap=True),
        posts,
    ], spacing=12)


def new_post(app, tab: str, on_posted) -> None:
    """The dialog for writing a new post, with photos."""
    state = {"tab": tab, "images": []}
    title = ui.field("Title (optional)", max_length=100)
    content = ui.field("What did you do today?", multiline=True, min_lines=3, max_lines=6, max_length=1000)
    ingredients = ui.field("Ingredients (optional)", multiline=True, max_lines=4, max_length=1000)
    macros = {k: ui.number_field(k.title() + (" (kcal)" if k == "calories" else " (g)"), decimals=True, expand=True)
              for k in ("calories", "protein", "carbs", "fat")}
    food_box = ft.Column([ingredients, ft.Row([macros["calories"], macros["protein"]]),
                          ft.Row([macros["carbs"], macros["fat"]])], spacing=10, visible=tab == "food")
    photo_list = ft.Column(spacing=4)

    def set_tab(t):
        state["tab"] = t
        food_box.visible = t == "food"
        app.page.update()

    def render_photos():
        photo_list.controls = [ft.Row([
            local_photo(item["bytes"], width=52, height=52, fit=ft.BoxFit.COVER, border_radius=6),
            ui.body(f"{item['name']} · {len(item['bytes']) // 1024} KB", size=12, expand=True),
            ft.IconButton(ft.Icons.CLOSE, tooltip="Remove photo",
                          on_click=lambda e, item=item: remove_photo(item)),
        ]) for item in state["images"]]
        photo_list.update()

    def remove_photo(item):
        if item in state["images"]:
            state["images"].remove(item)
            render_photos()

    async def pick_photo(e):
        remaining = MAX_POST_IMAGES - len(state["images"])
        if remaining <= 0:
            app.toast(f"Posts can contain up to {MAX_POST_IMAGES} photos.", error=True)
            return
        files = await app.picker.pick_files(dialog_title="Choose photos", file_type=ft.FilePickerFileType.IMAGE,
                                            allow_multiple=True, with_data=True)
        for f in (files or [])[:remaining]:
            jpg = prepare_jpeg(f.bytes or b"", f.name)
            if jpg is None:
                app.toast(f"{f.name}: use a JPEG photo under 2 MB.", error=True)
                continue
            state["images"].append({"name": f.name, "bytes": jpg})
        render_photos()

    def submit(e):
        body = {"tab": state["tab"], "content": content.value.strip(), "title": title.value.strip() or None}
        if not body["content"]:
            app.toast("Write something first.", error=True)
            return
        if state["tab"] == "food":
            if not all(m.value for m in macros.values()):
                app.toast("Food posts need calories, protein, carbs and fat.", error=True)
                return
            body.update({k: float(m.value) for k, m in macros.items()}, ingredients=ingredients.value.strip() or None)
        if state["images"]:
            body["images_base64"] = [base64.b64encode(item["bytes"]).decode() for item in state["images"]]
        app.close_dialog()

        def work():
            try:
                res = social_viewmodel(app).request("create-post", "POST", body)
            except ApiError as ex:
                app.toast(str(ex), error=True)
                return
            gold = res.get("gold_awarded")
            app.toast("Posted!" + (f" +{gold} gold" if gold else ""))
            on_posted()
        app.run(work)

    app.page.show_dialog(ft.AlertDialog(
        title=ft.Text("New post"), scrollable=True,
        content=ft.Column([ui.chips([("fitness", "Fitness"), ("food", "Food")], tab, set_tab), title, content, food_box,
                           ft.Row([ui.button("Add photo", pick_photo, icon=ft.Icons.PHOTO_OUTLINED, kind="ghost"),
                                   ui.body("Add more later · up to 10 JPEGs", size=11)], wrap=True),
                           photo_list],
                          tight=True, spacing=12, width=480),
        actions=[ui.button("Cancel", lambda e: app.close_dialog(), kind="text"), ui.button("Post", submit)]))


def edit_post(app, post: dict, on_saved) -> None:
    """Edit an author's post while keeping its id (and therefore its interactions)."""
    tab = post.get("tab", "fitness")
    state = {"items": [dict(item) for item in (post.get("image_items") or [
        {"id": None, "url": url} for url in (post.get("images") or [])
    ])], "new": []}
    title = ui.field("Title (optional)", value=post.get("title") or "", max_length=100)
    content = ui.field("What did you do today?", value=post.get("content") or "", multiline=True,
                       min_lines=3, max_lines=6, max_length=1000)
    ingredients = ui.field("Ingredients (optional)", value=post.get("ingredients") or "", multiline=True,
                           max_lines=4, max_length=1000)
    macros = {k: ui.number_field(k.title() + (" (kcal)" if k == "calories" else " (g)"),
                                 value=str(post.get(k) or ""), decimals=True, expand=True)
              for k in ("calories", "protein", "carbs", "fat")}
    food_box = ft.Column([ingredients, ft.Row([macros["calories"], macros["protein"]]),
                          ft.Row([macros["carbs"], macros["fat"]])], spacing=10, visible=tab == "food")
    image_list = ft.Column(spacing=4)

    def remove_item(item):
        if item in state["items"]:
            state["items"].remove(item)
        if item in state["new"]:
            state["new"].remove(item)
        render_images()

    def render_images():
        all_items = [*state["items"], *state["new"]]
        image_list.controls = [ft.Row([
            local_photo(item["bytes"], width=52, height=52, fit=ft.BoxFit.COVER, border_radius=6)
            if item.get("bytes") else ft.Image(src=item.get("url"), width=52, height=52,
                                                fit=ft.BoxFit.COVER, border_radius=6),
            ui.body("New photo" if item in state["new"] else "Existing photo", size=12, expand=True),
            ft.IconButton(ft.Icons.CLOSE, tooltip="Remove photo", on_click=lambda e, item=item: remove_item(item)),
        ]) for item in all_items]
        image_list.update()

    async def choose_images(e):
        remaining = MAX_POST_IMAGES - len(state["items"]) - len(state["new"])
        if remaining <= 0:
            app.toast(f"Posts can contain up to {MAX_POST_IMAGES} photos.", error=True)
            return
        files = await app.picker.pick_files(dialog_title="Choose photos", file_type=ft.FilePickerFileType.IMAGE,
                                            allow_multiple=True, with_data=True)
        for f in (files or [])[:remaining]:
            jpg = prepare_jpeg(f.bytes or b"", f.name)
            if jpg is None:
                app.toast(f"{f.name}: use a JPEG photo under 2 MB.", error=True)
                continue
            state["new"].append({"id": None, "name": f.name, "bytes": jpg})
        render_images()

    def submit(e):
        body = {
            "post_id": post["id"], "title": title.value.strip() or None, "content": content.value.strip(),
            "keep_image_ids": [item["id"] for item in state["items"] if item.get("id")],
            "keep_legacy_image": any(item.get("id") is None and item.get("url") for item in state["items"]),
            "new_images_base64": [base64.b64encode(item["bytes"]).decode() for item in state["new"]],
        }
        if not body["content"]:
            app.toast("Write something first.", error=True)
            return
        if tab == "food":
            if not all(m.value for m in macros.values()):
                app.toast("Food posts need calories, protein, carbs and fat.", error=True)
                return
            body.update({k: float(m.value) for k, m in macros.items()}, ingredients=ingredients.value.strip() or None)
        app.close_dialog()

        def work():
            try:
                social_viewmodel(app).request("edit-post", "POST", body)
            except ApiError as ex:
                app.toast(str(ex), error=True)
                return
            app.toast("Post updated.")
            on_saved()
        app.run(work)

    render_images()
    app.page.show_dialog(ft.AlertDialog(
        title=ft.Text("Edit post"), scrollable=True,
        content=ft.Column([title, content, food_box,
                           ft.Row([ui.button("Add photos", choose_images, icon=ft.Icons.PHOTO_OUTLINED, kind="ghost"),
                                   ui.body("Add or remove photos · up to 10 JPEGs", size=11)], wrap=True),
                           image_list], tight=True, spacing=12, width=480),
        actions=[ui.button("Cancel", lambda e: app.close_dialog(), kind="text"), ui.button("Save", submit)]))


# ---- chat ---------------------------------------------------------------------------
def chat(app) -> ft.Control:
    """The community chat."""
    def fetch(before):
        params = {"limit": 30, **({"before": before} if before else {})}
        res = social_viewmodel(app).request("chat-history", params=params)
        return res.get("messages", []), res.get("has_more", False)

    def bubble(m):
        mine = m.get("user_id") == app.api.user_id
        return ft.Container(ft.Column([
            ft.Row([ft.Text(m.get("username", ""), color=ui.C.accent if not mine else ui.C.primary_bright,
                            font_family="LatoBold", size=13),
                    ui.body(ui.when(m.get("created_at")) + (" · edited" if m.get("edited_at") else ""), size=11)],
                   spacing=8),
            ft.Text(m.get("message", ""), color=ui.C.text, selectable=True),
        ], spacing=2), padding=ft.Padding.symmetric(horizontal=12, vertical=8), border_radius=12,
            bgcolor=ui.fade(ui.C.primary, 0x22) if mine else ui.C.panel, on_click=None if mine else lambda e: message_menu(m))

    def message_menu(m):
        app.page.show_dialog(ft.AlertDialog(
            title=ft.Text(m.get("username", "")),
            content=ft.Text(m.get("message", ""), color=ui.C.dim),
            actions=[ui.button("View profile", lambda e: (app.close_dialog(), open_profile(app, m["user_id"])), kind="text"),
                     ui.button("Report", lambda e: (app.close_dialog(),
                                                    report_dialog(app, m["user_id"], m.get("username", ""), m, "chat")),
                               kind="text")]))

    panel = chat_panel(app, fetch, lambda t: social_viewmodel(app).request("chat-send", "POST", {"message": t}), bubble, 5,
                       "Message the Gymunnity...", mine=lambda m: m.get("user_id") == app.api.user_id,
                       change=lambda action, m, text: social_viewmodel(app).request(
                           "chat-message", "POST", {"action": action, "id": m["id"], "message": text}))
    return ft.Container(panel, height=max(360, (app.page.height or 800) - 250))


# ---- friends + DMs -------------------------------------------------------------------
def friends(app) -> ft.Control:
    """Friends, friend requests and people search."""
    lists = ft.Column([ui.loading()], spacing=10)
    results = ft.Column(spacing=8)
    search = ui.field("Find people by username", prefix_icon=ft.Icons.PERSON_SEARCH, expand=True)

    def act(fn: str, body: dict, ok: str):
        def work():
            try:
                social_viewmodel(app).request(fn, "POST", body)
                app.toast(ok)
            except ApiError as ex:
                app.toast(str(ex), error=True)
            load()
            if search.value.strip():
                do_search_work(search.value.strip())
        app.run(work)

    def person(u: dict, trailing: list[ft.Control]) -> ft.Control:
        return ui.card(ft.Row([
            ft.Container(ui.avatar(u.get("username", "?"), 36), on_click=lambda e: open_profile(app, u["id"])),
            ft.Column([ft.Text(u.get("username", ""), color=ui.C.text, font_family="LatoBold"),
                       ui.body(f"{u.get('rank') or 'Unranked'} · {ui.FOCUS_LABEL.get(u.get('focus_type'), '')}", size=12)],
                      spacing=0, expand=True),
            *trailing]), padding=10)

    def load():
        try:
            res = social_viewmodel(app).request("get-friends")
        except ApiError as ex:
            lists.controls = [ui.error_box(str(ex), lambda: app.run(load))]
            app.page.update()
            return
        rows: list[ft.Control] = []
        if res.get("incomingRequests"):
            rows.append(ui.section("Requests", ui.C.accent))
            rows += [person(r["user"], [
                ui.button("Accept", lambda e, r=r: act("respond-friend-request", {"request_id": r["friendship_id"], "action": "accept"}, "Friend added."), kind="accent"),
                ft.IconButton(ft.Icons.CLOSE, tooltip="Decline", on_click=lambda e, r=r: act(
                    "respond-friend-request", {"request_id": r["friendship_id"], "action": "decline"}, "Request declined.")),
            ]) for r in res["incomingRequests"]]
        rows.append(ui.section(f"Friends ({len(res.get('friends', []))})"))
        rows += [person(f["user"], [
            ft.IconButton(ft.Icons.CHAT_OUTLINED, tooltip="Message", icon_color=ui.C.primary,
                          on_click=lambda e, f=f: app.open(dm, f["user"])),
            ft.IconButton(ft.Icons.PERSON_REMOVE_OUTLINED, tooltip="Remove friend", icon_color=ui.C.dim,
                          on_click=lambda e, f=f: confirm_remove(f["user"])),
        ]) for f in res.get("friends", [])] or [ui.empty("No friends yet. Search for people above.", ft.Icons.GROUP_ADD)]
        if res.get("outgoingRequests"):
            rows.append(ui.section("Sent requests"))
            rows += [person(r["user"], [
                ui.body("Pending", size=12),
                ui.button("Cancel", lambda e, r=r: confirm_cancel(r["user"]), kind="text"),
            ]) for r in res["outgoingRequests"]]
        lists.controls = rows
        app.page.update()

    def confirm_remove(u):
        def go(e):
            app.close_dialog()
            act("remove-friend", {"friend_id": u["id"]}, f"Removed {u['username']}.")
        app.page.show_dialog(ft.AlertDialog(title=ft.Text(f"Remove {u['username']}?"),
                                            content=ft.Text("You won't be able to message each other until you're friends again."),
                                            actions=[ui.button("Cancel", lambda e: app.close_dialog(), kind="text"),
                                                     ui.button("Remove", go, kind="danger")]))

    def confirm_cancel(u):
        def go(e):
            app.close_dialog()
            act("remove-friend", {"friend_id": u["id"]}, f"Request to {u['username']} cancelled.")
        app.page.show_dialog(ft.AlertDialog(
            title=ft.Text(f"Cancel request to {u['username']}?"),
            content=ft.Text("They will no longer see this pending request."),
            actions=[ui.button("Keep", lambda e: app.close_dialog(), kind="text"),
                     ui.button("Cancel request", go, kind="danger")]))

    def do_search_work(q):
        try:
            found = social_viewmodel(app).request("search-users", params={"query": q}).get("results", [])
        except ApiError as ex:
            results.controls = [ui.error_box(str(ex))]
            app.page.update()
            return
        results.controls = [person(u, [status_button(u)]) for u in found] or [ui.empty(f"Nobody called “{q}”.", ft.Icons.SEARCH_OFF)]
        app.page.update()

    def status_button(u):
        s = u.get("friendship_status")
        if s == "accepted":
            return ft.IconButton(ft.Icons.CHAT_OUTLINED, tooltip="Message", on_click=lambda e: app.open(dm, u))
        if s == "pending_outgoing":
            return ui.body("Requested", size=12)
        if s == "pending_incoming":
            return ui.body("Wants to be friends", size=12, color=ui.C.accent)
        return ui.button("Add", lambda e: act("send-friend-request", {"addressee_id": u["id"]}, "Request sent."),
                         icon=ft.Icons.PERSON_ADD, kind="ghost")

    def do_search(e=None):
        q = search.value.strip()
        if len(q) >= 2:
            results.controls = [ui.loading("Searching...")]
            app.page.update()
            app.run(do_search_work, q)

    search.on_submit = do_search
    app.run(load)
    return ft.Column([ft.Row([search, ft.IconButton(ft.Icons.SEARCH, on_click=do_search, tooltip="Search")]),
                      results, lists], spacing=12)


def dm(app, friend: dict) -> ft.Control:
    """A direct-message conversation with one friend."""
    def fetch(before):
        params = {"friend_id": friend["id"], "limit": 30, **({"before": before} if before else {})}
        res = social_viewmodel(app).request("get-dm-history", params=params)
        return res.get("messages", []), res.get("has_more", False)

    def bubble(m):
        mine = m.get("sender_id") == app.api.user_id
        return ft.Row([ft.Container(
            ft.Column([ft.Text(m.get("message", ""), color=ui.C.text, selectable=True),
                       ui.body(ui.when(m.get("created_at")) + (" · edited" if m.get("edited_at") else ""), size=10)],
                      spacing=2,
                      horizontal_alignment=ft.CrossAxisAlignment.END if mine else ft.CrossAxisAlignment.START),
            padding=ft.Padding.symmetric(horizontal=12, vertical=8), border_radius=14,
            bgcolor=ui.fade(ui.C.primary, 0x44) if mine else ui.C.panel_alt,
            on_click=None if mine else lambda e: report_dialog(app, friend["id"], friend["username"], m, "dm"),
            tooltip=None if mine else "Tap to report")],
            alignment=ft.MainAxisAlignment.END if mine else ft.MainAxisAlignment.START)

    panel = chat_panel(app, fetch, lambda t: social_viewmodel(app).request("send-dm", "POST", {"recipient_id": friend["id"], "message": t}),
                       bubble, 4, f"Message {friend['username']}...",
                       mine=lambda m: m.get("sender_id") == app.api.user_id,
                       change=lambda action, m, text: social_viewmodel(app).request(
                           "dm-message", "POST", {"action": action, "id": m["id"], "message": text}))
    head = ft.Row([ui.avatar(friend["username"], 36), ui.heading(friend["username"], 16)])
    return ui.screen("Messages", ft.Container(head, on_click=lambda e: open_profile(app, friend["id"])),
                     ft.Container(panel, height=max(360, (app.page.height or 800) - 220)))


# ---- leaderboard ----------------------------------------------------------------------
RANKABLE_LIFTS = ["squat", "deadlift", "benchpress", "romaniandeadlift", "inclinebenchpress", "declinebenchpress",
                  "shoulderpress", "hipthrust", "tbarrow", "latpulldown", "barbellbicepscurl", "hammercurl", "snatch",
                  "cleanandjerk", "powerclean", "farmerscarry", "atlasstone", "yokewalk"]  # = strengthStandards.ts
MEDAL = {1: ui.C.gold, 2: "#cbd5e1", 3: "#d97706"}


def strength_value(r: dict, relative: bool) -> str:
    """A strength-board value: kilograms, or a multiple of body weight."""
    if relative:
        return f"{r['relative_e1rm']:.2f}× BW" if r.get("relative_e1rm") is not None else "–"
    return f"{r['e1rm_kg']:.0f} kg"


def strength_detail(r: dict) -> str:
    """The details line of a strength-board entry."""
    parts = [f"{r['weight_kg']:g} kg × {r['reps']}", r.get("strength_rank"), "form ✓" if r.get("form_verified") else None]
    return " · ".join(p for p in parts if p)


def leaderboard(app) -> ft.Control:
    """The XP and strength leaderboards."""
    from views.home import NAMES
    rows = ft.Column([ui.loading()], spacing=8)
    state = {"board": "xp", "path": app.me["profile"].get("focus_type") or "hybrid", "lift": "squat", "mode": "absolute"}
    me_name = app.me["profile"].get("username")

    def place(pos, name, detail, value, mine):
        return ui.card(ft.Row([
            ft.Container(ui.num(pos if pos else "–", 18, MEDAL.get(pos, ui.C.dim)), width=36),
            ui.avatar(name or "?", 34, MEDAL.get(pos, ui.C.primary)),
            ft.Column([ft.Text(name or "You", color=ui.C.text, font_family="LatoBold"), ui.body(detail, size=12)],
                      spacing=0, expand=True),
            ft.Text(value, color=ui.C.primary_bright, font_family="LatoBold"),
        ]), padding=10, accent=ui.C.accent if mine else None)

    def load():
        state["req"] = req = state.get("req", 0) + 1  # a slower, older answer must not replace a newer pick
        try:
            if state["board"] == "xp":
                board = social_viewmodel(app).request("leaderboard", params={"focus_type": state["path"]}) or []
                drawn = [place(i, r.get("username"), ui.rank_text(r), f"{int(r.get('xp') or 0):,} XP",
                               r.get("username") == me_name) for i, r in enumerate(board, 1)] \
                    or [ui.empty("No one on this path yet.", ft.Icons.LEADERBOARD)]
            else:
                rel = state["mode"] == "relative"
                res = social_viewmodel(app).request("strength-leaderboard", params={"exercise": state["lift"], "mode": state["mode"]})
                entries, own = res.get("entries", []), res.get("own")
                drawn = [place(r["position"], r["username"], strength_detail(r), strength_value(r, rel),
                               r["username"] == me_name) for r in entries] \
                    or [ui.empty("No records for this lift yet. Log it with a weight to get on the board.",
                                 ft.Icons.FITNESS_CENTER)]
                if own and own.get("position") is None:  # outside the top 50
                    drawn += [ui.section("Your best"), place(None, me_name, strength_detail(own),
                                                             strength_value(own, rel), True)]
                if rel and not res.get("viewer_relative_opt_in"):
                    drawn.insert(0, ui.body("Only lifters who joined appear here. Join in Profile → "
                                            "Account & privacy.", size=12, color=ui.C.gold))
        except ApiError as ex:
            drawn = [ui.error_box(str(ex), lambda: app.run(load))]
        if req == state["req"]:
            rows.controls = drawn
            app.page.update()

    def reload(**change):
        state.update(change)
        xp_filters.visible, strength_filters.visible = state["board"] == "xp", state["board"] == "strength"
        rows.controls = [ui.loading()]
        app.page.update()
        app.run(load)

    xp_filters = ft.Column([ui.dropdown("Path", ui.FOCUS_TYPES, state["path"],
                                        on_select=lambda e: reload(path=e.control.value))])
    strength_filters = ft.Column([
        ui.dropdown("Lift", [(k, NAMES.get(k, k)) for k in RANKABLE_LIFTS], "squat", enable_filter=True,
                    on_select=lambda e: reload(lift=e.control.value)),
        ui.chips([("absolute", "Heaviest (kg)"), ("relative", "× bodyweight")], "absolute", lambda k: reload(mode=k)),
    ], spacing=10, visible=False)

    app.run(load)
    return ui.screen("Leaderboard",
                     ui.chips([("xp", "XP"), ("strength", "Strength")], "xp", lambda k: reload(board=k)),
                     xp_filters, strength_filters, rows,
                     subtitle="Top 50 by XP on each path, or by estimated one-rep max on each lift.")


# ---- tab ----------------------------------------------------------------------------
SECTIONS = [("feed", "Feed"), ("chat", "Chat"), ("friends", "Friends")]
BUILDERS = {"feed": feed, "chat": chat, "friends": friends}
_start = {"tab": "feed"}


def open_tab(app, section: str) -> None:
    """Go to the Gymunnity tab, opened at the given section."""
    _start["tab"] = section
    app.go("social")


def view(app) -> ft.Control:
    """The Gymunnity screen with its section tabs."""
    first, _start["tab"] = _start["tab"], "feed"
    holder = ft.Container(BUILDERS[first](app))

    def switch(key):
        app.leave()  # stop the chat poller when switching away from it
        holder.content = BUILDERS[key](app)
        app.page.update()

    return ui.screen("Gymunnity", ui.chips(SECTIONS, first, switch), holder,
                     actions=[ft.IconButton(ft.Icons.LEADERBOARD, tooltip="Leaderboard",
                                            on_click=lambda e: app.open(leaderboard))])
