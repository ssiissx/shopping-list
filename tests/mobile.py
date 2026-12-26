"""Run from the repository root with Python, playwright and Chromium."""
import json
import shutil
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=shutil.which("chromium"))
    page = browser.new_page(viewport={"width": 360, "height": 800})
    page.set_default_timeout(6000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    url = f"http://localhost:{server.server_port}/"
    page.goto(url + "manifest.webmanifest")
    page.evaluate("caches.open('neighbor-v1').then(() => true)")
    page.goto(url)
    page.fill("#addInput", "사과")
    page.press("#addInput", "Enter")
    page.click("#histBtn")
    page.click("details summary")
    with page.expect_download() as download:
        page.click("#backup")
    file = download.value.path()
    assert json.loads(file.read_text())["data"]["items"][0]["name"] == "사과"
    page.set_input_files("#backupFile", file)
    page.wait_for_selector("#backupStatus:text('새로 가져올')")
    page.evaluate("localStorage.removeItem('shopping-list-v2')")
    page.reload()
    if not page.is_visible("#histPage"):
        page.click("#histBtn")
    page.on("dialog", lambda dialog: dialog.accept())
    with page.expect_navigation():
        page.set_input_files("#backupFile", file)
    assert page.evaluate("JSON.parse(localStorage['shopping-list-v2']).items[0].name") == "사과"
    page.evaluate("navigator.serviceWorker.ready.then(() => true)")
    assert "neighbor-v1" in page.evaluate("caches.keys()")
    assert not errors, errors
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    browser.close()
server.shutdown()
