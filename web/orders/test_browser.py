"""Exercise browser state with a deterministic HTTP boundary, including SSE reconnects."""

import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pytest
from playwright.sync_api import expect, sync_playwright


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as pw:
        app = pw.chromium.launch(
            executable_path=os.getenv(
                "CHROMIUM_PATH",
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            )
        )
        yield app
        app.close()


@pytest.mark.parametrize("lang,width", [("fr", 1200), ("ar", 320)])
def test_split_and_recovery(browser, lang, width):
    page = browser.new_page(viewport={"width": width, "height": 900})
    confirmations = []
    quote = {
        "id": "abc",
        "status": "quoted",
        "total": 621500,
        "held": 0,
        "available": 1000000,
        "expires": "2026-12-26T14:00:00Z",
        "lines": [
            {
                "lot": "A",
                "qty": 200,
                "unit": 2350,
                "outbound": 24000,
                "inbound": 18000,
                "total": 494000,
            },
            {
                "lot": "B",
                "qty": 50,
                "unit": 2400,
                "outbound": 7500,
                "inbound": 8500,
                "total": 127500,
            },
        ],
    }

    def route(request):
        path = request.request.url.split("?")[0].split("/")[-1]
        if path == "":
            return request.fulfill(
                content_type="text/html; charset=utf-8",
                body=Path(__file__).with_name("index.html").read_text(encoding="utf-8"),
            )
        if path == "events":
            return request.fulfill(
                content_type="text/event-stream",
                body='retry: 1000\nid: 7\ndata: {"price":2400,"version":1}\n\n',
            )
        if path == "state":
            return request.fulfill(json={})
        if path == "quote":
            assert request.request.post_data_json["qty"] == 250
            return request.fulfill(json=quote)
        if path == "confirm":
            confirmations.append(request.request.post_data_json)
            return request.fulfill(json={**quote, "status": "changed"})
        return request.fulfill(status=404)

    page.route("**/*", route)
    page.goto(f"http://sila.test/?lang={lang}")
    expect(page.locator("html")).to_have_attribute(
        "dir", "rtl" if lang == "ar" else "ltr"
    )
    page.locator("#qty").fill("250")
    page.locator("#qty").press("Enter")
    checkbox = page.get_by_role("checkbox")
    expect(checkbox).not_to_be_checked()
    expect(page.locator("#confirm")).to_be_disabled()
    expect(page.locator("#total")).to_contain_text("621,500")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    checkbox.check()
    page.locator("#confirm").click()
    expect(page.locator("#confirm")).to_be_hidden()
    assert confirmations == [{"id": "abc", "split": True}]
    page.locator("#quote").click()
    expect(checkbox).not_to_be_checked()
    page.locator("#qty").fill("100")
    expect(page.locator("#confirm")).to_be_hidden()
    expect(page.locator("#price")).to_contain_text("2,400")
    page.close()


def test_real_sse_reconnect(browser):
    cursors = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            if self.path == "/events":
                cursors.append(self.headers.get("Last-Event-ID"))
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                if cursors[-1] == "7":
                    self.wfile.write(b'id: 8\ndata: {"price":2360,"version":8}\n\n')
                elif len(cursors) == 1:
                    self.wfile.write(
                        b'retry: 250\nid: 7\ndata: {"price":2400,"version":7}\n\n'
                    )
            elif self.path == "/":
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(Path(__file__).with_name("index.html").read_bytes())
            else:
                self.end_headers()
                self.wfile.write(b"{}")

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        page = browser.new_page()
        try:
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            expect(page.locator("#price")).to_contain_text("2,360", timeout=10000)
            assert cursors[:2] == [None, "7"]
        finally:
            page.close()
            server.shutdown()
            thread.join()
