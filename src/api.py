"""Client for the AWXCEND backend: Supabase Auth (REST) + Edge Functions.

Every function call carries `Authorization: Bearer <access token>`. An expired token gets
one refresh-and-retry; if the refresh fails too, the session is cleared (signed out).
"""
import logging
import re
import threading
from collections.abc import Callable
from typing import Any
from urllib.parse import unquote

import httpx

log = logging.getLogger(__name__)

Session = dict[str, Any]

# Supabase Auth errors whose own wording doesn't tell the user what to do next.
AUTH_ERRORS = {
    "email_address_not_authorized": "The app's email service can't send to this address yet, so no reset email "
                                    "was sent. Ask the AWXCEND team for help.",
    "over_email_send_rate_limit": "Too many emails were sent recently. Wait a few minutes (up to an hour) and "
                                  "try again.",
    "otp_expired": "That reset link has expired or was already used. Send yourself a new one.",
    "user_banned": "This account is suspended by a moderator.",
}
SUSPENDED = "Account suspended"  # how every function's ban message starts (_shared/sanctionRules.ts)


class ApiError(Exception):
    """An error from the backend or the network, with a message that is safe to show the user."""
    def __init__(self, message: str, status: int = 0, code: str | None = None):
        super().__init__(message)
        self.status = status
        self.code = code


def _error_from(res: httpx.Response) -> ApiError:
    if res.status_code >= 500:  # a server or database failure: worth a line in the log file
        try:
            path = res.request.url.path
        except RuntimeError:  # a response built without a request (tests)
            path = "?"
        log.error("Server error %s on %s", res.status_code, path)
    try:
        body = res.json()
    except ValueError:
        body = {}
    if not isinstance(body, dict):
        body = {}
    # Edge functions send a text `code`; Supabase Auth sends `error_code` (its `code` is the HTTP status).
    code = body.get("error_code") or body.get("code")
    code = code if isinstance(code, str) else None
    if code in AUTH_ERRORS:
        return ApiError(AUTH_ERRORS[code], res.status_code, code)
    if res.status_code == 429:
        return ApiError("Too many requests - slow down and try again in a minute.", 429)
    if body.get("errors"):
        msg = ", ".join(map(str, body["errors"]))
    else:
        msg = str(body.get("error_description") or body.get("error") or body.get("msg")
                  or body.get("message") or f"Request failed ({res.status_code})")
        # log-workout style "CODE: human message"
        head, sep, rest = msg.partition(": ")
        if sep and head.isupper() and "_" in head and not code:
            code, msg = head, rest
    return ApiError(msg, res.status_code, code)


def _answered(res: httpx.Response) -> bool:
    """A 401 that is the function's answer (delete-account's "Incorrect password."), not an expired token:
    refreshing and resending it would only spend another attempt."""
    try:
        body = res.json()
    except ValueError:
        return False
    return isinstance(body, dict) and bool(body.get("errors"))


