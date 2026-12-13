# Renders _tools/og.html to assets/img/og.png (1200x630). Run with the venv python that has playwright.
import pathlib
from playwright.sync_api import sync_playwright
root = pathlib.Path(__file__).resolve().parent.parent
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    page = b.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
    page.goto((root / "_tools" / "og.html").as_uri())
    page.wait_for_timeout(500)
    page.screenshot(path=str(root / "assets" / "img" / "og.png"))
    b.close()
