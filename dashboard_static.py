"""The built dashboard, served by the backend itself (self-host).

One container answers both the app and its API, so the Coolify deploy can roll
(new container healthy first, then the old one stops) instead of tearing down
a separate frontend. Mounted last: every API route is matched before it.
"""
import os

from starlette.staticfiles import StaticFiles

DIST_DIR = os.environ.get("DASHBOARD_DIST", "dashboard_dist")


class DashboardFiles(StaticFiles):
    """Hashed bundles cache for a year; HTML never, so a deploy shows at once."""

    def file_response(self, full_path, *args, **kwargs):
        response = super().file_response(full_path, *args, **kwargs)
        if os.path.basename(os.path.dirname(full_path)) == "assets":
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        elif str(full_path).endswith(".html"):
            response.headers["Cache-Control"] = "no-store, must-revalidate"
        return response


def mount(app, billing_enabled):
    """Serve DIST_DIR at / when it was built into the image (self-host only)."""
    if billing_enabled or not os.path.isfile(os.path.join(DIST_DIR, "index.html")):
        return False
    app.mount("/", DashboardFiles(directory=DIST_DIR, html=True), name="dashboard")
    return True