class Api:
    """Client for the Supabase Auth API and the Edge Functions, holding the signed-in session."""
    def __init__(self, url: str, key: str, transport: httpx.BaseTransport | None = None,
                 on_session: Callable[[Session | None], None] | None = None):
        self.url = url.rstrip("/")
        self.key = key
        self.http = httpx.Client(timeout=30, transport=transport)
        self.on_session = on_session or (lambda s: None)
        self.session: Session | None = None
        self._refresh_lock = threading.Lock()

    # ---- session -------------------------------------------------------------
    @property
    def user_id(self) -> str | None:
        """The signed-in user's id, or None when nobody is signed in."""
        return self.session["user"]["id"] if self.session else None

    def set_session(self, session: Session | None) -> None:
        """Store the new session (or None) and tell the app so it can save it."""
        self.session = session
        self.on_session(session)

    def _send(self, method: str, url: str, **kw) -> httpx.Response:
        try:
            return self.http.request(method, url, **kw)
        except httpx.TimeoutException as e:
            log.warning("Timed out: %s %s", method, httpx.URL(url).path)  # the path only: no tokens or query
            raise ApiError("The server took too long to answer. Try again in a moment.") from e
        except httpx.HTTPError as e:
            log.warning("Network error: %s %s (%s)", method, httpx.URL(url).path, type(e).__name__)
            raise ApiError("Can't reach the server. Check your connection and try again.") from e

    def _auth(self, path: str, body: dict | None = None, method: str = "POST",
              params: dict | None = None, bearer: str | None = None) -> dict:
        headers = {"apikey": self.key, "Authorization": f"Bearer {bearer or self.key}"}
        res = self._send(method, f"{self.url}/auth/v1/{path}", json=body, params=params, headers=headers)
        if res.is_error:
            raise _error_from(res)
        return res.json() if res.content else {}

    # ---- auth ----------------------------------------------------------------
    def sign_up(self, email: str, password: str) -> Session | None:
        """Create an account; returns the session, or None if email confirmation is required first."""
        data = self._auth("signup", {"email": email, "password": password})
        if data.get("access_token"):
            self.set_session(data)
            return data
        return None  # email confirmation is on: no session yet

    def sign_in(self, email: str, password: str) -> Session:
        """Sign in with email and password and keep the returned session."""
        data = self._auth("token", {"email": email, "password": password}, params={"grant_type": "password"})
        self.set_session(data)
        return data

    def refresh(self) -> None:
        """Swap the refresh token for a new access token, once even when several threads ask at once."""
        stale = self.session
        with self._refresh_lock:
            if self.session is not stale:  # another thread already refreshed
                return
            try:
                data = self._auth("token", {"refresh_token": stale["refresh_token"]},
                                  params={"grant_type": "refresh_token"})
            except ApiError as e:
                if e.status:  # the server said no: this login is over
                    self.set_session(None)
                    if e.code == "user_banned":  # a ban outlived the access token: say so, not "expired"
                        raise ApiError(str(e), 401, "SUSPENDED") from e
                    raise ApiError("Your session expired. Please log in again.", 401) from e
                raise
            self.set_session(data)

    def send_recovery_code(self, email: str) -> None:
        """Ask Supabase to email a password-reset link to this address."""
        self._auth("recover", {"email": email})

    def recover(self, email: str, pasted: str) -> None:
        """Sign in from a password-reset email, whatever the user pasted: the email's link (also when a
        mail scanner such as Outlook Safe Links wrapped it), the address the browser landed on after
        opening it, or a code (if the project emails codes)."""
        text = unquote(pasted.strip())  # a wrapped link carries the real one URL-encoded inside it
        found = dict(re.findall(r"[?&#](token|access_token|refresh_token|type|error|error_description)=([^&#\s]+)",
                                text))
        digits = re.sub(r"\s", "", text)
        if found.get("type") == "recovery" and found.get("token"):
            self.set_session(self._auth("verify", {"type": "recovery", "token_hash": found["token"]}))
        elif found.get("access_token") and found.get("refresh_token"):
            token = found["access_token"]
            user = self._auth("user", method="GET", bearer=token)
            self.set_session({"access_token": token, "refresh_token": found["refresh_token"], "user": user})
        elif digits.isdigit() and 6 <= len(digits) <= 10:
            self.set_session(self._auth("verify", {"type": "recovery", "email": email, "token": digits}))
        elif found.get("error"):  # the page the link opened says why it failed (usually: expired or used)
            why = found.get("error_description", "").replace("+", " ")
            raise ApiError(f"That reset link didn't work: {why}. Send yourself a new one." if why
                           else AUTH_ERRORS["otp_expired"])
        else:
            raise ApiError("Paste the whole reset link from the email (or the page address it opened).")

    def set_password(self, password: str) -> None:
        """Change the signed-in user's password."""
        self._auth("user", {"password": password}, method="PUT", bearer=self.session["access_token"])

    def sign_out(self) -> None:
        """Sign out on the server if possible, then forget the session locally."""
        if self.session:
            try:
                self._auth("logout", bearer=self.session["access_token"])
            except ApiError:
                pass  # signing out locally is what matters
        self.set_session(None)

    # ---- edge functions ------------------------------------------------------
    def call(self, fn: str, method: str = "GET", body: Any = None,
             params: dict | None = None, anon: bool = False, timeout: float | None = None) -> Any:
        """timeout: seconds, for the few calls that legitimately run longer than the 30 s default."""
        extra = {"timeout": timeout} if timeout else {}
        for attempt in (1, 2):
            token = self.key if anon or not self.session else self.session["access_token"]
            res = self._send(method, f"{self.url}/functions/v1/{fn}", json=body, params=params,
                             headers={"Authorization": f"Bearer {token}"}, **extra)
            if res.status_code == 401 and self.session and not anon:
                why = _error_from(res)
                if str(why).startswith(SUSPENDED):  # banned: say so, instead of "your session expired"
                    self.set_session(None)
                    raise ApiError(str(why), 401, "SUSPENDED")
            if res.status_code == 401 and attempt == 1 and self.session and not anon and not _answered(res):
                self.refresh()
                continue
            if res.is_error:
                raise _error_from(res)
            return res.json() if res.content else None
