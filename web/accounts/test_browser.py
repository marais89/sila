"""Run against the loopback accounts server, leaving order data unchanged."""

import os

import pytest
from playwright.sync_api import expect, sync_playwright


@pytest.mark.skipif(
    "SILA_ACCOUNTS_UI" not in os.environ,
    reason="Requires local accounts server on port 8789",
)
def test_role_switch_and_responsive():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.getenv(
                "CHROMIUM_PATH",
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            ),
            timeout=90000,
        )
        page = browser.new_page(
            viewport={"width": 320, "height": 920}, java_script_enabled=False
        )
        page.set_default_timeout(90000)
        for lang, direction in (("fr", "ltr"), ("ar", "rtl")):
            page.goto("http://127.0.0.1:8789/?lang=" + lang)
            expect(page.locator("html")).to_have_attribute("dir", direction)
            expect(page.locator("article")).to_have_count(2)
            for width in (320, 390, 768, 1280):
                page.set_viewport_size({"width": width, "height": 920})
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= innerWidth"
                ), (lang, width)
            if lang == "fr":
                for role, count in (
                    ("A", 1),
                    ("B", 1),
                    ("courier", 2),
                    ("admin", 2),
                    ("buyer", 2),
                ):
                    button = page.locator(f'.profiles button[value="{role}"]')
                    with page.expect_navigation():
                        button.press("Enter")
                    expect(button).to_have_attribute("aria-pressed", "true")
                    expect(page.locator("article")).to_have_count(count)
                    assert page.evaluate(
                        "document.documentElement.scrollWidth <= innerWidth"
                    )
        browser.close()
