"""Open the actual static page in Chromium without launching an external app."""
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from playwright.sync_api import sync_playwright

PAGE = (Path(__file__).resolve().parents[2] / "manga/index.html").as_uri()
DOWNLOAD = "https://github.com/Kazuji-Media/Kazuji/releases/latest"
LONG = "source=Exemplo&name=Caf%C3%A9+%26+Ch%C3%A1+%2B+%231"
VALID = [
    LONG, "source=Exemplo&url=%2Fler%3Fp%3D1%26q%3D2",
    "id=9007199254740993", "id=-9223372036854775808", "id=9223372036854775807",
    "source=" + "Fonte" * 30 + "&name=" + "Obra" * 50,
    "id=0", "id=%2B0004&extra=a&extra=b", "id=2&id=invalid",
]
INVALID = [
    "", "name=Guia&url=%2Fler", "source=Exemplo", "source=%20&name=Guia",
    "source=Exemplo&url=%20", "id=abc&id=12",
    *(LONG + "&id=" + value for value in ("", "abc", "3.1", "1e2", "%201", "-9223372036854775809", "9223372036854775808")),
]


def check_link(page, query, valid):
    page.goto(PAGE + "?" + query)
    launch = page.get_by_role("link", name="Abrir no Kazuji")
    download = page.get_by_role("link", name="Baixar para Android")
    assert download.is_visible() and download.get_attribute("href") == DOWNLOAD
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if not valid:
        assert not launch.count() and not page.locator('[href^="kazuji:"]').count(), query
        assert page.get_by_role("heading", name="Link incompleto").is_visible()
        assert page.get_by_text("Peça a quem enviou", exact=False).is_visible()
        return
    assert launch.is_visible(), query
    url = urlsplit(launch.get_attribute("href"))
    assert (url.scheme, url.netloc, url.path, url.fragment) == ("kazuji", "manga", "", "")
    assert parse_qsl(url.query, keep_blank_values=True) == parse_qsl(query, keep_blank_values=True)


def check_navigation(page, valid):
    first = page.get_by_role("link", name="Abrir no Kazuji" if valid else "Baixar para Android")
    page.evaluate("""() => document.addEventListener('click', event => {
        event.preventDefault();
        window.lastLink = event.target.closest('a').href;
    })""")
    for _ in range(12):
        page.keyboard.press("Tab")
        if first.evaluate("a => a === document.activeElement"):
            break
    assert first.evaluate("a => a === document.activeElement && a.matches(':focus-visible')")
    for gesture in (lambda: page.keyboard.press("Enter"), first.tap):
        page.evaluate("window.lastLink = null")
        gesture()
        assert page.evaluate("window.lastLink") == first.get_attribute("href")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(has_touch=True, reduced_motion="reduce")
        for width in (320, 390, 412, 1280):
            page.set_viewport_size({"width": width, "height": 820})
            for cases, valid in ((INVALID, False), (VALID, True)):
                for case in cases:
                    check_link(page, case, valid)
                check_navigation(page, valid)
        plain = browser.new_page(java_script_enabled=False, viewport={"width": 320, "height": 820})
        plain.goto(PAGE + "?" + LONG)
        assert not plain.get_by_role("link", name="Abrir no Kazuji").count()
        assert plain.get_by_text("Ative o JavaScript", exact=False).is_visible()
        assert plain.get_by_role("link", name="Baixar para Android").is_visible()
        browser.close()
    print("PASS: shared links, recovery and keyboard/touch activation at four widths")
