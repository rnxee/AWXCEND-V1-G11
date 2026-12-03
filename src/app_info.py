"""The app's name, version and team: one place, read by the About view.

VERSION must match `version` in pyproject.toml and the release tag (vX.Y.Z); a test checks the first.
"""

APP_NAME = "AWXCEND"
VERSION = "1.1.0"
TEAM_NAME = "Batag"
DESCRIPTION = "A gamified fitness tracker: log workouts and meals, earn XP, climb ranks and train with friends."
REPO_URL = "https://github.com/rnxee/AWXCEND-V1-G11"
ISSUES_URL = f"{REPO_URL}/issues"
LICENSE = "MIT"

# (name, role, what they own end to end). Names of fictional demo users never go here: only the team.
TEAM = [
    ("Gelorenz D. Sta. Ana", "Leader, UI", "Meals and food search (API option), About view"),
    ("Renz Angelo S. Priela", "Backend", "Workouts, social, offline sync, Supabase"),
    ("", "Documentation and testing", "Summary view, documentation"),  # TODO: add the member's name
]
