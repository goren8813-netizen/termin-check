import os
import re
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

START_URL = ("https://www.terminland.de/noris-psychotherapie/online/ADHS_new/default.aspx"
             "?m=39059&ll=OJbL2&dpp=OJbL2&step=1&dlgid=2254736358"
             "&ha2291013099=2291025408&v2364649380=2391792645&css=1&ldlg=1")
NTFY_TOPIC = os.environ["NTFY_TOPIC"]
WARTESCHLANGE_MAX_SEC = 150
CLICK_STEPS = ["ADHS-Abklärung", "Weiter"]
NO_SLOT_PHRASES = ["keine freien termine"]

TIME_RE = re.compile(r"\b([01]?\d|2[0-3]):[0-5]\d\b")


def ntfy(message="", title="Termin-Check", priority="default", attach=None):
    url = f"https://ntfy.sh/{NTFY_TOPIC}"
    headers = {"Title": title, "Priority": priority, "Click": START_URL}
    if attach:
        headers["Filename"] = os.path.basename(attach)
        req = urllib.request.Request(url, data=open(attach, "rb").read(), headers=headers, method="PUT")
    else:
        req = urllib.request.Request(url, data=message.encode("utf-8")[:4000], headers=headers)
    urllib.request.urlopen(req, timeout=60).read()


def load_page(page):
    page.goto(START_URL, wait_until="networkidle", timeout=60000)
    end = time.time() + WARTESCHLANGE_MAX_SEC
    while "wartezeit beträgt" in page.inner_text("body").lower() and time.time() < end:
        page.wait_for_timeout(5000)
    for label in CLICK_STEPS:
        try:
            page.get_by_text(label, exact=False).first.click(timeout=8000)
            page.wait_for_load_state("networkidle")
        except Exception as e:
            print(f"Klick auf '{label}' nicht moeglich: {e}")
    page.wait_for_timeout(1500)
    page.screenshot(path="debug.png", full_page=True)
    return page.inner_text("body")


def analyse(text):
    low = text.lower()
    if "wartezeit beträgt" in low:
        return False, ""
    if any(p in low for p in NO_SLOT_PHRASES):
        return False, ""
    times = sorted({m.group(0) for m in TIME_RE.finditer(text)})
    if times:
        return True, "Uhrzeiten: " + ", ".join(times)
    return True, "Der Hinweis 'keine freien Termine' ist weg: " + " ".join(text.split())[:200]


def main():
    debug = "--debug" in sys.argv
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(locale="de-DE", viewport={"width": 1000, "height": 1400})
        try:
            text = load_page(page)
        except Exception as e:
            print("Fehler:", e)
            if debug:
                ntfy(f"Fehler beim Laden: {e}", title="Termin-Check Debug")
            sys.exit(1)
        finally:
            browser.close()

    print(text)
    frei, details = analyse(text)
    print("Auswertung:", frei, details)

    if debug:
        ntfy(f"Auswertung: frei={frei}\n\n{text}", title="Termin-Check Debug: Seitentext")
        ntfy(attach="debug.png", title="Termin-Check Debug: Screenshot")
    elif frei:
        ntfy(details, title="Termin frei!", priority="high")


if __name__ == "__main__":
    main()
def load_page(page):
    page.goto(START_URL, wait_until="networkidle", timeout=60000)
    end = time.time() + WARTESCHLANGE_MAX_SEC
    while "wartezeit beträgt" in page.inner_text("body").lower() and time.time() < end:
        page.wait_for_timeout(5000)
    for label in CLICK_STEPS:
        page.get_by_text(label, exact=False).first.click()
        page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1500)
    page.screenshot(path="debug.png", full_page=True)
    return page.inner_text("body")


def analyse(text):
    low = text.lower()
    if "wartezeit beträgt" in low:
        return False, ""
    if any(p in low for p in NO_SLOT_PHRASES):
        return False, ""
    times = sorted({m.group(0) for m in TIME_RE.finditer(text)})
    if times:
        return True, "Uhrzeiten: " + ", ".join(times)
    return True, "Der Hinweis 'keine freien Termine' ist weg: " + " ".join(text.split())[:200]


def main():
    debug = "--debug" in sys.argv
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(locale="de-DE", viewport={"width": 1000, "height": 1400})
        try:
            text = load_page(page)
        except Exception as e:
            print("Fehler:", e)
            if debug:
                ntfy(f"Fehler beim Laden: {e}", title="Termin-Check Debug")
            sys.exit(1)
        finally:
            browser.close()

    print(text)
    frei, details = analyse(text)
    print("Auswertung:", frei, details)

    if debug:
        ntfy(f"Auswertung: frei={frei}\n\n{text}", title="Termin-Check Debug: Seitentext")
        ntfy(attach="debug.png", title="Termin-Check Debug: Screenshot")
    elif frei:
        ntfy(details, title="Termin frei!", priority="high")


if __name__ == "__main__":
    main()
