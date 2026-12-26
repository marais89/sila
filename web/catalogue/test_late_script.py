import os
from pathlib import Path

from playwright.sync_api import sync_playwright


def test_quantity_edited_before_deferred_script():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.getenv(
                "CHROMIUM_PATH", r"C:\Program Files\Google\Chrome\Application\chrome.exe"
            )
        )
        page = browser.new_page(viewport={"width": 768, "height": 900})
        page.set_content("""
            <html lang="ar" dir="rtl"><body>
            <form id="estimate"><input id="quantity" type="number" value="10"></form>
            <div id="results"><p id="quote">25,000</p></div>
            <p id="quantity-error" hidden></p><p id="stale" hidden>أعد الحساب</p>
            <p id="status"></p></body></html>
        """)
        page.fill("#quantity", "100")
        page.add_script_tag(path=Path(__file__).parent / "static" / "app.js")
        assert page.is_visible("#stale")
        assert not page.is_visible("#quote")
        browser.close()
