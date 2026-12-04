"""Network-facing Social ViewModel without Flet imports."""

from typing import Any

from data.social_repository import SocialRepository


class SocialViewModel:
    """Forward social commands to the repository and retain the last error."""

    def __init__(self, repository):
        self.repository = repository
        self.last_error: str | None = None

    def request(self, function: str, method: str = "GET", body: Any = None,
                params: dict | None = None) -> Any:
        """Execute a repository request and preserve a user-readable failure."""
        try:
            result = self.repository.request(function, method, body, params)
        except Exception as exc:
            self.last_error = str(exc)
            raise
        self.last_error = None
        return result


def create_social_viewmodel(app) -> SocialViewModel:
    """Wire a SocialViewModel to the app's backend client."""
    return SocialViewModel(SocialRepository(app.api))
